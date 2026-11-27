"""Quality re-render: a finished YuE2 work rendered again from its own semantic stream, over HTTP and in the engine."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import engine
import service
import server
import yue2_engine

TOKENS = ','.join(str(n % 1000) for n in range(750))
REPLAY = {'style': 'phonk, male vocals', 'abc': 'X:1\nM:2/4\nL:1/16\nK:Bb\nB2c2|', 'cot': 'melody', 'duration': 30,
    'lm_seed': 11, 'seed': 22, 'steps': 6, 'semantic_tokens': TOKENS, 'cfg_scale': 1.6, 'output_format': 'wav16',
    'peak_clip': 0, 'truncated': True}


class RerenderTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sing-rerender-')
        self.root = Path(self.temp.name)
        self.paths = patch.multiple(service, ROOT=self.root, DATA=self.root / 'data',
            JOBS=self.root / 'data/jobs', TRACKS=self.root / 'data/tracks')
        self.paths.start()
        service.JOBS.mkdir(parents=True)
        service.TRACKS.mkdir()
        self.source = self.root / 'source.wav'
        self.source.write_bytes(b'RIFF')

    def tearDown(self):
        self.paths.stop()
        self.temp.cleanup()

    def http(self):
        http = service.ThreadingHTTPServer(('127.0.0.1', 0), service.Handler)
        previous = server.PORT
        server.PORT = http.server_port
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def api(route, payload=None):
            request = urllib.request.Request(f'http://127.0.0.1:{server.PORT}' + route,
                data=json.dumps(payload).encode() if payload is not None else None,
                headers={'X-Sing-Token': service.TOKEN, 'Content-Type': 'application/json'})
            with client.open(request, timeout=10) as response:
                return response.status, json.load(response)

        def stop():
            http.shutdown()
            http.server_close()
            thread.join()
            server.PORT = previous
        return api, stop

    def work(self, identifier='a' * 32, profile='fast', replay=REPLAY, **meta):
        directory = service.JOBS / identifier
        directory.mkdir()
        (directory / 'Phonk Song.wav').write_bytes(b'RIFF')
        service.save(directory / 'result.json', {'files': {'result': 'Phonk Song.wav'}, 'checks': {'result': {'seconds': 30.}}})
        config = {'engine': 'yue2', 'source': str(self.source), 'start': 0, 'duration': 30, 'lyrics': '', 'mode': 'remix',
            'pair_id': 'p' * 32, 'adjust': None, 'profile': profile, 'format': 'both', 'style': 'Phonk', 'speed_variants': True,
            'reuse_from': 'b' * 32}
        service.save(directory / 'config.json', config)
        service.save(directory / 'preprocessing.json', {'completed_at': 1})
        (directory / 'melody.abc').write_text(REPLAY['abc'], encoding='utf-8')
        service.save(directory / 'lyrics.json', {'text': 'la la', 'source': 'provided'})
        if replay is not None:
            service.save(directory / 'yue2-replay.json', replay)
        service.save(directory / 'job.json', {'id': identifier, 'engine': 'yue2', 'title': 'Song', 'style': 'Phonk',
            'state': 'completed', 'mode': 'remix', 'variant': 'C', 'pair_id': 'p' * 32, 'duration': 30, 'start': 0,
            'created_at': 1, 'favorite': True, 'speed_variants': True, 'speed_variant_ids': ['x'],
            'config': {k: v for k, v in config.items() if k != 'source'}, **meta})
        return directory

    def test_request_keeps_the_stream_and_changes_only_steps_and_seed(self):
        request = yue2_engine.rerender_request(REPLAY, {'steps': 32, 'seed': 7})
        self.assertEqual((request['steps'], request['seed'], request['lm_seed']), (32, 7, 11))
        for key in ('semantic_tokens', 'abc', 'style', 'cfg_scale', 'cot', 'duration', 'output_format'):
            self.assertEqual(request[key], REPLAY[key])
        self.assertNotIn('truncated', request)
        with self.assertRaises(RuntimeError):
            yue2_engine.rerender_request({**REPLAY, 'semantic_tokens': ' '}, {'steps': 32, 'seed': 1})

    def test_queue_a_rerender_over_http(self):
        parent = self.work()
        api, stop = self.http()
        try:
            state = api('/api/state')[1]
            listed = next(j for j in state['jobs'] if j['id'] == parent.name)
            self.assertEqual(listed['render'], {'steps': 6, 'can_rerender': True})
            status, job = api(f'/api/jobs/{parent.name}/rerender', {'profile': 'quality', 'seed': 'same'})
        finally:
            stop()
        self.assertEqual(status, 201)
        self.assertEqual(job['state'], 'queued')
        self.assertEqual(job['rerender'], {'from': parent.name, 'profile': 'quality', 'steps': 32, 'seed': 22, 'seed_mode': 'same'})
        self.assertTrue(job['output_name'].endswith('(HQ)'), job['output_name'])
        self.assertEqual((job['variant'], job['pair_id'], job['speed_variants']), ('C', 'p' * 32, False))
        self.assertNotIn('favorite', job)
        self.assertNotIn('speed_variant_ids', job)
        target = service.JOBS / job['id']
        config = service.read(target / 'config.json')
        self.assertEqual((config['profile'], config['reuse_from'], config['speed_variants']), ('quality', parent.name, False))
        self.assertEqual(service.read(target / 'rerender-replay.json'), REPLAY)
        # A GPU job, so the YuE2 worker picks it up, not the effects worker.
        self.assertIn(job['id'], [j['id'] for j in service.pending_jobs('generate')])
        self.assertNotIn(job['id'], [j['id'] for j in service.pending_jobs('adjust')])
        # The parent's analysis is reused instead of separating and recognizing again.
        self.assertTrue(engine.reuse_analysis(target, config))
        self.assertEqual((target / 'melody.abc').read_text(encoding='utf-8'), REPLAY['abc'])
        # The original stays as it was.
        self.assertEqual(service.read(parent / 'job.json')['state'], 'completed')
        self.assertEqual(service.read(parent / 'config.json')['profile'], 'fast')

    def test_names_keep_their_labels(self):
        meta = {'title': 'Song', 'style': 'Phonk', 'voice': True, 'adjust_history': [{**service.audio_adjust.DEFAULT, 'semitones': 1}]}
        name = service.job_output_name({**meta, 'rerender': {'steps': 32}})
        self.assertTrue(name.endswith(', HQ)'), name)
        self.assertEqual(name.replace(', HQ)', ')'), service.job_output_name(meta))

    def test_rerender_of_a_rerender_is_named_once(self):
        first = service.create_rerender(self.work().name, {'profile': 'quality'})
        target = service.JOBS / first['id']
        service.save(target / 'yue2-replay.json', {**REPLAY, 'steps': 32})
        (target / 'Phonk Song (HQ).wav').write_bytes(b'RIFF')
        service.save(target / 'result.json', {'files': {'result': 'Phonk Song (HQ).wav'}, 'checks': {'result': {'seconds': 30.}}})
        service.save(target / 'job.json', {**service.read(target / 'job.json'), 'state': 'completed'})
        self.assertEqual(service.public_job(target)['render']['steps'], 32)
        with self.assertRaises(ValueError):
            service.create_rerender(first['id'], {'profile': 'quality', 'seed': 'same'})
        second = service.create_rerender(first['id'], {'profile': 'quality', 'seed': 'new'})
        self.assertEqual(second['output_name'], first['output_name'])
        self.assertEqual(second['output_name'].count('HQ'), 1)

    def test_refusals(self):
        quality = self.work('c' * 32, profile='quality')
        with self.assertRaises(ValueError):
            service.create_rerender(quality.name, {'profile': 'quality', 'seed': 'same'})
        fresh = service.create_rerender(quality.name, {'profile': 'quality', 'seed': 'new'})
        self.assertEqual(fresh['rerender']['steps'], 32)
        self.assertNotEqual(fresh['rerender']['seed'], None)
        self.work('d' * 32, replay=None)
        self.work('e' * 32, replay={**REPLAY, 'semantic_tokens': ''})
        self.work('f' * 32, kind='adjust')
        for identifier, payload in (('d' * 32, {}), ('e' * 32, {}), ('f' * 32, {}), ('a' * 32, {'profile': 'fast'}),
                                    ('a' * 32, {'seed': 'other'}), ('0' * 32, {})):
            if identifier == 'a' * 32 and not (service.JOBS / identifier).exists():
                self.work()
            with self.subTest(identifier=identifier, payload=payload), self.assertRaises(ValueError):
                service.create_rerender(identifier, payload)
        api, stop = self.http()
        try:
            with self.assertRaises(urllib.error.HTTPError) as error:
                api(f'/api/jobs/{"d" * 32}/rerender', {})
        finally:
            stop()
        self.assertEqual(error.exception.code, 400)

    def test_engine_renders_from_the_saved_stream(self):
        directory = self.root / 'job'
        directory.mkdir()
        (directory / 'rerender-replay.json').write_text(json.dumps(REPLAY), encoding='utf-8')
        config = {'engine': 'yue2', 'duration': 30, 'rerender': {'steps': 32, 'seed': 22, 'seed_mode': 'same'},
            'mode': 'remix', 'style': 'Phonk', 'caption': 'phonk', 'app_version': 'test'}
        captured = []

        class Backend:
            engine = {'commit': '892b9b0', 'transcriber': 'SheetSage2-Q8_0.gguf'}
            def __init__(self, *args): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def transcribe(self, *args): raise AssertionError('A re-render must not transcribe again')
            def synthesize(self, request): captured.append(request); return {**request, 'semantic_tokens': TOKENS}, b'audio'

        with patch.object(yue2_engine, 'Backend', Backend), patch('soundfile.info') as info:
            info.return_value.duration = 30
            yue2_engine.generate(directory, config)
        self.assertEqual(captured[0]['semantic_tokens'], TOKENS)
        self.assertEqual(captured[0]['steps'], 32)
        generation = json.loads((directory / 'generation.json').read_text(encoding='utf-8'))
        self.assertEqual((generation['rerender']['steps'], generation['engine_commit']), (32, '892b9b0'))
        self.assertNotIn('semantic_tokens', generation['settings'])
        self.assertFalse((directory / 'melody.abc').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
