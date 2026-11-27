// Runs a distributor field map (maps/*.json) against an open page: fills text, picks options, ticks
// boxes, attaches files and presses "next"-style buttons. It never presses a button whose name looks like
// submitting, paying or publishing; the final Submit always stays with the person.
import { existsSync, statSync } from 'node:fs';
import { resolve as resolvePath } from 'node:path';

// Ditto's final button on the Review step is "Complete release"; its basket link is "Proceed to Checkout".
export const FORBIDDEN = /\b(submit|distribute|release now|complete release|publish|pay|payment|checkout|purchase|buy|place order|confirm order|agree)\b|提交|付款|支付|购买|发布|同意/i;

const escape = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const pattern = (text) => new RegExp(escape(text), 'i');

// "{{release.title}}" or "{{track.version}}" from the data; a missing value is ''.
export function fillIn(template, data) {
  if (typeof template !== 'string') return template;
  return template.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (_, path) => {
    const value = path.split('.').reduce((v, key) => (v == null ? v : v[key]), data);
    return value == null ? '' : String(value);
  });
}

// The nth (1-based, default 1) element matching a label, role + name, placeholder, text or CSS selector.
export function locate(page, target) {
  const all = target.label ? page.getByLabel(pattern(target.label))
    : target.role ? page.getByRole(target.role, target.name ? { name: pattern(target.name) } : {})
    : target.placeholder ? page.getByPlaceholder(pattern(target.placeholder))
    : target.text ? page.getByText(pattern(target.text))
    : target.css ? page.locator(target.css) : null;
  if (!all) throw new Error('step target needs label, role, placeholder, text or css');
  // "visible": only elements shown now (Ditto keeps hidden copies of dialogs and dropdown options).
  return (target.visible ? all.filter({ visible: true }) : all).nth(Math.max(0, Number(target.nth || 1) - 1));
}

// Hands Chrome the file paths itself (DevTools DOM.setFileInputFiles): Chrome runs on this PC and reads
// the files from disk, so whole albums are not limited by Playwright's 50 MB transfer cap.
async function attach(page, locator, paths) {
  const mark = 'sing-' + Math.random().toString(36).slice(2);
  await locator.evaluate((el, m) => {
    el.setAttribute('data-sing-upload', m);
    el.singChanged = false;
    el.addEventListener('change', () => { el.singChanged = true; }, { once: true });
  }, mark);
  const session = await page.context().newCDPSession(page);
  try {
    const { root } = await session.send('DOM.getDocument', { depth: 0 });
    const { nodeId } = await session.send('DOM.querySelector', { nodeId: root.nodeId, selector: `[data-sing-upload="${mark}"]` });
    if (!nodeId) throw new Error('file input is not in the main page');
    await session.send('DOM.setFileInputFiles', { nodeId, files: paths });
  } finally {
    await session.detach().catch(() => {});
  }
  // The site must notice the files: send the events only if Chrome did not. A page that is busy reading
  // a whole album (Ditto with 15 WAVs) cannot answer for a while; that means it already took the files.
  await locator.evaluate((el) => {
    el.removeAttribute('data-sing-upload');
    if (!el.singChanged) {
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    }
  }, null, { timeout: 5000 }).catch(() => {});
}

// Requests that are not uploads: analytics and chat widgets post all the time.
const BACKGROUND = /google|analytics|doubleclick|facebook|sentry|segment|hotjar|intercom|clarity|tiktok|bing|hubspot|stripe\.com\/b|datadog|newrelic/i;

// Starts counting the page's write requests (POST / PUT / PATCH) now; wait() returns once they have all
// finished and none has started for quietMs, or throws after timeoutMs. A site that uploads files one
// after another starts the next within a moment, so a quiet window means the batch is done.
function watchUploads(page) {
  const pending = new Set();
  let seen = 0;
  let last = Date.now();
  const writes = (r) => r.method() !== 'GET' && r.method() !== 'OPTIONS' && !BACKGROUND.test(r.url());
  const start = (r) => { if (writes(r)) { pending.add(r); seen += 1; last = Date.now(); } };
  const end = (r) => { if (pending.delete(r)) last = Date.now(); };
  page.on('request', start);
  page.on('requestfinished', end);
  page.on('requestfailed', end);
  const stop = () => { page.off('request', start); page.off('requestfinished', end); page.off('requestfailed', end); };
  return {
    async wait({ quietMs, timeoutMs, firstMs }) {
      const began = Date.now();
      try {
        for (;;) {
          const now = Date.now();
          // Also wait until the page answers again, so the next step is not racing a frozen tab.
          const answers = await Promise.race([page.evaluate(() => true).then(() => true, () => false),
            new Promise((r) => setTimeout(() => r(false), 5000))]);
          if (answers && !pending.size && now - last >= quietMs && (seen || now - began >= firstMs)) return { requests: seen };
          if (now - began > timeoutMs) throw new Error(`uploads still running after ${Math.round(timeoutMs / 60000)} min (${pending.size} open)`);
          await page.waitForTimeout(1000);
        }
      } finally {
        stop();
      }
    },
    stop,
  };
}

async function tick(page, text, step) {
  const timeout = step.timeout || 8000;
  const mark = 'tick-' + Math.random().toString(36).slice(2);
  const find = () => page.evaluate(({ text, mark }) => {
    const want = text.toLowerCase().replace(/\s+/g, ' ').trim();
    const shown = (e) => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
    const own = (e) => (e.innerText || '').toLowerCase().replace(/\s+/g, ' ').trim();
    // The smallest shown elements whose text starts with the name (headings, card titles, labels).
    const hits = [...document.querySelectorAll('body *')].filter((e) => shown(e) && own(e).startsWith(want) && own(e).length <= want.length + 60
      && ![...e.children].some((c) => own(c).startsWith(want)));
    const boxes = 'input[type=checkbox], input[type=radio], [role=switch], [role=checkbox]';
    for (const hit of hits) {
      for (let node = hit, up = 0; node && node !== document.body && up < 6; node = node.parentElement, up++) {
        const found = [...node.querySelectorAll(boxes)];
        if (!found.length) continue;
        if (found.length > 12) return { error: `"${text}" sits in a block with ${found.length} boxes; too wide to tick safely` };
        found.forEach((b) => b.setAttribute('data-sing-tick', mark));
        return { count: found.length };
      }
      // No box: a toggle card or button ("Add") that is clicked itself.
      const press = hit.closest('button, [role=button], label, a');
      if (press) { press.setAttribute('data-sing-tick', mark); return { count: 1, press: true }; }
    }
    return { count: 0 };
  }, { text, mark });
  let res = await find();
  for (let waited = 0; !res.count && !res.error && waited < timeout; waited += 500) {
    await page.waitForTimeout(500);
    res = await find();
  }
  if (res.error) throw new Error(res.error);
  if (!res.count) throw new Error(`no option named "${text}" on this page`);
  const items = page.locator(`[data-sing-tick="${mark}"]`);
  for (let i = 0; i < res.count; i++) {
    const item = items.nth(i);
    if (FORBIDDEN.test(await nameOf(item))) throw new Error(`refused to press "${text}": submitting stays with you`);
    if (res.press) await item.click({ timeout });
    else if (!(await item.isChecked().catch(() => false))) await item.check({ timeout, force: true }).catch(() => item.click({ timeout, force: true }));
  }
  if (step.settle) await page.waitForTimeout(step.settle);
}

async function nameOf(locator) {
  return locator.evaluate((el) => [el.getAttribute('aria-label'), el.innerText, el.value, el.getAttribute('title')].filter(Boolean).join(' ')).catch(() => '');
}

async function runStep(page, step, data, folder) {
  // Optional fields give up sooner, so a page without them is not slowed down by long waits.
  const timeout = step.timeout || (step.optional ? 3000 : 8000);
  if (step.action === 'goto') return page.goto(fillIn(step.url, data), { waitUntil: 'domcontentloaded' });
  if (step.action === 'wait') return page.waitForTimeout(Math.min(step.ms || 1000, 15000));
  // "reload": let the site finish saving, then reload, so parts that depend on saved answers appear
  // (Ditto shows each credit's "AI Contribution Type" only after the release's AI answer is saved).
  if (step.action === 'reload') {
    await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {});
    const leave = (d) => d.accept().catch(() => {});
    page.once('dialog', leave);
    await page.reload({ waitUntil: 'domcontentloaded' });
    page.off('dialog', leave);
    await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
    if (step.settle) await page.waitForTimeout(step.settle);
    return;
  }
  // "unless": skip when this is already shown (Ditto opens the next track's editor by itself, and its
  // Edit button would close it again).
  if (step.unless && await page.locator(fillIn(step.unless, data)).filter({ visible: true }).count()) return;
  // "tick": switch on the box(es) belonging to an option found by its visible name ("text"), e.g. an add-on
  // card or a store group whose checkbox is not inside a <label>. Takes the closest enclosing block that
  // has checkboxes; a group heading (AI Platforms) ticks every box of that group, at most 12.
  if (step.action === 'tick') return tick(page, fillIn(step.text, data), step);
  const locator = locate(page, Object.fromEntries(Object.entries(step.target || {}).map(([k, v]) => [k, fillIn(v, data)])));
  await locator.waitFor({ state: step.action === 'upload' || step.force ? 'attached' : 'visible', timeout });
  const value = fillIn(step.value, data);
  if (step.action === 'fill') return locator.fill(value, { timeout });
  if (step.action === 'select') return locator.selectOption({ label: value }, { timeout });
  if (step.action === 'check') {
    // Styled toggles hide the real checkbox under a label, so "force" ticks it without a visible box.
    if ((await locator.isChecked()) === (value !== 'false')) return;
    return value === 'false' ? locator.uncheck({ timeout, force: !!step.force }) : locator.check({ timeout, force: !!step.force });
  }
  // Press the target (e.g. a calendar's "Next month") until the "until" element is shown, at most 24 times.
  if (step.action === 'click_until') {
    const goal = page.locator(fillIn(step.until, data)).filter({ visible: true });
    for (let i = 0; i < 24; i++) {
      if (await goal.count()) return;
      if (FORBIDDEN.test(await nameOf(locator))) throw new Error('refused to press a submit-like button');
      await locator.click({ timeout });
      await page.waitForTimeout(300);
    }
    if (await goal.count()) return;
    throw new Error(`not shown after 24 presses: ${fillIn(step.until, data)}`);
  }
  // Search dropdowns (vue-multiselect): open, type the value, take the highlighted match.
  if (step.action === 'choose') {
    if (!value) throw new Error('no value to choose');
    await locator.click({ timeout, force: !!step.force });
    await page.keyboard.type(value, { delay: 20 });
    await page.waitForTimeout(step.settle || 800);
    return page.keyboard.press('Enter');
  }
  if (step.action === 'upload') {
    const files = (step.files_from ? data[step.files_from] || [] : Array.isArray(step.files) ? step.files : [step.files]).map((f) => fillIn(f, data)).filter(Boolean);
    const paths = files.map((f) => resolvePath(folder, f));
    // "wait_uploads": stay on this step until the site has sent every file (time allowed grows with the
    // total size, at about 300 KB/s); "quiet_ms" is how long no upload may start before it counts as done.
    const watch = step.wait_uploads ? watchUploads(page) : null;
    try {
      await attach(page, locator, paths);
    } catch (error) {
      watch?.stop();
      throw error;
    }
    if (watch) {
      const bytes = paths.reduce((sum, p) => sum + (existsSync(p) ? statSync(p).size : 0), 0);
      await watch.wait({ quietMs: step.quiet_ms || 15000, firstMs: step.first_ms || 30000, timeoutMs: 120000 + bytes / 300 });
    }
    if (step.settle) await page.waitForTimeout(step.settle);
    return;
  }
  if (step.action === 'click') {
    const name = await nameOf(locator);
    if (FORBIDDEN.test(name) || FORBIDDEN.test(step.name || '')) throw new Error(`refused to press "${name.trim().slice(0, 60)}": submitting stays with you`);
    await locator.click({ timeout, force: !!step.force });
    // Pages that load or upload after a click (Ditto's builder) need a moment before the next step.
    if (step.settle) await page.waitForTimeout(step.settle);
    return;
  }
  throw new Error(`unknown action ${step.action}`);
}

// Runs every step in order; steps with "for_each": "tracks" repeat their own steps per track.
// Stops at the first required step that fails and reports where, so the person can carry on by hand.
export async function runMap(page, map, data, folder, log = () => {}) {
  const done = [];
  const skipped = [];
  const missed = [];
  const walk = async (steps, scope) => {
    for (const step of steps) {
      if (step.for_each) {
        for (const [index, item] of (scope[step.for_each] || []).entries()) {
          await walk(step.steps, { ...scope, track: item, index: index + 1 });
        }
        continue;
      }
      const label = fillIn(step.name || step.action, scope);
      try {
        await runStep(page, step, scope, folder);
        done.push(label);
        log(`ok   ${label}`);
      } catch (error) {
        if (step.optional && !/refused/.test(error.message)) {
          skipped.push(label);
          // "report": optional for the run, but the person wants it; listed apart so it is done by hand.
          if (step.report) missed.push(`${label}: ${error.message.split('\n')[0]}`);
          log(`skip ${label}: ${error.message.split('\n')[0]}`);
          continue;
        }
        throw Object.assign(new Error(error.message.split('\n')[0]), { step: label });
      }
    }
  };
  try {
    await walk(map.steps, data);
    return { status: 'filled', done, skipped, missed };
  } catch (error) {
    return { status: 'stopped', done, skipped, missed, stopped_at: error.step, reason: error.message };
  }
}
