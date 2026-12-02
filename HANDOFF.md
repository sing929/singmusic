# 发送到 Ditto：只传勾选的作品（v1.8.6，2026-11-27）

- 用户：找不到把编辑好的歌上传到 Ditto 的按钮；只用当前选中的歌，不要再做不同速度的版本。用户选择：在作品上勾选（也可整张专辑），只传那首（单曲），Mix version 留空，其余流程（命名 2.0/3.0、艺人、署名、最早日期、AI 封面、商店勾选、停在 Review）不变。
- 原因：按钮是 11-13 直接补丁进安装目录的，v1.8.5 安装覆盖了它（备份 `before-v1.8.5-*` 里还有旧的 `send_to_ditto`）。现在写进源码：`service.py` 的 `send_to_ditto` / `open_ditto` / 发行动作 `ditto`，前端“我的作品”勾选模式和“发行上架”按钮。
- `workflow/song_to_ep.py` 新增 `--jobs`、`--pack`（本机文件，不入 Git；改前备份 `song_to_ep.py.bak-20261127`）。勾选的作品来自不同歌曲时，每首用自己的曲名，发行名用第一首的曲名（按 2.0 规则）。
- 已验证：98 项测试；独立副本两种按钮；脚本在临时文件夹三种情况（不上传）。**未做**：没有真的打开 Ditto 填表。
- **已安装（2026-11-27 22:11，用户同意，队列空闲）**：`deploy-release.ps1 -AcceptUnvalidated`，备份 `sing-studio\backups\before-v1.8.6-20261127-221104`，196 个原有元数据文件不变。随后停掉部署脚本从工具会话启动的服务，用 Explorer + `Open Sing Studio.bat` 重启（不再挂在工具 shell 下）。核对：`/api/state` 1.8.6、`ditto: true`、YuE2 可用、150 个完成作品照旧；“我的作品”出现“发送到 Ditto”按钮。
- 注意：自动取的曲名来自文件名，像“方了个木 - 慢倍速『…』”会得到“慢倍速”，到 Review 前要核对曲名。

# 作品无法播放（2026-11-27 20:05）

- 用户反映生成的歌放不出来。原因：Sing Studio 服务（pythonw `service.py`）在 20:02 左右停止，窗口里的播放、列表都连不上。没有崩溃记录、内存充足；这个服务是 19:45 安装时由 Claude 工具会话里的 `deploy-release.ps1` 用 `Start-Process` 启动的，随工具的 shell 被清理一起结束。**以后从 Claude 会话部署或重启后，要用 `explorer.exe "C:\Users\USERPC\singmusic\Open Sing Studio.bat"` 重新启动**，让它脱离工具会话。
- 已这样重启（父进程链来自 Explorer）。核对：`/results/<id>/result` 与 `/mp3` 返回 206 与正确的 WAV / MP3 头；在浏览器里实际播放最新作品（Lo-fi，203 秒，48 kHz 24-bit WAV 与 MP3）2.5 秒，无媒体错误。中断的作品（`07e50f93`）已按第 2 次尝试自动继续，队列其余版本照常排队。文件与作品均完好，没有改代码。

# 每首 30 个版本（v1.8.5，2026-11-27）

- 用户：设置了一次生成 30 个不同风格，但应用没有这个选项。原因：本机安装的应用是 **v1.2.0**（只有 A / B，用户 19:31 刚用过，`data/settings.json` 只有 `style` / `style_b`）；源码上限 20。
- 已改：`MAX_VERSIONS` 30、`LETTERS` A–AD、`styles.json` 30 个默认风格、`pad_versions` 迁移 10 / 20 项旧设置、前端 `maxVersions` 取默认风格数量。94 项测试过；独立副本里实测 30 个版本选项、30 种风格、队列收到 30 个任务（已移除，未生成）。
- **已安装（2026-11-27 19:45，用户明确同意在试听验收前安装）**：本机应用从 v1.2.0 升到 v1.8.5。`deploy-release.ps1 -AppRoot <sing-studio> -AcceptUnvalidated`；备份 `sing-studio\backups\before-v1.8.5-20261127-194512`；160 个原有元数据文件哈希不变；报告 `.validation\deployment.json`（`validation_passed: false`、`accepted_unvalidated: true`）。`VALIDATION-v1.8.5.json` 仍为 `passed: false`，没有改。
- 安装后核对：`/api/state` 为 1.8.5，26 首歌、134 个作品（117 完成 / 15 取消 / 2 失败）照旧，YuE2 可用（自动选 `runtime-892b9b0`），设置补齐为 30 项，版本数量菜单到 30，无 `server-errors.log`、无 console 错误。117 个完成作品里 113 个可以高质量重渲染（84 个是速度优先或均衡）。用户的版本数仍是 2，没有替用户改。
- 部署脚本修复：Windows PowerShell 5.1 读 JSON 没指定 UTF-8，中文的 `release.json` / `job.json` 会解析失败（这台电脑上必然失败）；报告用了 5.1 不支持的 `utf8NoBOM`。都已改；新增 `-AcceptUnvalidated`（只在用户明确要求时用）。
- 30 个版本 × 每个约 1–2.5 分钟（30 秒样本，RTX 2060）；3 分钟整首每个版本更久，30 个版本需数小时，建议先用速度优先再高质量重渲染收藏的。

# 高质量重新渲染与导入修复（v1.8.4，2026-11-27）

- 用户要求：做“先快速草稿、再把喜欢的高质量重渲染”（YuE2 `semantic_tokens` 回放），改界面，找 bug 并修。
- 后端：`service.create_rerender` + 路由 `POST /api/jobs/<id>/rerender`；`yue2_engine.rerender` / `rerender_request`。新任务复制原作品 config（`reuse_from` 复用分析），存 `rerender-replay.json`，只改 `steps` / `seed`。不用 `kind`（仍是生成作品，发行与 AI 声明照旧）；`rerender` 字段标记，名称加 `HQ`，`speed_variants` 关闭。`public_job` 给生成作品加 `render: {steps, can_rerender}`。
- 界面（`App.jsx` / `styles.css`）：卡片显示步数与“高质量重渲染”按钮、对话框；每首歌有收藏的低于 32 步版本时显示 `rerender-bar`。保持森林绿 / 米白样式。
- Bug：`lyrics.py` 缺 `asr-paths.json` 时导入 500、自动识别使整首失败（之前 `test_backend` 两项失败的原因），已修；`deploy-release.ps1` 之前不部署 `lyrics.py`，已加入。浏览器检查时还修了 HQ 作品再渲染时名称预览重复 “HQ”、32 步作品默认选“同一细节”会被拒绝两处。
- 验证：14 个测试文件 93 项全过；前端构建与 4 项打包测试通过；真实 GPU 端到端见 `VALIDATION-v1.8.4.json`（草稿 63 秒 → 重渲染 99 秒，直接质量 147 秒）。测试用的独立副本在 `local-test\outputs\stage-v1.8.3`（端口 18790，`.claude/launch.json` 名称 `sing-studio-stage`，已停止）。**尚未试听；未部署。**

# YuE2 引擎升级（v1.8.3，2026-11-27）

## 已完成（用户同意下载后）

- 下载并核对：Studio 5.0.0 便携 zip（sha256 与发布页 `SHA256SUMS.txt` 一致）、`SheetSage2-Q8_0.gguf`、`MERT-v2-FullSong-Q8_0.gguf`（与 HF LFS sha256 一致）。下载目录 `local-test\yue2-downloads`（zip 和解压出的 `extract\` 还在，验收后可删）。
- 备份：`local-test\yue2-backup-20261127`（旧 `runtime\` 与 json / 许可文件，517 MB）。安装：`local-test\yue2\runtime-892b9b0\`（含 `engine-source.json` 记录来源与校验和），两个新模型放进 `models\`，旧 `SheetSage2-Q5_K_M.gguf` 保留。`yue-server.exe` 没有 Authenticode 签名，信任依据是 zip 校验和。
- 代码：`yue2_engine.py` 自动选最新的完整引擎、`SING_YUE2_RUNTIME` 可强制、`generation.json` 记录引擎 commit；`test_backend.py` 新增引擎选择测试。版本源、package / lock、CHANGELOG、`.gitignore`、`VALIDATION-v1.8.3.json`（`passed: false`）已更新为 1.8.3。**未提交。**
- 验证（本机 RTX 2060，Vulkan）：前端构建与 4 项打包测试通过；13 个 `test_*.py` 中 12 个全过，`test_backend.py` 9 项过 7 项（test_01 / 02 批量导入 HTTP 500，用未改动的代码同样失败，是本机原有问题）。`benchmark_styles` 新旧引擎同源同种子同乐谱都通过；新旧乐谱识别结构相同。输出在 `local-test\outputs\upgrade-892b9b0`（old / new / transcribe）。
- **发现：新引擎 VAE 解码在本机慢约 12 倍**（1.3 秒 → 15.7 秒 / 30 秒音频，每次都一样），整首约慢 1.6 倍；对应上游 11-17 “vae: run the conv1d as an implicit GEMM”（为 Metal 做的）。3 分钟的歌估计每首多 1.5 分钟左右。

## 还没做 / 等用户决定

1. ~~用户决定新旧引擎~~ **用户选择默认用新引擎（2026-11-27），接受本机 VAE 变慢。** 代码本来就自动选新引擎，没有设 `SING_YUE2_RUNTIME`（用户 / 系统环境变量都为空），已确认选中 `runtime-892b9b0`。注意：本机实际安装的应用仍是 **v1.2.0**（自己的 `yue2_engine.py` 固定用 `runtime\`），要部署 v1.8.3 后才会用新引擎；`deploy-release.ps1` 要求 `VALIDATION-v1.8.3.json` 的 `passed` 为 true，按 AGENTS.md 须先试听并完成应用电脑三项基准。
2. 试听 `old\` 与 `new\` 的 Phonk / Hardstyle / Hardtekk；一首 2 分钟以上的歌听分段接缝。
3. 应用电脑：复制 `runtime-892b9b0` 和两个新模型，跑 `benchmark_adjust`、`benchmark_voice`、`benchmark_variety`。
4. 提交 / 推送前问用户。

## 原计划（保留参考）

## 现状与目标

| 部分 | 现在（本机 `local-test\yue2`） | 目标 |
|---|---|---|
| 引擎 `timoncool/yue2.cpp` | `9b6e9bc`（2026-09-26） | `892b9b0`（2026-11-20，领先 80 个提交，不落后）＝ YuE2 Studio 5.0.0 自己固定并测试过的版本（`engines/yue2-cpp-source.json`） |
| 主模型 / VAE | `YuE2-3B-Q5_K_M`、`YuE2-Vae-F32` | 不变（上游文件大小相同） |
| 旋律识别 | `SheetSage2-Q5_K_M.gguf`（737 MB，旧的单文件格式） | `SheetSage2-Q8_0.gguf`（106 MB）＋旁边的 `MERT-v2-FullSong-Q8_0.gguf`（902 MB）。上游 10-08 拆成两个文件，删除了 Q5_K_M；新引擎找不到同目录的 MERT 会直接 FATAL |

- 应用强制 **Vulkan**（`yue2_engine.py` 的 `GGML_BACKEND=Vulkan0`），所以 CUDA flash-attention 相关的修复（Blackwell #194 等）对我们基本无关，也不用担心那个回归。
- 对我们有用的改动：长歌分块交叠淡入淡出（无接缝，Studio #183）；乐谱唱不出时自动重试（`plan_retries` 默认 2）；KV 放不下时缩短而不是拒绝（回放 JSON 会标记，我们的时长检查 ±0.2 秒照样会拦下）；NAR / VAE 计算失败时报错而不是输出静音；VAE 显存不足时自动改小分块；Windows UTF-8 路径；请求体上限 2 GiB。
- 兼容性已核对：我们传的启动参数（`--model --vae --transcriber --max-seq --max-batch --vae-core --clamp-fp16`）新版都还在；`build_request` 的字段新版都还读；新字段都有默认值（`companion_scale` 只在 `--companion` 时生效）。`/health`、`/transcribe`、`/synth`、`/job` 路由不变（尚需实机确认）。
- 不采用：Studio 5.0 的 OpenRouter 云端生成、ACE-Step / MiniMax 导入（AGENTS.md：音频和歌词不上传外部）；Ruach Studio 微调模型（CC BY-NC-SA，另议）。

## 引擎来源

本机没有 Visual Studio / CMake / Vulkan SDK，不自己编译。Studio 5.0.0 的签名便携包 `YuE2-Studio-5.0.0-portable-windows-x64.zip`（GitHub Release，549 742 478 字节）里 `resources/yue2-cpp/` 就是编译好的运行时，文件布局和我们的 `runtime\` 相同（`yue-server.exe`、`ggml-vulkan.dll`、`cuda12\`、`cuda13\`、`runtime.json`）。只取这个文件夹，不安装 Studio。已用 HTTP Range 只读了 zip 目录确认，整包还没下载。

## 步骤

1. **用户确认下载**：便携 zip 约 550 MB（只解出 `resources/yue2-cpp/`，然后删除 zip）；`Serveurperso/YuE2-GGUF` 的 `SheetSage2-Q8_0.gguf`、`MERT-v2-FullSong-Q8_0.gguf` 约 1 GB。每个文件放进单独的空目录，核对 Release 的 `SHA256SUMS.txt` / HF 的 LFS sha256，并确认 `runtime.json` 的 commit 是 `892b9b0`。
2. **并排安装，不覆盖**：先备份 `local-test\yue2`（至少 `runtime\` 和 `engine-source.json`），确认队列空闲。新运行时放 `runtime-892b9b0\`，新模型放进 `models\`，旧 `SheetSage2-Q5_K_M.gguf` 保留到验收完成。
3. **改代码（`dual-version/yue2_engine.py`）**：运行时目录可用 `SING_YUE2_RUNTIME` 切换（便于新旧对比、出问题时回退）；识别模型改为 `SheetSage2-Q8_0.gguf`，`available()` 同时检查旁边的 MERT；`generation.json` 记录引擎 commit（读 `runtime.json`）和识别模型名。已有作品缓存的 `melody.abc` 不重新识别。
4. **回归**：后端单元测试；在本机用同一源、同一种子、同一乐谱跑新旧两个引擎：`benchmark_styles`、`benchmark_controls`（力度参数）、`benchmark_instrumental`，再加一首 2 分钟以上的歌看分块接缝，以及一次新旧识别的乐谱对比。记录耗时、显存（RTX 2060 6 GB）、时长、非静音；哈希不同不代表听感通过。
5. **交付 v1.8.3**：`dual-version/release.json`、两个 package / lock、`CHANGELOG.md`、本文件；`VALIDATION-v1.8.3.json` 写实际结果。RTX 5070 应用电脑另行实测。**用户试听前不算听感验收。**提交 / 推送前问用户。

# 当前状态与下一步（交接，2026-11-27 写）

## 停在哪里

- **Ditto 草稿 6905036（慢倍速 2.0，黄诗涵，15 首）**：11-16 填到第 4 步 Stores 后停下，没有到 Review，**没有提交**。15 首曲目信息已保存（`PATCH tracks → 200`），日期 2026-11-30、Standard Distro、全部标准商店、AI Platforms、Audio Fingerprint 已勾。
- 停下原因：勾 **YouTube Content ID & Shorts** 会弹出 **YouTube Content ID Policy Agreement**，要逐条确认 7 项声明，其中有“本发行不含 AI 生成内容”、“不含翻唱 / 混音他人作品”、“我拥有全部独家权利”。本发行已向 Ditto 声明 **Partially AI**（Producer = Fully AI），所以至少“AI”一项不成立。用户说“全部勾上并一直做到发布”，**Claude 拒绝代为勾选这些声明**（虚假声明可能导致账户被封，已上线发行全部下架），建议取消 Content ID 后到 Review，由用户本人点 Complete release。用户还没有回复选择，之后只说了“handoff”。
- 11-27 时上传 Chrome（9333）已关闭，草稿现在的样子未查看。**日期 2026-11-30 已不足 Standard Distro 要求的 10 天**，继续前要改日期（或重新跑）。
- **Release Protection**（免费附加）这次在第 3 步没找到（`missed`），需要用户在 Schedule 页手动确认它是否还存在。

## 下一步（按顺序）

1. 问用户如何处理 Content ID：**推荐**在 Stores 页取消 YouTube Content ID（只影响 Content ID，不影响 YouTube Music 发行）；或者用户确认声明全部属实后**本人**勾选。不论哪种，Claude 都不勾声明、不点 Complete release。
2. 打开上传 Chrome（`Send to Ditto.bat` 或 `node workflow\fill_ditto.mjs "<EP 文件夹>" --from <步骤号>`，步骤号见 `maps/ditto.json`：20 = Next: schedule），改发行日期为今天 + 14 天左右，再到 Review 核对；用户本人点 Complete release 后把 `maps/ditto.json` 的 `verified` 改为 `true`。
3. 映射改进（等用户决定）：发行是 Partially / Entirely AI 时**不要自动勾 YouTube Content ID**（那份协议对 AI 发行永远不成立），或把它改成“只提示”；Release Protection 按真实页面修正或去掉。
4. 提交本分支未提交的源码改动（`automation/fill-engine.mjs`、`maps/ditto.json`、`test/helper.test.mjs`、`test/mock-builder.html`、本文件）。按 AGENTS.md 正式交付时提升版本（如 1.8.3）并同步 `dual-version/release.json`、两个 package / lock、CHANGELOG、`automation/README.md`（新动作 `reload`、`tick`、步骤选项 `report`、`wait_uploads`）。提交 / 推送前先问用户。
5. 版权提醒仍然有效：真实发行前确认是用户本人的歌和声音（慢倍速是否原创未确认）。

## 本机位置速查

- 便携 Node：`singmusic\local-tools\node\node-v22.23.5-win-x64\node.exe`；上传 Chrome 配置文件：`singmusic\local-tools\upload-chrome`（已登录 Ditto）。不要放回 AppData（见下一节）。
- EP 文件夹：`Documents\Sing Studio EP\慢倍速 (2)`，日志 `upload-log.json`（第一次）与 `upload-log-resume.json`（继续）。

# 修复 · “Missing Node”（2026-11-16）

- 用户点应用里的“发送到 Ditto”，窗口显示 `Missing Node in C:\Users\USERPC\AppData\Local\SingStudio\node`。
- 原因：Claude 桌面应用是 MSIX 打包应用，从它的终端写入 `%LOCALAPPDATA%` 的文件会被重定向到 `AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Local\SingStudio`，只有 Claude 内部能看到。11-13 的服务是从 Claude 里启动的，所以当时正常；11-14 用户自己重启的服务（Explorer 启动）看不到。经 Explorer 启动的探测脚本确认：外部 `AppData\Local\SingStudio\node` 不存在。
- 修复（Git 外）：便携 Node 复制到 `C:\Users\USERPC\singmusic\local-tools\node\`（仓库根目录被 `.gitignore` 的 `/*` 忽略）；`Send to Ditto.bat` 先找 `local-tools`，再找 AppData，再找 PATH；`workflow\fill_ditto.mjs` 的上传 Chrome 配置文件改为 `local-tools\upload-chrome`。
- 上传 Chrome（9333）当时仍在运行，用的是被重定向的旧配置文件（已登录 Ditto），填写会直接连接它。用户关闭该 Chrome 后，已用 robocopy 复制到 `local-tools\upload-chrome`（2248 个文件，252 MB，跳过 Cache / Code Cache / GPUCache）；经 Explorer 启动新位置的 Chrome，打开仪表盘没有跳到登录页，登录保留。旧的重定向副本未删除。
- **以后从 Claude 里安装的东西不要放在 AppData**，放在 `singmusic\local-tools`。

# 修复 · 曲目保存被 Ditto 拒绝（2026-11-16，慢倍速 2.0，草稿 6905036）

- 第一次真实运行停在 “Track 1 composer AI”：曲目编辑器里没有每个署名的 **AI Contribution Type**。暂时设为可选后 15 首都显示“save ok”，但 Ditto 实际全部拒绝（`PATCH /api/me/tracks/<id> → 422`，`contributors[0..3].aiContributionType: Please declare whether this contributor used AI.`），点 Next 时出现 “Unsaved changes”，曲目带红色 “!”。
- 原因：Ditto 现在只有在发行的 AI 答案（Partially AI）已保存、页面重新载入后，曲目编辑器才显示署名 AI 下拉（重新载入后编辑器里的 “Review Track Title” 也会再出现）。11-13 的运行没有这个问题。
- 修复（Git 跟踪的源码，未提交）：`fill-engine.mjs` 新动作 `reload`（先等网络空闲，接受离开提示，重新载入，再等）；`maps/ditto.json` 在 “Confirm artists” 后加 “Reload so each credit shows its AI Contribution Type”；8 个署名 AI 步骤保持**必填**（缺了就停，不再假装保存成功）。模拟页按 Ditto 行为更新：草稿在重新载入后保留（sessionStorage），署名 AI 下拉只在已保存 AI 答案后载入时出现，缺 AI 时拒绝保存；测试改为检查 `body[data-audio]`（文件框重新载入后为空），新增“去掉 reload 时停在 Track 1 composer AI”测试；`npm test` 7 项通过。
- `workflow\fill_ditto.mjs`（Git 外）新增 `--from <顶层步骤号>`：在 Chrome 已打开的草稿里从该步骤继续（日志写 `upload-log-resume.json`）。本次用 `--from 18` 继续。
- Ditto 曲目编辑器新增 “Digital audio fingerprint: Authentic” 字段（默认值，映射未改动）。

# 进展 · 本机 Sing Studio v1.2.0 一键“发送到 Ditto”（2026-11-13 晚，本地工具，未提交到 Git）

## 用户要求（按顺序）

- 同一台电脑（DESKTOP-L0BCUM2，i9-10900KF + RTX 2060）。“读交接”→ 把仓库下载到 `C:\Users\USERPC\singmusic`（Git 克隆，现在在分支 `claude/relaxed-bardeen-jfn89z`）→ 做成双击打开的 bat → “简化所有步骤，双击打开应用”。
- “用 Sing Studio 重做一首歌，再发到 Ditto，流程停在发布前；只是试，不要发布”；顺带查 Ditto 有没有隐藏 API。
- “按我已经上传到 Ditto 的格式命名歌曲和 EP”；Ultra Slowed 的音高用户确认 **−4 半音**。
- “更新 Sing Studio，做成一个流程”：问答后用户选择 **保留 v1.2.0，只加按钮**（不升级到 1.8.2）。
- “简化上传到 Ditto 的步骤，不要问我填资料，系统按歌名自动改成 Ditto 要求的格式”。

## 重要更正：这台电脑其实装有可用的 Sing Studio

- 上一节说“本机没有 Python / YuE2”不对：应用 **v1.2.0** 在隐藏目录 `C:\Users\USERPC\.codex\.chatgpt-projects\g-p-6aba167d59f08191a125f792b559857b\sing-studio`，旁边 `local-test`（ace-env Python 3.12、YuE2、UVR、FFmpeg 含 Rubber Band）。`ace-env\Scripts\pythonw.exe` 是 venv 转发器，实际进程是 `C:\Users\USERPC\.cache\codex-runtimes\...\python.exe`。用户说生成正常。
- 端口 18765 曾被上一节的 `Documents\singmusic-demo\demo-studio.mjs` 占用，真应用起不来；已由用户关闭。
- `release_pack.py`（仓库 dual-version）可以直接在 ace-env 里运行（有 numpy / Pillow / soundfile），所以发行包与 v1.8 完全相同。

## 用户已上传到 Ditto 的格式（2026-11-13 只读读取 12 个发行）

- 发行名 = 歌名；同一首歌再发为 `<歌名> 2.0`、`3.0`、`4.0`（较早用 `(Version 2)`）。每首曲名都等于发行名，变化写在 Ditto 的 **mix version**：（空）、Speed Up、Slowed、Super Slowed、Ultra Slowed、伴奏、伴奏 Speed Up…Ultra Slowed、Vocals、Vocals Speed Up…Ultra Slowed（最新 15 首、专辑；较早 7 首）。
- 速度由曲长实测 ×1.12 / ×0.85 / ×0.75 / ×0.65；音高按用户 10-19 选定的“速度与音高分开”：+1 / −2 / −3，Ultra Slowed −4（已确认）。
- Label、©、℗ = 艺人名（黄诗涵 / 黄泽勋）；署名 = 罗马拼音（wong shi han / wong ze xun）；Pop / Chinese；语言 Chinese；非露骨；Standard Distro；Mid。

## Ditto API 结论

- 没有公开 / 合作 API；条款里没有提到自动化或 API；`/api/docs` 需登录。
- 网站自己用私有 JSON API：`releases.dittomusic.com/api/me/releases`、`/api/me/artists`、`/api/me/releases/<id>/tracks` 等，Bearer 令牌（来自带验证码的网页登录）。**只被动读取**（艺人名单、发行标题）；写入仍走网页表单，以免账户被判异常（封号会下架全部已上线发行）。每次填写会把网站发出的写请求（只记方法和路径）存进 `upload-log.json`，已看到 `POST /api/me/releases → 201`、`POST /api/me/releases/<id>/tracks → 200`。

## 本次做的（都在 Git 外，`.gitignore` 允许清单不含它们）

- `C:\Users\USERPC\singmusic\Open Sing Studio.bat`（桌面快捷方式 “Sing Studio”）：自动找到应用（记在 `sing-studio-path.txt`），端口被别的程序占用时说明并询问是否关闭（`sing-studio-port.ps1`），等待 30 秒确认启动。
- `Send to Ditto.bat`（桌面快捷方式 “Send to Ditto”）→ `workflow\song_to_ep.py`（应用的 ace-env Python + 仓库 `release_pack` / `audio_adjust`）→ `workflow\fill_ditto.mjs`（便携 Node `%LOCALAPPDATA%\SingStudio\node`，上传用 Chrome 9333，映射 `automation/maps/ditto.json`）。**默认全自动、不提问**，`--ask` 恢复提问，`--job <作品id>` 指定作品。
  - 歌名：从文件名清理（去掉【动态歌词】、『…』、`Artist - `、(Lyrics)、MV、ft. …、`_`）；`A - B` 时哪一边出现在歌词里就用哪边；中英并列只取中文；`歌手【歌名】` 取括号内。
  - 发行名：Ditto 已有同一首歌（繁简视为相同，Windows `LCMapStringEx`）则用下一个 `N.0`；艺人沿用该歌上次的艺人，否则最新发行的艺人；署名取该艺人的罗马拼音；日期为最早允许（今天 + 14 天）。
  - 15 首：主版本 + 4 个变速（Rubber Band，缓存在 `workflow\render\`）；伴奏 / Vocals 取作品自带分轨，没有时（“全新演绎”作品都没有）调用应用的 `engine.separate`（UVR，显卡，约 1 分钟）。歌词只放在有人声的曲目。
  - `workflow\ditto-catalog.json`：Ditto 发行标题与署名，每次填写时从仪表盘被动刷新。
- **已修改的已安装应用**（备份 `sing-studio\backups\before-ditto-button-20261113-*`）：`service.py` 新增 `POST /api/ditto/send`（`send_to_ditto`，只接受已完成作品，打开 `Send to Ditto.bat --job <id>`，路径可用 `SING_DITTO_BAT` 覆盖）；`frontend/index.html` 加载新文件 `frontend/assets/send-to-ditto.js`（“我的作品”每个版本的 WAV 旁“发送到 Ditto”，右下角圆形按钮发送最新作品）。**以后若用 `deploy-release.ps1` 升级，这些会被覆盖，需要重新加。**
- 记忆：`C:\Users\USERPC\.claude\projects\C--Users-USERPC-singmusic\memory\`（命名格式、本机流程）。

## 验证

- 自动模式：健康版作品 → “帶我去找夜生活 健康版 2.0”、黄诗涵、wong shi han、15 首（UVR 分轨）约 2.5 分钟；现有全部歌曲的自动标题已逐一核对（慢倍速、唯一、回到過去、Baby、带我去找夜生活 → 5.0、我们啊 → 3.0 黄泽勋、影子 → 2.0 黄泽勋）。
- 模拟上传页（`automation/test/mock-builder.html`，独立无界面 Chrome 9341）：15 首填到 Review，380 项，约 4.5 分钟，未点 Complete release。
- 应用内按钮：74 个作品卡片都有按钮；点击后打开带 `--job` 的窗口；重启服务时队列空闲。

## 真实 Ditto 第一次运行失败（用户 21:10 自己点按钮）

- 发行包正常（`Documents\Sing Studio EP\帶我去找夜生活 健康版 2.0`，805 MB），Ditto 草稿已建（`POST /api/me/releases → 201`），**停在 “Audio files”**：`locator.evaluate: Timeout 30000ms exceeded`。原因：15 个 WAV（805 MB）一次交给 `#AudioUploader` 后页面忙，`fill-engine.mjs` 第 52 行上传后清除标记的 `evaluate` 用默认 30 秒超时。之前只测过 2 首（真实 Ditto）或模拟页。
- **Ditto 上留有一个 In Progress 草稿**，需要用户在仪表盘删除（或手动继续）。

## 上传修复（2026-11-13 稍后，已做，未在真实 Ditto 验证）

- `fill-engine.mjs`：上传后清除标记的 `evaluate` 只等 5 秒，超时不算失败（页面忙表示已收到文件）。新步骤选项 `wait_uploads`：从交出文件开始统计页面的写请求（POST / PUT / PATCH，排除统计 / 聊天类域名），等到全部结束、15 秒（`quiet_ms`）内没有新请求、且页面能回应才进下一步；30 秒（`first_ms`）内一个请求都没有也算完成；总超时 = 2 分钟 + 总大小 ÷ 300 KB/s（805 MB 约 47 分钟）。`maps/ditto.json` 的 Audio files 已加 `wait_uploads: true`。
- 新测试：本机 HTTP 页面收到文件后冻结 7 秒再逐个上传，步骤要等最后一个上传结束；`npm test` 6 项通过（模拟页测试因无网络请求多等约 30 秒）。
- 未知：Ditto 真实上传是否走页面的 fetch / XHR（若走 Service Worker 或 WebSocket 则看不到），需要真实跑一次确认。

## 封面按用户旧 EP 格式（2026-11-13 晚，进行中）

- 用户要求：封面必须是正方形 .jpg / .jpeg、≥ 1400×1400、不模糊不像素化、≤ 10 MB，并且“与我之前的 EP 同一格式”。问答：图片用**本机 AI** 生成；用户批准下载 RealVisXL V5（fp16）、h94/IP-Adapter（plus SDXL ViT-H + image encoder）、sdxl-vae-fp16-fix，共约 10.7 GB，放在 `local-test\cover-models`；又批准 `opencv-python-headless`（4.x，装在 `workflow\pylibs`，不动应用 Python）和 OpenCV 官方 YuNet 人脸模型（230 KB）。
- 旧封面（从 Ditto 仪表盘只读取得，存 `workflow\cover-refs\<艺人>\`，Git 忽略）：半写实插画，黄诗涵 = 长卷发年轻女子，黄泽勋 = 年轻男子；夜景城市 / 黄昏 / 月光；艺人名小字在上，歌名大字在下，白色衬线字带光晕；“Version 2”另起一行。
- `workflow\ai_cover.py`：SDXL 1024² + IP-Adapter（该艺人旧封面作风格 / 人物参考，0.55）→ Lanczos 放大到 3000² + 锐化 → 字体 `JinMeiCuMingYuanTiGuoJiMa-1.ttf`（繁简齐全；`书法家特明体` 没有 Unicode 映射不能用）→ YuNet 找脸：标题会挡脸时移到底部（如 带我去找夜生活 Version 2 / 3）→ 以 ≤ 10 MB 的最高质量保存 → `check_cover` 检查规则（锐度 = 拉普拉斯方差 ≥ 40；旧封面放大后约 140，200 px 放大约 17）。原图存 `workflow\render\covers\<seed>.png`，`--picture` 可只重排文字。
- `song_to_ep.py`：发行包建好后 `cover_step` 在独立进程里生成 AI 封面替换 `cover.jpg`；EP 文件夹里有用户自己的图片时用它（只加字）；失败保留旧的简易封面；最后打印规则检查结果。`--no-ai-cover` 跳过。
- 速度：第一次（含 1536² 细化）32 分钟，显存溢出到共享内存；去掉细化，UNet 改为 fp8 存储 / fp16 计算（`enable_layerwise_casting`）后**画图 36 秒、整个封面约 52 秒**。
- 画面问题与修正：IP-Adapter 用整张旧封面会把旧封面上的字“画”进新图（Ditto 不允许多余文字）→ 参考图改为人脸附近的方形裁切（`reference_crop`，2.6 × 脸高），并把裁切后仍带字的旧封面移到 `cover-refs\<艺人>\not-used\`（影子、白月光 V2、带我去找夜生活 V2、健康版）；负面提示加 text / chinese characters / calligraphy。裁切参考会让每张都变成大特写 → IP-Adapter 前 35% 步数关闭（`adapter_from`，之后 0.6），构图由提示决定；SDXL 只读前 77 个 token，构图词放在最前。4 张样张（黄泽勋 ×2、黄诗涵 ×2）都无伪文字、全部通过规则检查。
- 已用 `cover_step` 给 `Documents\Sing Studio EP\帶我去找夜生活 健康版 2.0\cover.jpg` 换成 AI 封面（通过检查）。

## 还要做的

0. 封面：用户看过 健康版 2.0 封面和 4 张样张后回复 “Looks good”（2026-11-13），沿用现在的风格。
1. ~~用 15 首真实跑一次到 Review~~ **已完成（2026-11-13 晚，用户同意）**：`fill_ditto.mjs` 用 健康版 2.0（805 MB、AI 封面）在真实 Ditto 上 496 秒填到第 5 步 Review，380 项完成、35 项按预期跳过（第 2–15 首的标题检查对话框在编辑器里才出现；伴奏 5 首没有歌词），`wait_uploads` 正常等到上传完成。Review 页核对：Album、15 首、01:19:33、Pop / Chinese、Chinese、©℗ 2026 黄诗涵、Mid、2026-11-27、Independent、AI 封面显示正常，曲名 / mix version 与旧发行格式一致。写请求新增 `artworks → 200`、`validation → 422`（中途）后 `→ 204`、`mffa-check → 204`。**未点 Complete release**；草稿留在 Ditto 由用户核对。上次失败留下的 In Progress 草稿仍需用户删除。`maps/ditto.json` 的 `verified` 等真实发行完成后再改为 true。
2. ~~用户本人核对 Review 后决定是否 Complete release~~：2026-11-16 看到 健康版 2.0 已是 processing（用户已点 Complete release），失败草稿已删除。
2a. **第 3、4 步的固定选项（2026-11-16 用户要求）**：第 3 步勾免费附加 **Release Protection**（用户说 “exclusive add on”）；第 4 步勾 **YouTube Content ID & Shorts**、**AI Platforms**（Meta AI）、**Audio Fingerprint**。名称取自已提交发行的 Services & Extras / Stores 页（Release Protection、YouTube Content ID & Shorts 都显示 “Active | Free”；付费项都是 Not Purchased）。用户选择**不建测试草稿**，下次真实发行时验证。实现：`fill-engine.mjs` 新动作 `tick`（按可见名称找最近的含复选框的区块，组标题会勾整组，最多 12 个；无复选框时点最近的按钮 / label；遇到 FORBIDDEN 名称拒绝），步骤选项 `report: true`（可选但没勾到时列入 `result.missed`，`fill_ditto.mjs` 结束时用 “!!” 列出要手动勾的项目）；`maps/ditto.json` 加 4 步；模拟页加 Exclusive add-ons（Release Protection 免费、Charts 付费不勾）与 Advanced Stores / AI Platforms / Audio Fingerprinting；`npm test` 6 项通过。**下次真实运行后看 `upload-log.json` 的 `missed`，按真实 DOM 修正。**
3. 0 dBFS 峰值（YuE2 结果常见）与 Vocals 长静音只提示不处理；如需要可在导出时加 −1 dBFS 限幅、给 Vocals 裁静音（用户旧发行有 `vocals-short`）。
4. 版权：本机作品多是他人歌曲（Katy Perry、Justin Bieber、告五人、方了个木等），不少是“保留原唱”；真实发行前必须确认是用户本人的歌和声音。流程只打印警告，不阻止。
5. 若将来升级到 1.8.x：把这里的命名规则搬进 `release_pack`（目前 1.8 的命名是“风格 Version”，不是用户格式），并重新加按钮。

---

# 进展 · Ditto 映射已按真实页面重写（2026-11-13，未正式交付，版本仍为 1.8.2）

## 用户要求

- 2026-11-13（本机 Claude Code 桌面应用，DESKTOP-L0BCUM2，i9-10900KF + RTX 2060，**不是应用电脑**）：“读交接继续”，随后“把 singmusic 仓库下载到这台电脑，演示从头到上传到平台的完整步骤”。

## 本次完成

- 本机没有 Git / Python / YuE2：仓库以分支 zip 下载到 `Documents\singmusic`（不是 Git 工作区），Node 22 便携版放在 `%LOCALAPPDATA%\SingStudio\node`。Sing Studio 后端无法运行，所以用 `Documents\singmusic-demo\make-demo-ep.ps1` 生成演示 EP（2 首 30 秒测试音 WAV、3000×3000 封面、歌词、`metadata.json`），`demo-studio.mjs` 在 18765 端口模拟 `/api/state`。这两个脚本不在仓库里。
- 用户登录 Ditto 后，看过真实 Release Builder（用测试草稿），重写 `automation/maps/ditto.json`，`node release-helper.mjs upload de0de0` 一条命令在真实 Ditto 上从仪表盘填到第 5 步 Review（71 步完成，6 步按预期跳过，约 84 秒），停在 **Complete release** 前。
- `fill-engine.mjs`：新增 `choose`（vue-multiselect：点开、输入、回车）、`click_until`（如日历的 Next month，最多 24 次）、目标 `visible: true`（Ditto 页面里有隐藏的重复对话框与下拉项）、步骤 `force`、`settle`（点击 / 上传后等待）、`unless`（某元素已显示就跳过）；`check` 已是目标状态时不再点击。`FORBIDDEN` 加入 `complete release`（Ditto 最后的按钮）。
- `release-helper.mjs` 的 `formData`：`release.language_label`（`Chinese (Mandarin) · 中文` → `Chinese (Mandarin)`）、`release.ai_value`（`not_ai` / `partially_ai` / `entirely_ai`）、`track.explicit_flag`。
- `test/mock-builder.html` 按真实结构重写（五步、标题检查对话框、multiselect、AI 下拉、保存后自动打开下一首、日历、Standard / Priority Distro、Complete release），`npm test` 5 项通过（Windows，本机 Chrome 无界面）。

## 真实 Ditto Release Builder（2026-11-13，已登录）

1. 仪表盘 `https://dashboard.dittomusic.com/music` → **Create Release** → 对话框 **Release Title** → **Get Started**，草稿地址 `/releases/<编号>/music/builder/1`。未登录时跳到 `login.dittomusic.com`（有 reCAPTCHA）。
2. **1 Upload**：`#AudioUploader`（wav / mp3 / flac，可多选）→ “Add a License” 提示（**I Understand**）→ `a.next` → 封面 `#ArtworkUploader`（JPG，正方形，≥ 1400×1400，≤ 10 MB）→ `a.next`。
3. **2 Details**：曲名取自文件名，`01 - …` 这类标题会弹 **Review Track Title**（`input[name=confirmTitle]` + **Confirm Title**），进入第 2 步时弹第 1 首，保存第 1 首后弹下一首。字段：`copyrightHolder` / `productionHolder`、年份下拉、Record Label（默认 Independent，没有改）、`#primaryGenre.id` / `#secondaryGenre.id` / `#language.id`（multiselect）、AI 单选 `input[name=ai-contribution]`、Artist Type、**+Add Artists** 打开 “Your Artists”（只能选账户里已有的艺人，目前 黄泽勋、黄诗涵；至少一个 Plan Artist）→ **Confirm**。曲目：**Edit Metadata**（开关式，再点会关上；保存后 Ditto 自动打开下一首）→ Track Title、`mixVersion`、ISRC（自动生成）、Add Lyrics?（`textarea[name=lyrics]` 或上传 .txt / .docx）、explicit、Track Credits 四类 Composer / Songwriter / Producer/Engineer / Performer，每类名字 + **AI Contribution Type**（No / Partly / Fully AI，Release 选 Partially AI 后出现），后三类还有 Role（multiselect）→ **Save Metadata**。没保存就离开会弹 “Unsaved changes”。
4. **3 Schedule**：日历 `Select date`（@vuepic/vue-datepicker，格子 `#dp-YYYY-MM-DD`，10 天内的日期只限 Priority Distro）、**Priority Distro +$40** / **Standard Distro（Included）**、发行时间、国家限制、是否发行过；付费附加（排行榜注册、预售、Release protection）。映射只选 Standard，不勾任何付费项。
5. **4 Stores**：默认已选全部 62 个标准商店（Select All Stores），Advanced Stores（YouTube Content ID 等）未选；映射保持默认。
6. **5 Review**：摘要（Release type 由 Ditto 判定，2 首显示为 Single；Price band Mid），按钮 **Complete release**——**由用户本人点**，之后可能进入付款 / 篮子（未查看）。

## 发现的问题（需要改 Sing Studio 或注意）

- **署名必须“名 + 姓”**：Track Credits 的名字没有空格会报 “First name and last name are required.”。中文名（如 黄诗涵）须写成带空格的形式；Sing Studio 的“署名真名”应提示或校验（本次演示用占位名 “Demo Tester”）。
- **艺人名必须是 Ditto 账户里已有的艺人**（Your Artists 列表），否则 “Pick artist” 会停下。
- 发行包文件名 `01 - 歌名 (版本).wav` 一定会触发标题检查；映射已处理，但也可以考虑改文件名。
- Ditto 会改大小写（`Lo-fi` → `Lo-Fi`）。
- 演示封面里写了账户名 WCY Mix 而不是艺人名，真实发行的封面须与艺人名一致（`release_pack.make_cover` 已按艺人名生成）。
- 测试草稿 6886054（手动查看）、6886096（调试）、6886135（一条命令完整跑到 Review）都没有点 Complete release，按用户要求已在仪表盘删除（In Progress 卡片上的删除图标 → Delete Release? → Delete）；12 个已上线发行未改动。

## 还要做的

1. 在应用电脑上用 Sing Studio 生成的真实发行跑一次 `upload <编号>`（艺人名用 Ditto 已有艺人、署名真名带空格），核对 `upload-log.json`；**用户本人核对并点 Complete release**，然后 `submitted <编号> [UPC]`。通过后把 `verified` 改为 `true`。
2. Sing Studio“发行上架”：署名真名提示 / 校验“名 姓”；艺人名提示须与 Ditto 艺人一致。
3. `upload-log.json` 把预期跳过（标题检查没出现、无副风格、无歌词）也算“没找到”，结果页提示会误导，可改为单独列出。
4. 正式交付：提升版本（如 1.8.3），同步 release.json、两个 package / lock、CHANGELOG、`automation/README.md`（字段映射一节、新动作 `choose` / `click_until` / `unless` / `visible` / `force` / `settle`）。本次改动还没有提交到 Git（本机没有 Git）。

## 原交接（2026-11-13 云端会话）里的步骤

> 下面是原来的待办，第 2–4、6 步已在上面完成，第 5、7 步仍待做。

## 在应用电脑上要做的

1. 拉取本分支，确认 Sing Studio 队列空闲；按 v1.8.0 一节完成未做的安装（`automation` 里 `npm install`、“发行上架”设置 EP 导出文件夹）。
2. 打开上传用的 Chrome：`node release-helper.mjs login ditto`，**用户本人登录** Ditto（两步验证 / 验证码由用户完成）。
3. 用 Claude in Chrome（或连接调试端口 9333 的上传用 Chrome）打开 `https://dashboard.dittomusic.com/music`，走一遍新建发行（Release Builder）：记录每一步的实际按钮文字、字段标签、下拉选项、文件上传控件（封面 / 音频的 `accept`）、AI 声明位置（第 2 步 No / Partially / Entirely AI，以及每首 Track Credits 的 No / Partly / Fully AI）、Track mix version、歌词、发行日期。**不点 Submit、不同意条款、不付款**。
4. 按实际页面修改 `automation/maps/ditto.json`：
   - `start_url` 现为 `https://dittomusic.com/`，改为 `https://dashboard.dittomusic.com/music`（核对登录后的真实入口）；`login_patterns` 按实际登录页地址更新。
   - 当前步骤是按帮助中心字段名猜的：Create New → Create Release → Standard Release → Release title / Primary artist / Record label / Primary genre / Secondary genre / Language / Copyright / Year → 封面 / 音频上传 → AI 勾选 → 每首曲目（`for_each: tracks`）→ Release date。逐项对照改正，补上缺的步骤（逐首 AI 等级、mix version、歌词、露骨歌词、署名）。
   - 全部核对后把 `verified` 改为 `true`。
5. 用一个真实发行跑 `node release-helper.mjs releases` → `upload <编号>`，核对 `upload-log.json` 里“没找到”的项为零或已解释；**由用户本人核对并点 Submit**，然后 `submitted <编号> [UPC]`。
6. 更新 `automation/test/mock-builder.html` 使其与真实页面结构一致，`npm test` 通过。
7. 把实际字段顺序、被平台退回的原因写进本文件；正式交付时提升版本（如 1.8.3）并同步 release.json、两个 package / lock、CHANGELOG、README（automation）。

## 注意

- Ditto 禁止声音克隆 / 模仿，不接受刷量式重复版本；只发行用户本人声音的版本，每个 EP 只走一个平台。
- 不上传歌曲、歌词、Cookie、截图里的账户信息到 Git；验证报告须脱敏。

---

# Sing Studio v1.8.2 · 2026-10-29

## 本次交付

- 用户要求（2026-10-29）：“把版本 A B C D E F G 的显示改成数字，方便知道是哪首歌”，并“删除速度设置”。问答确认：数字用于界面上所有地方（旧作品也显示数字，A = 1、B = 2 …）；要删的速度设置是**风格智能默认里的速度**（用户截图里亚洲 DJ 版作品名带 “Tempo 105% / 110% / 115% / 120%”），不是变调变速、不是自动变速版本。
- 界面 `App.jsx`：`letters` 改为 `numbers`（"1"–"20"），去掉 `versionLetter`，新增 `variantNumber`（字母 → 数字），`variantOrder` 改为按数字比较；所有显示字母的地方改为“版本 N”（版本数量选项、目标风格、补充要求、换声勾选与 `voiceText`、逐首风格、自定义风格对话框、确认对话框、队列行与勾选标签、作品卡片与 `kindBadge`、试听标签、全部风格说明）。智能默认相关文字改为不改变速度。
- 后端：`styles.json` 六种亚洲 DJ 版的 `defaults` 去掉 `tempo`；`generation_controls.apply_smart_defaults` 只接受 `semitones`（风格与演唱者都一样），`unchanged` 只剩 `semitones`。后端保存的版本仍是字母（`variant`、`LETTERS`、`version_letter`、换声 `versions` 列表都不变），所以已有作品、队列与设置无需迁移。
- 版本源、两个 package / lock、README、CHANGELOG 同步为 1.8.2；新增 `VALIDATION-v1.8.2.json`（`passed: false`）。`deploy-release.ps1` 文件清单无需变化（没有新文件）。

## 本次验证（云端开发容器，Linux，无 YuE2 / Seed-VC / 应用电脑运行时）

- 前端生产构建与 4 项打包测试通过。
- 后端：`test_styles`（7）、`test_versions`（5）、`test_all_styles`（8）、`test_controls`（6）通过。其余测试需要应用电脑的本机运行时（`local-test/bin/ffmpeg.exe`、YuE2 样本等），在本容器里报错；用未改动的 main 跑结果完全相同，不是这次改动造成的。
- 用真实 `service` 建一个 12 个版本的批次（慢摇、Vinahouse、Funkot、Jungle Dutch、Melbourne Bounce、抖音 DJ、Jazz、Lo-fi、R&B、Rap、Pop、Rock，统一降 1 个半音、智能默认开启）：DJ 风格的 `smart_defaults` 只有 `{"mode": "preserve"}`，名称如 `Vinahouse Lady Gaga - Poker Face (Lyrics) (Key -1)`，不再带 Tempo。
- 用这份状态在无界面 Chrome 里打开构建后的界面：批量改编（“2 个版本 · 版本 1–2”“版本 1 · 目标风格”、智能默认说明）、生成队列（版本 1 / 2 / 3）、我的作品（版本 4 / 5 / 6 / 7 按数字排序），无控制台错误。
- **未完成：** 应用电脑上的部署与实际使用；v1.8.0 起的应用电脑实测（adjust、voice、variety）仍未完成。

## 在应用电脑上

- 与 v1.8.0 相同（见下面 v1.8.0 一节）。只更新界面与智能默认时，也可以在 `npm run build` 之后按原流程用 `deploy-release.ps1` 更新（先确认队列空闲）。

---

# Sing Studio v1.8.1 · 2026-10-26

## 本次交付

- 用户问“能不能用命令行”：已说明 `release-helper.mjs` 本身就是命令行工具；用户要求加 `build <id>` 与一步完成的 `upload`，让整个流程不需要 n8n 也能在命令行完成。
- `automation/release-helper.mjs`：`releases`、`build`、`upload [--rebuild]`、`resolveId`（6 位以上唯一前缀，只在未删除的发行里找）；`find` 改用 `resolveId`；`fill`、`submitted` 也接受前缀。`build` 通过 Sing Studio 的 `POST /api/releases/<id>/build` 生成并每秒查询一次（最长 30 分钟），要求 `export_path` 存在。Sing Studio 后端与界面没有改动。
- 版本源、两个 package / lock、CHANGELOG、README（automation）同步为 1.8.1；新增 `VALIDATION-v1.8.1.json`（`passed: false`）。

## 本次验证

- `automation` 5 项 Node 测试通过（无界面 Chrome）；后端回归未改动（v1.8.0 的 86 项）。
- 替代安装的真实 Sing Studio：`releases` → `build 18e09664`（8 位前缀）生成并复制到导出文件夹 → `upload`（沿用）→ `upload --rebuild` → `build 999999` 报“找不到”，填写都在模拟上传页上、未点 Submit；测试配置、导出文件夹设置与测试 Chrome 已清理。

## 在应用电脑上

- 与 v1.8.0 相同（见下一节）。命令行用法见 `automation/README.md` 的“命令行”一节。

---

# Sing Studio v1.8.0 · 2026-10-24

## 本次交付

- 用户确认需求（2026-10-24，三轮问答 + 认可 Ditto 流程）：作品编辑完成后发行到音乐平台。歌曲都是用户本人原创，只发行用户本人声音的版本；平台为 **OFFstep 与 Ditto Music，每个 EP 只走其中一个**（用户最初想两个平台发同一个 EP，告知重复发行会被 Content ID / 平台判重下架后改为“不同 EP 各走一个”）；发行形式是同一首歌几个版本组成 EP / 专辑；“发布”只指提交到商店（不发社交媒体）；自动命名 + 自动生成封面、上传前由用户确认；做成 Sing Studio 里的“发行上架”页；歌曲在应用电脑上；每次由用户选发行日期。用户要求“全自动上传”：已说明两个平台都没有公开上传 API，只能在用户已登录的浏览器里由 Claude 按清单代填；登录、验证码、同意条款、付款与最后的 Submit 必须由用户本人完成。
- Ditto 规则（2026-10-24 读取帮助中心）：音频 WAV / MP3、至少 16-bit / 44.1 kHz 立体声、避免长段静音；封面 JPG、正方形、建议 3000 × 3000、RGB、≤ 10 MB，只能有艺人名与发行名称且须与资料一致；歌词每行一句、段落间空行、行尾无标点、重复段落写全；版本写在 Track mix version；Release Builder 第 2 步声明 AI（No / Partially / Entirely AI，Partially 时逐首 Track Credits 设 No / Partly / Fully AI，署名填本人而不是 AI 工具）；建议至少提前两周；ISRC / UPC 可由平台生成。Ditto 禁止声音克隆与模仿，不接受刷量式重复内容。OFFstep 的上传页面没有核对。
- `release_pack.py`（新）：命名（`title_case`、`song_title`、`style_version`、`version_text`）、`credits` / `release_ai`、`format_lyrics`、`release_type`、`apply`（字段校验）、`review`（问题 / 提醒 / 发行类型 / AI 声明）、`make_cover`（Pillow，Windows 字体 msyhbd / msyh，找不到时 Arial 或默认字体）、`export_wav`（FFmpeg `aresample=44100:dither_method=triangular`、`pcm_s16le`、去标签）、`checklist` 与 `build`（写入 `pack.new` 后整体替换）。
- `service.py`：发行存在 `data/releases/<id>/release.json`；`root_jobs`（作品来自哪些 YuE2 生成：变调变速 / DJ 版追溯父作品，串烧与组曲取全部部分）、`work_lyrics`、`release_entries`、`public_release`；新建 / 加入作品 / 修改（曲目只能重排、改名、移出，新作品走 `tracks` 路由）/ 后台生成（令牌防止旧的生成覆盖新状态）/ 打开文件夹（`os.startfile`）/ 已提交 / 重新编辑 / 删除 / 恢复；封面预览按 `cover_key` 缓存为 `cover-<key>.jpg`；`send_file` 支持 `image/jpeg`；启动时把中断的生成标为失败。
- 界面 `App.jsx` / `styles.css`：侧栏“发行上架”（未提交发行数）、发行标签列表、资料表单（平台、名称、艺人、署名真名、厂牌、主 / 副风格带建议列表、语言、版权、日期、UPC）、封面预览与“换一张封面”、曲目（曲名、版本、露骨歌词、上移 / 下移 / 移出、商店显示名、来源作品、AI 声明标签、歌词来源）、问题与提醒、发行包（状态、路径、文件与检查结果、生成 / 打开文件夹 / 已在平台提交 / 重新编辑 / 删除）、备注；“加入作品”对话框（按歌曲分组，已在其他发行的作品不可选）与“已提交”对话框（可填 UPC）。改动即时显示、停顿 0.45 秒后保存，生成前先保存。
- `deploy-release.ps1` 文件清单加入 `release_pack.py`；`.gitignore` 允许 `release_pack.py`、`test_release.py`、`VALIDATION-v1.8.0.json`；版本源、package / lock、README、CHANGELOG 同步为 1.8.0；`sing-studio-batch-preview/AGENTS.md` 记录本次确认的需求。

- n8n 自动上传（同日第二轮问答）：用户比较 ComfyUI 与 n8n 后选 n8n，平台仍用 Ditto / OFFstep，自动化做到 Submit 前、由用户本人点 Submit；Sing Studio 自动把编辑好的歌曲按 EP 名放进文件夹，n8n 读这个文件夹上传；只用 n8n 表单（不发 Telegram / 邮件）；n8n 装在应用电脑。说明过：Ditto / OFFstep 没有上传 API，n8n 只能驱动网页；完全无人值守需要有 API 的平台（如 LabelGrid，约 119 美元 / 月起，未核实）。
- EP 导出文件夹：`service.py` 的 `release_settings` / `save_release_settings`（存 `data/release-settings.json`），`build_release` 生成后调用 `release_pack.export`，失败只记 `export_error` 不影响发行包。界面在“发行上架”顶部加导出文件夹输入框，发行包区域显示 EP 文件夹路径。
- `automation/`（新）：见其中 README 的安装步骤。设计要点：n8n 2.x 默认禁用 Execute Command，须设 `NODES_EXCLUDE="[]"`；助手脚本每次输出一行 JSON、正常结束（不用 `process.exit`，否则 Windows 上 Node 会以 `UV_HANDLE_CLOSING` 断言崩溃，n8n 报错）；上传用的 Chrome 用 `--remote-debugging-port=9333 --user-data-dir=%LOCALAPPDATA%\SingStudio\upload-chrome` 独立启动，脚本只连接、结束时断开，表单保持打开；附件用 CDP `DOM.setFileInputFiles` 交路径（Playwright 的 `setInputFiles` 经 CDP 连接时超过 50 MB 会拒绝）。

## 本次验证（开发电脑 Xeon + GTX 1070，无 YuE2 / Seed-VC）

- 前端生产构建与 4 项打包测试通过。后端 86 项回归通过：原有 78 项与新增 `test_release.py` 8 项（真实 FFmpeg 导出、Pillow 封面、EP 导出文件夹）。`automation` 3 项 Node 测试通过（无界面 Chrome）。
- n8n 端到端（n8n 2.44.6、Node 24，临时安装在开发电脑，`import:workflow` + `publish:workflow`，未建账户）：替代安装设置导出文件夹并重新生成测试发行 → 表单第 1 页 → 第 2 页列出 “夏天的风 Summer Wind · Ditto Music · 3 首 · 2026-11-20” → 助手在无界面的上传 Chrome 里用 Ditto 映射填写模拟上传页（22 项完成，模拟页没有的 5 项列为没找到，含一个 70.6 MB 的 WAV）→ 第 3 页显示结果 → 选“已点 Submit”并填 UPC → 结束页“已记录提交”，EP 文件夹有 `submitted.json`，替代安装的发行变为已提交、UPC 已存。另走一遍“先保留”分支。助手结束后 Chrome 里的表单仍打开、已填写、状态仍为未提交。测试用的 n8n、Chrome 与配置已清理；替代安装里的测试发行现为“已提交”。仍须设 `PYTHONUTF8=1`。
- 隔离浏览器实际操作（替代安装 `rt-voice`，队列暂停）：新建发行（Ditto Music）→ 加入作品对话框按歌曲分组 → 加入 3 个作品，自动名称为 Demo Song (Lo-fi Version) / (Lo-fi Version, Slowed) / (Jazz Version)，显示 AI 声明标签；填写前列出缺少的资料，输入发行名称与艺人名后封面重画；生成发行包（3 个 44.1 kHz / 16-bit WAV、封面、metadata、上传清单），显示文件、峰值与试听起点；375 px 宽单列、无横向滚动；无控制台错误。替代安装的 `data/releases/` 里留有这个测试发行。
- **未完成：** 用发行包在 Ditto / OFFstep 网站真正上传一次（Release Builder 实际字段顺序、OFFstep 表单；`maps/ditto.json` 仍是 `verified: false`）；应用电脑上安装 n8n 并导入流程；应用电脑上的真实生成与试听。`VALIDATION-v1.8.0.json` 为 `passed: false`，所需基准仍为 `adjust`、`voice`、`variety`。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 与 v1.7.0 相同：Seed-VC（如未安装）、`npm ci` / `npm run build` / `npm run test:sites`、全部 13 个 `test_*.py`（应用电脑的 ace-env 须有 Pillow，`test_release.py` 会用到）。
2. 三项实测都加 `--validation dual-version\VALIDATION-v1.8.0.json`，都通过后确认队列空闲，用 `deploy-release.ps1` 更新应用。
3. n8n：按 `automation/README.md` 安装依赖、登录上传用的 Chrome、安装 n8n（`NODES_EXCLUDE="[]"`）、导入并激活 `automation/n8n/sing-studio-upload.json`，在“发行上架”设置 EP 导出文件夹。
4. 第一次发行：登录 Ditto 后让 Claude 在上传用的 Chrome 里看一次 Release Builder，按实际页面修好 `automation/maps/ditto.json` 并设 `verified: true`；之后用 n8n 表单上传，用户本人核对并点 Submit。把实际字段顺序、被平台退回的原因记到本文件。

## 已知限制

- 平台没有公开上传 API，上传须在网站上完成；规则按 2026-10-24 的 Ditto 帮助中心，平台改版后清单可能需要更新。OFFstep 的字段没有核对。
- 版本说明（如 `Cinematic Orchestra Version`、`Lo-fi Version, Slowed`）是否被商店接受以平台审核为准；Ditto 只举例了 Remix、Live、Demo、Acoustic、Instrumental 等。
- 封面是程序生成的抽象图案；如想用自己的图片，目前需在上传时替换 `cover.jpg`（只能写发行名称与艺人名）。
- 发行包在应用电脑本机，“打开文件夹”只在 Windows 上可用。
- n8n 提示“在容器外运行已弃用，将来版本须用官方 Docker 镜像”：放进 Docker 后 Execute Command 无法启动本机 Chrome、读不到本机路径。目前用 npm 安装（已测 2.44.6）并固定版本；将来若必须用 Docker，需要把助手改成本机的小服务，由 n8n 通过 HTTP 调用。
- 网站改版、两步验证或验证码出现时填写会在那一步停下，其余按《上传清单》手动完成。

## Git

- 本分支 `feature/release-tab-v1.8.0` 基于 main（v1.7.0 合并提交 `394be2e`），以 main 为目标开 PR；合并后打 `v1.8.0` 标签。不得强制推送或覆盖标签。

---

# Sing Studio v1.7.0 · 2026-10-22

## 本次交付

- 用户确认需求（2026-10-22，两轮问答）：要“一次下载全部类型的风格”——确认含义是**一次生成全部风格**（不是打包下载；ZIP 下载按钮用户明确不要）；做成“全部风格”开关（统一 + 逐首），全部风格时自动不生成变速版本。说唱“缺少”的原因是用户本机应用仍是 v1.5.0（v1.6.0 已合并但未部署）；另外要更多说唱风格：选了 Rap、Melodic Rap、Drill、Emo Rap（没选中文 / 粤语说唱与马来说唱）。发布方式：v1.7.0 分支 + PR，只推送 Git，本次不做应用电脑实测与部署。
- 风格目录 `styles.json`：说唱组改为 Rap、Hip-hop、Trap、Boom Bap、Melodic Rap、Drill、Emo Rap、Phonk，新增 4 种都带“全新演绎 + 自由旋律”智能默认，共 55 种。默认 20 种的第 14、17、20 项改为 Rap、Melodic Rap、Drill。
- `generation_controls.py`：`ALL_STYLES`（按组顺序）、`MAX_SONG_JOBS`（全部风格 + 组曲 = 58，用于种子上限）、`version_letter`（A–Z 后接 AA、AB …）。`LETTERS` / `MAX_VERSIONS` 不变（换声开关仍是 A–T 20 个）。
- `voice_swap.for_all_styles`：全部风格的歌曲只有全部 20 个版本开关都打开时才换声（界面显示一个开关，同时打开或关闭 20 个）。
- `service.py`：设置 `all_styles`（布尔，默认 false，旧值无效回退）、逐首 `track.all_styles`（布尔或 null 跟随）；`expand_item` 在 `all_styles` 时按 `ALL_STYLES` 展开（忽略请求里的 variants）、`speed_variants=False`、换声用 `for_all_styles`、不受 20 版本与“组曲后超过 20”的限制；版本字母改用 `version_letter`。
- 界面 `App.jsx` / `styles.css`：统一设置“全部风格”开关、分组风格清单与用时估算（开启时版本数停用，各版本风格、按组填充与各版本补充要求隐藏）；换声面板单开关（`VoiceControls` 的 `every`）；变速面板注明不生成；逐首“全部风格”下拉，开启时版本数停用并显示 A–BC 说明；底部、确认对话框（“全部风格”一行与用时提醒）、使用说明；“我的作品”版本排序改为先按字母长度（A … Z、AA …）。顺带把“每批最多 100 首”提示里的队列容量 500 改为 2000。
- `benchmark_variety.py`：新增 4 次有词说唱生成（Rap、Melodic Rap、Drill、Emo Rap，占位歌词、自由旋律，检查歌词与 `cot=off` 送到引擎），约多 4 分钟。
- 版本源、package / lock、README、CHANGELOG 同步为 1.7.0；`.gitignore` 允许清单加入 `test_all_styles.py` 与 `VALIDATION-v1.7.0.json`。`deploy-release.ps1` 文件清单无需变化（没有新模块）。

## 本次验证（开发电脑 Xeon + GTX 1070，无 YuE2 / Seed-VC）

- 前端生产构建与 4 项打包测试通过。后端 78 项回归通过：原有 70 项（`test_versions.py` 的第 20 个默认风格改为 Drill）与新增 `test_all_styles.py` 8 项。仍须设 `PYTHONUTF8=1`。
- 隔离浏览器实际操作（替代安装 `rt-voice`，队列暂停）：开启“全部风格”后服务端保存且刷新后保留；55 种风格分组清单（说唱 8 种）；换声单开关；确认对话框“1 首 → 58 个完整版本 + 1 首管弦组曲”；入队 58 个任务（A R&B … BC Music Box，组曲 BD–BF），Rap / Melodic Rap / Drill / Emo Rap 为 W / AA / AB / AC、全新演绎 + 自由旋律，变速版本 0 个，测试任务已移除；逐首改为“按版本数”后恢复该曲 2 个版本；375 px 宽无横向滚动；无控制台错误；替代安装的设置已恢复。
- **未完成：应用电脑上的真实生成与试听**（尤其新说唱风格是否真的“说唱”而不是唱，以及全部风格一整批的实际用时）。`VALIDATION-v1.7.0.json` 为 `passed: false`，所需基准仍为 `adjust`、`voice`、`variety`，三项都通过后才能用 `deploy-release.ps1` 部署。v1.3.0–v1.6.0 的应用电脑实测同样尚未完成；部署 v1.7.0 会一并带上 v1.6.0 的全部内容。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 先按 v1.4.0 一节完成 Seed-VC 的下载与安装（如尚未完成）。
2. 拉取合并后的 main（或本分支），在 `sing-studio-batch-preview/` 运行 `npm ci`、`npm run build`、`npm run test:sites`。
3. 回归：用 ace-env 的 Python、设置 `SING_LOCAL_TEST` 与 `PYTHONUTF8=1` 后运行全部 12 个 `test_*.py`。
4. 实测（输出目录放在 Git 外）：`benchmark_adjust.py`、`benchmark_voice.py`（参数同 v1.4.0 一节）与 `benchmark_variety.py`（参数同 v1.6.0 一节，约 20 分钟），都加 `--validation dual-version\VALIDATION-v1.7.0.json`。
5. 三项都通过后（`passed: true`），确认队列空闲，用 `dual-version\deploy-release.ps1 -AppRoot <现有 sing-studio 目录>` 更新应用。
6. 试听：4 种新说唱风格的有词结果（是否说唱原歌词、节奏感），再选一首短歌开启“全部风格”跑一整批，记录实际用时与听感到本文件。

## 已知限制

- 全部风格每首 55 个完整生成，按约 3.5 分钟生成一个 3 分钟版本估算约 3 小时；队列容量 2000 约容纳 36 首。全部风格只用统一要求，没有各版本补充要求，换声只能全部开或全部关。
- 说唱风格仍是给 YuE2 的文字要求，模型不一定真的说唱，须试听确认。

## Git

- 本分支 `feature/all-styles-rap-v1.7.0` 基于 main（v1.6.0 合并提交 `6b3ac11`），以 main 为目标开 PR；合并后打 `v1.7.0` 标签。不得强制推送或覆盖标签。

---

# Sing Studio v1.6.0 · 2026-10-21

## 本次交付

- 用户确认需求（2026-10-21，三轮问答）：要更多音乐变化——童声指“小朋友在唱”，用“YuE2 童声要求 + 本机变声处理”实现；说唱用原歌词；DJ 四项都要（亚洲 DJ 版、Club EDM、DJ 串烧、DJ 效果）；管弦与经典四项都要（电影管弦、古典、经典老歌、组曲按“分段切换”）；新增演唱者合唱团、男女对唱、歌剧；风格组亚洲、乐队、世界与拉丁、轻松与趣味全部加入；风格智能默认；一次发布全部功能；每首最多 20 个版本。另一项是我替用户定的：童声不用于保留原唱——`AGENTS.md` 规定原唱模式不改变录音的人声。
- 风格目录 `dual-version/styles.json`（界面与后端共用）：9 组 51 种风格，每种有英文编曲描述、中文名与可选智能默认；7 种演唱者（含 kid 的 +2 半音默认）；组曲三部分（风格、Suite I/II/III 标签、乐章描述）。`generation_controls.py` 从中读取 `STYLE_TAGS`、`GENDERS`、`DEFAULT_STYLES`（20 种，前 10 种与 v1.5.0 相同）、`SUITE`；新增 `style_info`、`apply_smart_defaults`、`validate_suite`；`MAX_VERSIONS` 20、`LETTERS` A–T；`text_list` 与 `voice_swap.validate` 把 v1.5.0 的 10 项列表补齐到 20 项。
- `service.py`：批次逐首拆成 `expand_item`——智能默认按版本风格应用（`smart_defaults` 开关、`explicit` 逐首字段，记录在任务 `smart_defaults`），组曲另加三个部分（参考旋律、无换声、无变速、`suite_part`，名称附 Suite I/II/III）；请求里的 `smart_applied` / `suite_part` 会被丢弃。原曲分析只在模式与变调变速相同的版本间复用。演唱者 kid / duet / choir 不换声；kid 任务带 `kid: true`，名称附 `Kid Voice`。新增 `finished_work`、`queue_derived`（派生任务通用，名称累加父任务的所有说明）、`create_dj`、`create_mix`、`queue_suite`（三部分都完成时只派生一次，`data/suites/<id>.json` 标记）；效果队列处理 adjust / dj / mix / suite；队列容量 `QUEUE_LIMIT` 2000；设置新增 `smart_defaults`、`suite`，逐首新增 `suite`；新路由 `POST /api/jobs/<id>/dj`、`POST /api/mix`。
- `engine.py`：kid 任务生成后 `separate-generated` → `kid_voice.convert`；`run_effect` 处理 dj / mix / suite；`validate` 分块读取音频（长串烧不占满内存），派生作品长度以实际渲染为准，MP3 超时随长度增加；结果说明附童声与各派生说明。
- 新模块 `kid_voice.py`（八度判断按 pYIN 中位音高 < A3；Rubber Band 只用于升八度且 `formant=shifted`，共振峰全部由频谱包络变形决定——实测 FFmpeg 8.1.1 的 `formant=preserved` 向上只部分有效、向下无效）、`dj_tools.py`（节拍与 Krumhansl 调性、Build-up 与 Drop、滤波渐入、回声结尾、自动排序、统一速度的串烧与低音交换、软限幅流式写出）、`suite.py`（安静点、起音包络对齐且在重复节拍中取最小位移、等功率交叉淡化）。
- 界面 `App.jsx` / `styles.css`：分组下拉风格选择与智能默认提示、按风格组填充 / 随机、智能默认开关、演唱者（含说明）、童声等不换声提示、管弦组曲面板与逐首开关、20 个版本；“我的作品”新增“DJ 效果”对话框、“DJ 串烧”勾选条与对话框（排序、自动排序、过渡拍数、名称）；作品卡片、队列行、详情与确认对话框显示新信息。修正：新对话框的复选框在状态更新函数里读取 `e.target` 导致点击不生效，改为先取值。
- 版本源、package / lock、README、CHANGELOG 同步为 1.6.0；`deploy-release.ps1` 文件清单加入 `kid_voice.py`、`dj_tools.py`、`suite.py`、`styles.json`；`.gitignore` 允许清单加入新模块、测试、`benchmark_variety.py` 与 `VALIDATION-v1.6.0.json`。

## 本次验证（开发电脑 Xeon + GTX 1070，无 YuE2 / Seed-VC）

- 前端生产构建与 4 项打包测试通过。后端 70 项回归通过：原有 48 项（`test_versions.py` 改为 20 个版本并新增旧设置补齐，共 5 项）与新增 `test_styles.py` 7、`test_kid_voice.py` 4、`test_dj.py` 6、`test_suite.py` 4。中文 Windows 控制台须设 `PYTHONUTF8=1`，否则 `test_voice.py` 的自检按 GBK 读取中文输出而报错（v1.6.0 之前就存在的环境问题）。
- 真实 FFmpeg（含 Rubber Band）处理合成音频：童声共振峰上移且音高不变、低声部升八度；Build-up 的 Drop 落在能量跳升处、前半拍静音、其余不变；回声结尾在结尾前 8 拍的拍点截断并延续 8 拍；三首 120 / 126 / 62 BPM 的串烧统一到同一速度、过渡正好 8 拍、音量拉平、无削波；组曲在安静处切换并对齐 150 ms 的偏移。
- 隔离浏览器实际操作（替代安装 `rt-voice`，队列暂停）：20 个版本、按“亚洲 DJ 版”填充并保存 20 种不同风格（v1.5.0 的 10 项设置自动补齐）；智能默认提示；童声提示与“童声不换声”；组曲开关与三部分；确认对话框“5 个完整版本 + 1 首管弦组曲”；入队后 A/B 为保留原唱 + 速度 105% / 115%，C–E 为童声组曲部分且 D、E 复用 C 的分析（测试任务已移除）；DJ 效果三项勾选与名称预览、手动渲染为 29.7 秒新作品；串烧勾选、排序、8 拍、中文名称，手动渲染为 79.4 秒并单独成组；375 px 宽无横向滚动；无控制台错误。
- **未完成：应用电脑上的真实生成、童声处理与组曲的实测、主观试听。** `VALIDATION-v1.6.0.json` 为 `passed: false`，所需基准为 `adjust`、`voice` 与新增的 `variety`，三项都通过后才能用 `deploy-release.ps1` 部署。v1.3.0–v1.5.0 的应用电脑实测同样尚未完成。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 先按 v1.4.0 一节完成 Seed-VC 的下载与安装（如尚未完成）。
2. 拉取本分支（或合并后的 main），在 `sing-studio-batch-preview/` 运行 `npm ci`、`npm run build`、`npm run test:sites`。
3. 回归：用 ace-env 的 Python、设置 `SING_LOCAL_TEST` 与 `PYTHONUTF8=1` 后运行全部 11 个 `test_*.py`。
4. 实测（输出目录放在 Git 外）：`benchmark_adjust.py`、`benchmark_voice.py`（参数同 v1.4.0 一节），以及 `dual-version\benchmark_variety.py --runtime <local-test> --output <Git 外目录> --source <本机歌曲或纯伴奏> [--start <秒>] --validation dual-version\VALIDATION-v1.6.0.json`。variety 用同一段 30 秒原曲：8 种代表风格（每组一种）、童声 / 对唱 / 合唱 / 歌剧（自由重创、占位歌词）、三个组曲部分与组曲、DJ 效果与两首串烧；约 15 分钟。
5. 三项都通过后（`passed: true`），确认队列空闲，用 `dual-version\deploy-release.ps1 -AppRoot <现有 sing-studio 目录>` 更新应用。
6. 试听：新风格是否像所选风格（尤其亚洲 DJ 版与说唱）、童声 / 对唱 / 合唱 / 歌剧是否被遵从、童声处理是否自然（`kid-voice.json` 的八度与共振峰，对比 `generated.wav`）、组曲转换点、DJ 效果的拍点、串烧过渡。把听感与用时记录到本文件。

## 已知限制

- 风格、演唱者与说唱是给 YuE2 的文字要求，模型不一定遵从；童声、对唱、合唱尤其需要试听确认。智能默认的速度是固定比例，不按原曲 BPM 计算。
- 童声处理只作用于新生成的人声：UVR 未分干净的伴奏里若残留生成人声，会听到未处理的成人声影子；大幅升八度可能有颗粒感。
- 节拍与调性由 librosa 估计；节奏不明显或变速的歌曲，Drop 位置、回声拍点、串烧过渡和组曲对齐可能不准。速度差超过约 16% 的歌曲在串烧中不强行对齐。
- 每首 20 个版本 + 变速版本最多 80 个作品；按之前约 3.5 分钟生成一个 3 分钟版本估算，20 个版本需要一个多小时。队列容量 2000 包含派生任务。

## Git

- 本分支 `feature/music-variety-v1.6.0` 基于 main（v1.5.0，`fc15ab8`），以 main 为目标开 PR；合并后打 `v1.6.0` 标签。不得强制推送或覆盖标签。
- Git 只包含维护源码、文档及脱敏验证报告；替代运行环境、测试音频与作品均在 Git 外。

---

# Sing Studio v1.5.0 · 2026-10-19

## 本次交付

- 用户确认需求（2026-10-19）：在每首 1–10 个版本之上，每个版本完成后再自动得到 3 个变速版本，一次最多 40 个作品。三个预设固定为 Speed Up（速度 1.12 ×、升 1 个半音）、Slowed（0.85 ×、降 2 个半音）、Super Slowed（0.75 ×、降 3 个半音）；速度与音高**分别设定**（不是唱片式音高随速度），**不加混响**；由已完成的版本在本机后处理，不用 YuE2 重新生成；适用于全新演绎、保留原唱与纯音乐；统一设置一个开关，默认开启；名称用英文预设名；基于 PR #2（v1.4.0）另开分支与 PR。
- `dual-version/audio_adjust.py`：新增 `PRESETS` 与 `preset(name)`；`validate()` 接受可选 `preset` 字段，且只在调整与预设完全一致时保留（名称不会与实际声音不符）；`label()` 对带预设的调整返回预设名，作品名因此为 `Lo-fi 歌名 (Speed Up)`，换声作品为 `(Original Voice, Speed Up)`，再变调变速时继续累加。
- `dual-version/service.py`：设置新增 `speed_variants`（布尔，默认 `true`，旧值非布尔时回退为开启；`/api/settings` 校验）；逐首 `track.speed_variants`（布尔，空值跟随统一，`/api/tracks` 校验，旧值无效时按跟随处理）；`prepare_job` 把每个任务的 `speed_variants` 写入 config 与 job（排队后改设置不影响）；`create_adjustment` 拆出 `queue_adjustment(identifier, adjust, auto)`（需持有 LOCK）；新增 `queue_speed_variants(meta)`：父任务完成且已保存后按 `PRESETS` 顺序各派生一个 `kind: adjust` 任务（`auto: true`、同 `group_id` / `variant`），派生的 id 记入父任务 `speed_variant_ids`，失败记入 `speed_variant_errors`，只派生一次（重启恢复或重复调用不会重复）；手动变调变速另存的作品（`kind: adjust`）不再派生。`finish_attempt` 成功时先保存完成状态再派生。
- 界面 `App.jsx` / `styles.css`：统一设置新增“加速与慢速版本”面板（开关、三张预设卡、说明）；设置随其他统一设置自动保存并在刷新后恢复；批次每项带 `speed_variants`（逐首优先于统一）；逐首“单独调整”新增“加速与慢速版本”下拉（跟随统一 / 生成 3 个变速版本 / 只生成原速版本），计数按每首实际设置累计；底部“共 N 个版本，另加 3N 个变速版本”、确认对话框“N 个完整版本 + 3N 个变速版本”、入队提示作品总数；作品卡片对自动派生作品显示预设名与版本字母及“自动变速版本 · 本机处理”。
- 版本源、package / lock、README、CHANGELOG 同步为 1.5.0；`.gitignore` 允许清单加入 `test_speed_variants.py` 与 `VALIDATION-v1.5.0.json`。`deploy-release.ps1` 文件清单无需变化（没有新模块）。

## 本次验证（开发电脑 Xeon + GTX 1070，无 YuE2 / Seed-VC）

- 前端生产构建与 4 项打包测试通过。
- 后端：新增 `test_speed_variants.py` 7 项通过（含逐首开关）；原有 8 项 HTTP / 队列、6 项控制、6 项纯音乐、8 项变调变速、4 项多版本、9 项换声回归通过（共 48 项）。其中一项用真实 FFmpeg 渲染 Speed Up：时长为 1/1.12、音高升 1 个半音、文件名带 `(Speed Up)`、父作品 WAV 不变。
- 隔离浏览器实际操作（替代安装、暂停的队列）：面板与三张预设卡显示、默认开启；关闭后标题、底部计数与保存的设置同步改变，重新开启恢复；确认对话框显示“1 首 → 2 个完整版本 + 6 个变速版本”；逐首改为“只生成原速版本”后底部与对话框的变速计数随之减少，刷新后保留；对一个已完成的换声作品按工作线程方式派生并渲染三个变速版本后，“我的作品”在同一首歌下显示 `Speed Up · A` / `Slowed · A` / `Super Slowed · A` 卡片，名称为 `Lo-fi Demo Song (Original Voice, Speed Up)` 等；无应用控制台错误。
- **未完成：应用电脑上的真实生成后自动派生、三种变速的主观试听、处理用时。** `VALIDATION-v1.5.0.json` 为 `passed: false`，所需基准仍是 `adjust` 与 `voice`（变速版本走同一条变调变速管线），两项通过后才能用 `deploy-release.ps1` 部署。v1.4.0 的 Seed-VC 安装与实测同样尚未完成，见下一节。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 先按 v1.4.0 一节完成 Seed-VC 的下载与安装（如尚未完成）。
2. 拉取本分支（或合并后的 main），在 `sing-studio-batch-preview/` 运行 `npm ci`、`npm run build`、`npm run test:sites`。
3. 回归：用 ace-env 的 Python 并设置 `SING_LOCAL_TEST` 后运行 `test_controls.py`、`test_instrumental.py`、`test_adjust.py`、`test_versions.py`、`test_voice.py`、`test_speed_variants.py`、`test_backend.py`。
4. 实测：`benchmark_adjust.py` 与 `benchmark_voice.py` 均加 `--validation dual-version\VALIDATION-v1.5.0.json`（参数同 v1.4.0 一节）。
5. 两项都通过后（`passed: true`），确认队列空闲，用 `dual-version\deploy-release.ps1 -AppRoot <现有 sing-studio 目录>` 更新应用。
6. 试听：生成一首 2–3 个版本的歌，等每个版本完成后在“我的作品”对比原版本与 Speed Up / Slowed / Super Slowed：重点听变速后的音色是否自然、人声是否发虚、Rubber Band 与 atempo 的差别（`adjust.json` 的 `method`）。把听感与三个派生任务的实际用时记录到本文件。

## 已知限制

- 变速版本只改速度与音高，不改旋律与编曲；大幅变速（0.75 ×）在 atempo 方式下可能有颗粒感，Rubber Band 更好。
- 队列容量 500 包含派生任务；队列满时派生失败只记录在父任务的 `speed_variant_errors`，不自动补派生。
- 派生任务使用“效果”队列，CPU 处理；与 YuE2 生成并行时会占用 CPU，实际影响未在应用电脑测量。

## Git

- 本分支 `feature/speed-variants-v1.5.0` 基于尚未合并的 `feature/voice-swap-v1.4.0`（PR #2），后者基于 `feature/key-tempo-v1.3.0`（PR #1）。新 PR 以 PR #2 的分支为目标；合并顺序 PR #1 → `v1.3.0`，PR #2 → `v1.4.0`，本 PR → `v1.5.0`。不得强制推送或覆盖标签。
- Git 只包含维护源码、文档及脱敏验证报告；替代运行环境、测试音频与作品均在 Git 外。

# Sing Studio v1.4.0 · 2026-10-16

## 本次交付

- 用户确认需求（2026-10-16）：换声的目标音色是**原曲演唱者**，即从导入的原曲用 UVR 分离出的原唱，不另给音色片段、不用 RVC 模型、不训练。只在**生成前**设置（统一 + 逐首，每个版本分别选择；合并 v1.3.0 的 1–10 个版本后为 A–J 每版一个开关），已完成作品不提供换声再处理。换声引擎在 RTX 5070 应用电脑运行；用户在另一台联网的 i5 电脑下载安装包后拷贝到应用电脑。开发电脑不得下载或安装引擎。只对有权使用的声音换声。
- 引擎选择：Seed-VC v1 歌唱模型（`DiT_seed_v2_uvit_whisper_base_f0_44k_bigvgan_pruned_ft_ema_v2.pth`，44.1 kHz，F0 条件，零样本），代码固定在 `Plachtaa/seed-vc@51383efd921027683c89e5348211d93ff12ac2a8`（GPL-3.0，以独立程序调用）。开发前已在 GitHub 阅读该提交的 `inference.py`、`hf_utils.py`、配置与依赖，未下载或运行。
- 新模块 `dual-version/voice_swap.py`（应用 Python 中运行）：设置校验（统一 / 逐首 `voice_swap = {a, b, octave}`，任务 `voice = {target: original, octave}`）、`available()`（以 `local-test/seed-vc/install.json` 自检通过为准）、乐句切分（10 ms 能量门限，长于 30 秒在最安静处切开）、原唱参考片段（去掉停顿，取最稳定的 20 秒）、pYIN 中位音高与整八度规则（相差 ≥ 7 个半音时移整八度，限 ±12）、调用换声、按原位置放回（10 ms 淡入淡出）、按原人声响度匹配增益、与新伴奏重新混音并防削波，写 `voice-swap.json`。
- 新脚本 `dual-version/seedvc_runner.py`（在 Seed-VC 独立环境中运行）：切换到 Seed-VC 目录导入其 `inference`，模型只加载一次后逐乐句调用其 `main()`；不是 CUDA 时拒绝（测试可用 `SING_VOICE_ALLOW_CPU=1`）；用引擎自带 CAM++ 与 RMVPE 计算换声前后与原唱的音色相似度和音高误差；`--self-test` 供安装脚本检查显卡。PyTorch 2.6 起 `torch.load` 默认 `weights_only=True`，固定版本的检查点按旧方式加载（`TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1`，只针对固定的官方文件）。
- 管线（`engine.run_pipeline`）：有换声时先检查引擎（未安装直接失败，不耗 GPU）；原曲变调变速时先保存 `source-unshifted.wav`，另行分离到 `reference-stems`，否则使用（或补做）`original-stems`；生成前做参考片段。生成后 `separate-generated` → `voice_swap.convert` → 混响 → 验证。`generated.wav` 保留供对比。各版本复用分析时同时复制 `reference-stems`。结果说明附换声提示。
- 服务（`service.py`）：设置与逐首保存 `voice_swap = {versions: [10 个开关], octave}`；批次按版本字母映射为任务 `voice`；保留原唱与纯音乐忽略换声；请求换声而引擎未安装时整批拒绝（不创建任务）；`/api/state` 的 `engines.voice`；作品名附 `Original Voice`（派生的变调变速作品继承）；完成作品返回 `voice_info` 摘要。
- 界面：统一设置新增“换成原唱音色”面板（按版本数量显示 A–J 开关、全部换声 / 全部不换声、音域、未安装提示与版权提醒）；逐首“单独调整”可跟随统一或单独设置；队列确认显示换声行，引擎未安装时显示警告并禁用确认；队列步骤、队列行、作品卡片、详情、使用说明与更新记录。沿用森林绿 / 米白。
- 安装：`seedvc-requirements.txt`（torch / torchaudio 2.7.1+cu128 等固定版本）、`seedvc-download.ps1`（联网电脑：`pip wheel` 生成全部 wheel——其中 `julius`、`randomname` 只有源码包，在此构建——下载固定提交源码与 Hugging Face 模型，把符号链接转为普通文件，记录 SHA256）、`seedvc-install.ps1`（应用电脑离线：校验、用 ace-env 同一 Python 建独立 venv、离线安装、显卡自检，自检通过后最后写 `install.json`）。
- 版本源、package / lock、README、CHANGELOG 同步为 1.4.0；`deploy-release.ps1` 文件清单加入 `voice_swap.py`、`seedvc_runner.py`；`.gitignore` 允许清单加入新文件。`benchmark_adjust.py` 与新 `benchmark_voice.py` 共用验证记录：`VALIDATION-v1.4.0.json` 的 `required_benchmarks` 为 adjust 与 voice，两者都通过才 `passed`。

## 本次验证（开发电脑 Xeon + GTX 1070，无 YuE2 / Seed-VC）

- 前端生产构建与 4 项打包测试通过（`node_modules` 链接到同机 v1.3.0 克隆，锁文件除版本号外相同，未重新下载）。
- 后端：原有 8 项 HTTP / 队列、6 项控制、6 项纯音乐、8 项变调变速、4 项多版本回归通过；新增 `test_voice.py` 9 项通过（共 41 项）。换声测试使用与 Seed-VC 接口一致的替代 `inference.py`，运行真实的 `seedvc_runner.py` 子进程：模型只加载一次、每乐句一次调用及参数（F0 条件、不自动调音高、八度、步数、CFG、fp16、参考片段）、静音段保持静音、乐句位置与音高、响度匹配、混音、生成原声不变、失败信息、无人声时跳过、自检与无显卡拒绝；管线顺序（未调整用 original-stems，变调时用未调整原唱的 reference-stems）、引擎缺失时零阶段失败、A / B 复用；HTTP 设置与逐首、按版本字母映射（含 3 个版本只换 C）、旧格式设置回退为默认、命名、保留原唱 / 纯音乐忽略、未安装时整批拒绝；派生作品命名、作品信息与结果说明；验证记录需全部基准通过。
- 安装脚本：两份 PowerShell 解析无误；用假安装包在短路径做离线演练，校验、Python 识别、独立 venv、离线 pip、自检调用均按预期，自检失败时不写 `install.json`；已存在需 `-Replace`、文件损坏会被拒绝。固定的依赖版本已在 PyPI 与 PyTorch cu128 索引核对存在 cp311 Windows wheel（只查询，未下载）。
- 隔离浏览器实际操作（替代安装、暂停的队列；合并多版本后复测：3 个版本只勾 C，入队 3 个任务仅 C 带换声并命名 `Lo-fi Demo Song (Original Voice)`，逐首开关随该曲版本数 3→2 显示，旧格式设置自动回退）：未安装时面板提示且开关不可用；安装后 A 开关、音域保存与刷新保持；逐首单独设置 A + B；队列确认的换声行；入队的 A / B 任务都带 `voice`（逐首降八度），名称 `R&B Demo Song (Original Voice)` / `Jazz Demo Song (Original Voice)`；作品卡片与详情的换声信息；换声作品的 Slowed 80% 预览名与后端名称一致 `Lo-fi Demo Song (Original Voice, Slowed 80%)`；未安装时确认对话框警告并禁用确认；375 px 宽无横向滚动；无应用报错（仅重启服务期间的连接拒绝）。
- **未完成：应用电脑上的引擎安装与显卡自检、YuE2 + UVR + Seed-VC 实测、主观试听。** `VALIDATION-v1.4.0.json` 为 `passed: false`，部署脚本会拒绝安装，直到下面两个基准都通过。v1.3.0 的变调变速实测同样尚未在应用电脑完成，本次一并要求。

## 在联网的 i5 电脑上下载（约 6 GB）

1. 先在应用电脑查看 Python 版本：`local-test\ace-env\Scripts\python.exe --version`（例如 3.11.x）。i5 电脑需要安装同一小版本的 64 位 Python（python.org，含 py 启动器）。
2. 在 i5 电脑拉取本分支（或合并后的 main），运行：`powershell -ExecutionPolicy Bypass -File dual-version\seedvc-download.ps1 -Bundle D:\seedvc-bundle -PythonVersion 3.11`（版本按第 1 步）。只下载公开的代码、软件包与模型，不上传任何东西。
3. 把整个 `D:\seedvc-bundle` 拷到应用电脑（U 盘或局域网均可，安装时会核对校验值）。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 拉取分支，在 `sing-studio-batch-preview/` 运行 `npm ci`、`npm run build`、`npm run test:sites`。
2. 确认队列空闲后安装引擎：`powershell -ExecutionPolicy Bypass -File dual-version\seedvc-install.ps1 -Bundle <拷来的安装包> -Runtime <现有 local-test 目录>`。离线安装到 `<local-test>\seed-vc`，最后在显卡上自检；成功时显示显卡名称、torch 与 CUDA 版本。重装用 `-Replace`（旧目录改名保留）。
3. 回归：用 ace-env 的 Python 并设置 `SING_LOCAL_TEST` 后运行 `test_controls.py`、`test_instrumental.py`、`test_adjust.py`、`test_versions.py`、`test_voice.py`、`test_backend.py`。
4. 实测（输出目录放在 Git 外）：
   - `dual-version\benchmark_adjust.py --runtime <local-test> --output <Git 外目录> --validation dual-version\VALIDATION-v1.4.0.json`（可加 `--source <纯伴奏 WAV>`）。
   - `dual-version\benchmark_voice.py --runtime <local-test> --output <Git 外目录> --source <本机有清楚人声的歌曲> --start <演唱段落秒数> --validation dual-version\VALIDATION-v1.4.0.json`。歌词用 `--lyrics-file <该段歌词>`，或把已安装应用的 `asr-paths.json` 复制到 `dual-version\` 由 Whisper 识别。两次运行：普通换声；Key -2 时目标音色取自未调整的原唱。检查显卡运行、换声后与原唱相似度提高、音高误差中位数 ≤ 50 音分、时长与命名。
5. 两项都通过后（`passed: true`），确认队列空闲，用 `dual-version\deploy-release.ps1 -AppRoot <现有 sing-studio 目录>` 更新应用；刷新界面后“换成原唱音色”可用。
6. 试听：对比任务目录中的 `generated.wav` 与换声结果，重点听音色是否接近原唱、咬字、高音、气声与伴奏中残留的生成人声。把实测用时与听感记录到本文件。

## 已知限制

- 换声只换音色；旋律、歌词与唱法来自 YuE2 新演唱。音域相差大的旋律即使整八度移动也可能吃力。
- 新歌声按单声道换声后居中放回；新伴奏里若残留生成人声（UVR 未分干净），可能听到原声的影子。原曲有大量和声或伴唱时，参考片段的音色可能混杂。
- Seed-VC 建议 Python 3.10；本次固定依赖面向应用电脑现有 Python（预计 3.11），尚未在真实安装中验证，以安装自检为准。
- 处理时间、显存占用与听感均未在应用电脑实测。

## Git

- 本分支 `feature/voice-swap-v1.4.0` 基于尚未合并的 `feature/key-tempo-v1.3.0`（PR #1），并已合并其后加入的“每首 1–10 个版本”提交（2361540）；新 PR 以它为目标分支以便只审阅 v1.4.0 改动；先合并 PR #1，再合并本 PR，依次打 `v1.3.0`、`v1.4.0` 标签。禁止覆盖历史标签或 force push。
- Git 只包含维护源码、文档及脱敏验证报告；替代运行环境、安装包、模型、测试音频与作品均在 Git 外。

---

# Sing Studio v1.3.0 · 2026-10-16

## 本次交付 · 多版本（同一 v1.3.0）

- 用户要求“一首歌改编成不同版本，可以选择数量”。确认：每首 1–10 个生成版本，各版本不同风格；统一数量并允许逐首覆盖；放进 v1.3.0 同一个 PR，人声替换仍为之后的 v1.4.0。
- 设置新增 `version_count`（1–10，默认 2）、`styles`（10 项）、`version_instructions`（10 项）；歌曲新增 `styles`（10 项，空值跟随统一）与 `version_count`（`null` 跟随统一）。`style` / `style_b`、`instructions_a` / `instructions_b` 始终与第 1、2 项同步保存，旧设置读入时自动补齐其余版本（未使用的预设）。
- `create_batch` 接受 1–10 个 variants，字母 A–J，风格须不同（忽略大小写和首尾空格），第一个版本分析、其余复用；种子上限修正为不超过 2147483647。新增 Soul、Funk 预设。
- 界面：每首版本数量选择、按数量显示的版本风格按钮组与补充要求、重复风格提示；逐首版本数与各版本风格下拉；底部、确认对话框、作品分组（“N 个版本”“N 版总处理用时”）与说明文字不再写死 A / B。
- 验证：新增 `test_versions.py` 4 项（默认与旧设置迁移、列表与 A/B 同步、逐首覆盖、1/10 个版本展开、重复与超量拒绝、种子范围）；全部 32 项后端回归与 4 项打包测试通过。浏览器：旧设置迁移、4 个版本按钮组、重复提示与恢复、逐首 3 个版本并改 C 为 Phonk，实际入队 A/B/C 三个任务且名称带变调说明。

## 本次交付 · 变调变速

- 用户确认需求：变调与变速“两处都要”（生成前设置 + 已完成作品再处理），包含“独立调整”和“Slowed / Sped up”两种方式，并要可选混响。人声替换（voice swap）明确留到以后的单独更新，本次不做。
- 新模块 `dual-version/audio_adjust.py`：校验（半音 -12～+12 整数、速度 50～150 整数、混响 0～100 整数、`independent` / `linked`）、作品名称说明、FFmpeg 滤镜（有 Rubber Band 时用 `rubberband`，否则 `asetrate` + `aresample` + `atempo` 链），以及基于固定种子的立体声卷积混响。输出 48 kHz 双声道并精确对齐目标帧数。
- 生成前：设置 `adjust` 保存在统一设置与逐首 `track.json`（`null` 表示跟随统一）。任务配置记录 `source_duration`（原曲）与 `duration`（调整后）。`engine.run_pipeline` 截取原曲后先变调变速 `source.wav`（保持 PCM_16），之后分离、歌词、旋律和 YuE2 全部使用调整后的音频；混响在结果完成后、验证前加入。A/B 复用分析时增加比较 `adjust`。
- 已完成作品：`POST /api/jobs/<id>/adjust` 新建 `kind: adjust` 任务，来源是原作品声明的 WAV（同一路径保护）。由第二个 worker 线程处理，与 YuE2 队列互不等待；暂停设置对两者都生效；取消、重试、移除、恢复与原任务一致。新作品保留原作品的 `variant`，`group_id` 指向原作品所在组，`adjust_history` 记录逐次调整，用于名称。
- 界面：统一设置新增“变调与变速”面板；逐首“单独调整”中可选择跟随统一或单独设置；队列确认、队列行、作品卡片、详情和使用说明显示调整内容；作品卡片新增“变调 / 变速”按钮与对话框（名称与时长预览）。沿用森林绿 / 米白设计。
- 部署脚本 `deploy-release.ps1` 的文件清单已加入 `audio_adjust.py`；`.gitignore` 允许清单已加入新模块、测试、基准脚本和 v1.3.0 验证报告。版本源、package / lock、README、CHANGELOG 同步为 1.3.0。

## 本次验证（开发电脑，无 YuE2）

- 开发电脑不是应用电脑，没有安装 YuE2；使用临时替代运行环境（FFmpeg 8.1.1 含 Rubber Band、Python 3.11、占位模型文件）完成以下检查。
- 前端生产构建与 4 项打包测试通过；原有 8 项后端、6 项控制、6 项纯音乐回归通过；新增 `test_adjust.py` 8 项通过，其中用真实 FFmpeg 测量两种方法下的音高与时长、混响尾音，并验证管线顺序、A/B 共用、复用保护、超长拒绝、派生作品命名与下载、原作品不变、错误请求无副作用。
- 隔离浏览器实际操作：统一面板、Slowed 锁定变调、混响开关、刷新持久化；逐首覆盖；队列确认；派生作品对话框与完成后的作品卡片、WAV/MP3 下载名；无 console error。实际管线中原曲 30 秒经 Rubber Band 变为 33.333 秒、-2 半音；派生 Slowed 80% + Reverb 40 作品 4 秒完成，37.5 秒。生成阶段因开发电脑没有 YuE2 而失败，属预期。
- **未完成：应用电脑上的 YuE2 实测与主观试听。** `VALIDATION-v1.3.0.json` 因此为 `passed: false`，部署脚本会拒绝安装，直到在应用电脑运行下面的基准。

## 在应用电脑（i7-14700F + RTX 5070）上完成

1. 拉取分支或合并后的 main，在 `sing-studio-batch-preview/` 运行 `npm ci`、`npm run build`、`npm run test:sites`。
2. 用现有音乐环境的 Python 运行 `test_controls.py`、`test_instrumental.py`、`test_adjust.py`、`test_versions.py`，以及设置 `SING_LOCAL_TEST` 后的 `test_backend.py`。
3. 运行实测并写入验证报告（输出目录放在 Git 外）：`dual-version/benchmark_adjust.py --runtime <本机 local-test> --output <Git 外目录> --validation dual-version/VALIDATION-v1.3.0.json`，可加 `--source <本机纯伴奏 WAV>` 改用参考旋律模式。全部通过后 `passed` 变为 true，并记录本机 FFmpeg 是否含 Rubber Band。
4. 确认队列空闲后使用 `dual-version/deploy-release.ps1 -AppRoot <现有 sing-studio 目录>` 更新；再试听变调、Slowed 与混响结果。
5. 若本机 FFmpeg 不含 Rubber Band，功能仍可用（atempo 方式），较大的变调变速音质会差一些；可考虑换用含 librubberband 的 FFmpeg 构建，需用户批准后再安装。

## Git

- 目标仓库 `https://github.com/sing929/singmusic`。本次在分支 `feature/key-tempo-v1.3.0` 提交并开 PR，由用户审阅后合并；合并后再打 `v1.3.0` 标签。禁止覆盖历史标签或 force push。
- Git 只包含维护源码、文档及脱敏验证报告；替代运行环境、测试音频与作品均在 Git 外。

---

# Sing Studio v1.2.0 · 2026-09-29

## 本次交付

- 用户明确确认逐首“有演唱 / 纯音乐”选择。纯音乐 A/B 跳过歌词识别及用于识别的人声提取，实际向本机 YuE2 发送 `[Instrumental]` 与无演唱要求；生成时不读取旧歌词缓存。
- 纯音乐禁用保留原唱、性别和音色，仍支持风格、力度、参考旋律与自由重创。已有歌词、演唱偏好保留，切回有演唱恢复。歌曲类型不会重写已排队任务或历史作品。
- 用户要求按“风格 + 原曲名”命名，例如 `Lo-fi Justin Bieber - Baby`。作品、队列和 WAV/MP3 下载已采用该格式；新生成的本机成品文件同样命名。历史文件与配置不重命名或改写。
- 文件名支持中文，替换系统禁用字符，过长本机文件名按 Windows 路径长度截短。不同任务保存在不同目录，A/B 按各自风格命名。歌词待自动识别筛选排除纯音乐，新增纯音乐筛选。
- 导入阶段仍可保存内嵌歌词，之后选为纯音乐时不使用；参考模式仍须识别旋律，这是乐谱分析而非歌词识别。
- 维护源码仍为 `dual-version/` 和 `sing-studio-batch-preview/src/`，版本源、package/lock、README、CHANGELOG 同步为 1.2.0；沿用森林绿 / 米白设计。
- 用户已授权更新原本机应用并提交、推送 GitHub。原本机应用已安装 v1.2.0，仍使用原 EXE / http://127.0.0.1:18765/；界面版本和逐首歌曲类型控件已核验，浏览器无 console error。

## 本次验证

- 前端生产构建与 4 项打包测试通过；8 项后端回归、6 项控制回归、6 项新增纯音乐/命名回归通过。新增测试包括识别与人声提取跳过、歌词保留、混合批次、缓存隔离、实际 WAV/MP3 导出、历史下载、范围请求和文件路径保护。
- 隔离浏览器实际操作通过：逐首切换、刷新保持、恢复原歌词、禁用演唱控件、纯音乐仍可自由重创、纯音乐/待识别筛选。UI 混合批次为 2 首 / 4 个任务：纯音乐 A/B 均为自由重创且歌词为空、auto_lyrics=false；演唱 A/B 保留原唱并保留歌词。无真实队列 worker。
- 本机 YuE2 三段 30 秒实测：Lo-fi 参考旋律 44.61 秒、Jazz 参考旋律 33.35 秒（复用安全分析）、Phonk 自由重创 31.74 秒。三组均约 29.999 秒、48 kHz 双声道、WAV/MP3 完整非静音，命名正确；请求与引擎回放确认纯音乐条件，未进行歌词识别或人声提取。
- 最初合成测试旋律触发当前 SheetSage 乐谱解码的 subbeat grid 错误；保留失败日志并改用已有本机纯伴奏样本完成参考模式验证。本次没有修改该转写器；参考模式仍可能受输入影响。
- **尚未完成用户主观试听验收，技术检查不代表无残留类人声或风格听感通过。** 本次未重跑整首原唱保留推理；其回归通过。
- 脱敏报告 `dual-version/VALIDATION-v1.2.0.json`；音频、请求、日志在 Git 忽略的 `.validation/instrumental-v1.2.0-local/`，初次合成样本失败记录在 `.validation/instrumental-v1.2.0/`；隔离 UI 在 `.validation/ui-v1.2.0/`。
- 可复现脚本 `dual-version/benchmark_instrumental.py --runtime <本机 runtime> --source <本机纯伴奏 WAV> --output <Git 外目录>`。未传 source 时使用合成旋律，但该旋律可能不被当前乐谱转写器接受。

## 安装与 Git

- 安装前再次确认原应用没有运行或等待任务，使用维护中的 `dual-version/deploy-release.ps1` 完成备份和更新；没有运行旧一次性脚本。备份为原应用 `backups/before-v1.2.0-20260929-205406`。
- 安装脚本检查 116 个原有歌曲/任务/设置元文件未变；另行核对 288 个元文件（含任务 config 和作品 result）全部哈希未变。原有成品 HEAD 下载返回 200 与新命名响应头。安装源文件与维护源码哈希一致。安装报告 `.validation/deployment-v1.2.0.json` 留在 Git 外。
- 目标仓库仍为 `https://github.com/sing929/singmusic`。本次分支 `codex/instrumental-v1.2.0`，提交基于远端 main 的 b41525f；目标为推送 main 并新增 v1.2.0 标签，提交与推送状态以最终回复为准。禁止覆盖历史标签或 force push。
- Git 只包含维护源码、文档及脱敏验证报告；禁止歌曲、歌词、模型、状态快照、设置、缓存与凭证。

---

# Sing Studio v1.1.1 · 2026-09-29

## 本次交付

- 用户批准新增 Phonk / Hardstyle / Hardtekk，A/B 统一与逐首设置均可选择，并使用各自独立风格描述请求本机 YuE2。
- 统一 A/B 均使用风格按钮；逐首 A/B 使用下拉菜单，提供“跟随统一”和自定义。自定义对话框确认保存后才生效，保留历史自定义值和逐首偏好。
- 明确要求仍替代预设乐器描述；输入小写同名风格也会匹配预设。未改变力度映射、旋律模式或原唱逻辑。
- 当前维护源码仍为 `dual-version/` 与 `sing-studio-batch-preview/src/`。版本源、package/lock、README 和 CHANGELOG 已同步为 1.1.1，沿用森林绿 / 米白设计。
- 用户授权更新原应用、提交并推送 GitHub；另行明确授权暂停等待任务，当前任务结束后验证和更新，再按原设置恢复队列。已等待当前任务结束，保留 9 项等待任务。
- 原本机应用已安装 v1.1.1，入口仍为原 EXE / http://127.0.0.1:18765/。备份位于原应用 backups/before-v1.1.1-20260929-175224；113 个既有元文件哈希未变，9 项等待任务的 config/job 哈希逐一未变。已恢复原先未暂停状态，并确认原等待任务继续生成；历史任务的配置版本不重写。安装详情在 Git 外 .validation/deployment-v1.1.1.json。

## 本次验证

- 前端生产构建与 4 项打包测试通过；8 项后端回归、6 项控制回归、12 种安装队列保护情况通过。
- 隔离浏览器实际操作通过：新预设按钮、逐首 B 下拉、自定义保存和刷新、历史 A/B 自定义保留、空名称禁存、取消不改值、恢复跟随统一。UI 入队结果为 A Phonk / B Hardtekk，逐首 B 覆盖统一 Hardstyle，实际 caption 含专属描述。
- 实际本机 YuE2：三种风格采用同源、同种子、同参考谱、75 力度（CFG 1.6）、fast 6 步。Phonk 43.69 秒、Hardstyle 32.28 秒、Hardtekk 32.83 秒；每个结果约 29.999 秒、48 kHz 双声道，WAV/MP3 完整，数据有限且非静音。请求与引擎回放均确认专属风格描述。
- 本次是三种风格的 30 秒技术验证，未重新验证整首自由重创或原唱保留。**尚未完成用户主观试听验收，不能把参数生效或音频完整当成风格听感通过。**
- 脱敏报告 `dual-version/VALIDATION-v1.1.1.json`。音频、请求及日志在 Git 忽略的 `.validation/styles-v1.1.1/`；隔离 UI 在 `.validation/ui-v1.1.1/`，无真实队列 worker。
- 更新使用维护中的 `dual-version/deploy-release.ps1`，新增显式 `-AllowPausedQueue` 仅允许“用户已授权、队列暂停、无运行任务”的更新；不改等待任务内容，安装后保持暂停供核验，再由本次操作恢复原设置。不要使用旧一次性升级脚本。

## Git

- 目标仓库仍为 `https://github.com/sing929/singmusic`；v1.1.0 已在远端，禁止覆盖或 force push。本次使用 codex/style-presets-v1.1.1 分支提交，推送远端 main 并新建 v1.1.1 标签；提交与推送状态以最终回复为准。
- Git 允许清单只加入维护源码、文档及脱敏验证报告；禁止歌曲、歌词、模型、状态快照、设置、缓存与凭证。

## v1.1.0 历史交接记录

用户要求：不同风格和音色变化要更明显、可以调大、按具体要求改编；引入清楚的版本管理；上传到 https://github.com/sing929/singmusic。

## 当前交付

- 已更新原本机 Sing Studio 应用，入口仍为原 EXE / `http://127.0.0.1:18765/`。不需要启动新的独立应用。
- 当前源代码是本仓库 `dual-version/` 后端与 `sing-studio-batch-preview/src/` 前端；不要使用早期 batch-integration 或一次性升级脚本覆盖。
- 版本源为 `dual-version/release.json`，当前 1.1.0。顶部可打开更新记录，每个新任务记录 app_version、controls_version、change_strength、melody_mode 和有效 CFG。旧作品显示“历史版本 · 未记录”。
- 修复旧强度固定 .65 且 YuE2 忽略它的问题。0–100 力度实际映射 CFG 1.0–1.8，默认 75。声音和风格共享模型的文本引导，不是独立声线转换器。
- 参考模式使用原 melody.abc；自由重创使用 cot=off / 空 ABC，忽略复用的参考谱但保留歌词、原时长。原唱保留强制参考模式，禁止改录音声音。
- 不再把旧默认“温暖电钢琴”附加给所有风格；仅迁移精确匹配的旧内置描述。明确要求覆盖预设乐器描述，支持统一、A/B 补充及逐首设置。用户自行保存的相同文字有 controls_version 标记后不会再次迁移。
- 不同版本仍独立生成语义 token 和音频；只复用安全的歌词、原始分析。新旧任务的配置互不重写。
- 界面和服务版本不一致时禁止开始批量任务，提示刷新 / 更新服务。
- 现有 4 首可见歌曲都带逐首独立设置，统一选择会被覆盖。新增醒目提示和“全部歌曲跟随统一”按钮，由用户决定清除这些覆盖项；不自动改变其逐首偏好，歌词保留。

## 验证与边界

- 原有 8 项后端 HTTP / 队列回归、新增 5 项控制回归、4 项前端打包测试通过。
- 浏览器实际操作：力度调至 100、刷新持久化、逐首 0 覆盖统一 100、逐首参考覆盖统一自由、A/B 独立要求入队、原唱禁用人声及旋律自由、版本记录。测试队列隔离且暂停，不会作为真实成品。
- 实际本机推理：同源、同种子、同参考谱的 30 秒强度 0 / 100 两组成功，回放参数分别确认 CFG 1.0 / 1.8，输出不同。
- 166.53 秒整首自由重创、力度 100、fast 6 步实测 206.41 秒；输出 166.52 秒双声道 48kHz WAV 和 MP3，未用循环或静音补长。
- 机器验证只说明参数生效、生成完成、音频完整有限；尚未通过用户主观听感验收。风格、性别、音色、歌词和旋律遵从不能承诺。高力度可更慢且可能失真；本次未重新测原唱保留整首。
- 脱敏报告：`dual-version/VALIDATION-v1.1.0.json`。本机原始结果、请求及歌词位于 `.validation/controls/`，已被 Git 忽略。
- 安装前备份在原应用 `backups/before-v1.1.0-20260929-120153`；更新后核验 70 个既有歌曲、任务、设置元文件哈希未变。本机安装报告 `.validation/deployment.json`。打开界面后设置可能按正常自动保存发生变化，不应把它误报为更新破坏。

## Git 与后续维护

- 用户明确授权上传维护源码到 sing929/singmusic。版本标签 `v1.1.0`；禁止 force push 和覆盖标签。
- 根 `.gitignore` 使用允许清单，仅源码、文档、脱敏验证报告进入 Git；不提交歌曲、歌词、模型、环境、数据快照或密钥。
- 每次更新同步 release.json、package/lock、CHANGELOG.md 和 handoff，验证后提交并创建新标签。
- 本仓库不包含已安装运行环境或模型。使用 README 的本机环境与更新说明；原 sources/ 仍只读。
