"""Send to Ditto from the app: ticked works go as exactly those tracks; an album goes as its built pack.
The launcher is replaced, so nothing opens and nothing is uploaded."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import service
import server


class DittoSendTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='sing-ditto-')
        self.root = Path(self.temp.name)
        self.bat = self.root / 'Send to Ditto.bat'
        self.bat.write_text('@echo off\n', encoding='utf-8')
        self.opened = []
        self.patches = [patch.multiple(service, ROOT=self.root, DATA=self.root / 'data', JOBS=self.root / 'data/jobs',
            TRACKS=self.root / 'data/tracks', DITTO_BAT=self.bat), patch.object(service.subprocess, 'Popen', self.popen)]
        for p in self.patches:
            p.start()
        service.JOBS.mkdir(parents=True)
        service.TRACKS.mkdir()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.temp.cleanup()

    def popen(self, args, **kwargs):
        self.opened.append(args)

    def work(self, identifier, state='completed', wav=True, **meta):
        folder = service.JOBS / identifier
        folder.mkdir()
        service.save(folder / 'job.json', {'id': identifier, 'state': state, 'title': 'Song', 'output_name': 'Song A', **meta})
        if wav:
            (folder / 'result.wav').write_bytes(b'RIFF')
        service.save(folder / 'result.json', {'files': {'result': 'result.wav' if wav else 'result.mp3'}})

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
            try:
                with client.open(request, timeout=10) as response:
                    return response.status, json.load(response)
            except urllib.error.HTTPError as error:
                return error.code, json.load(error)

        def stop():
            http.shutdown()
            http.server_close()
            thread.join()
            server.PORT = previous
        return api, stop

    def test_ticked_works_open_send_to_ditto_with_only_those_ids(self):
        a, b = 'a' * 32, 'b' * 32
        self.work(a)
        self.work(b)
        api, stop = self.http()
        try:
            status, body = api('/api/ditto/send', {'job_ids': [b, a]})
            self.assertEqual((status, body['job_ids']), (200, [b, a]))
            self.assertEqual(self.opened, [['cmd.exe', '/c', str(self.bat), '--jobs', f'{b},{a}']])
        finally:
            stop()

    def test_refuses_unfinished_hidden_mp3_only_duplicates_and_too_many(self):
        self.work('c' * 32, state='running')
        self.work('d' * 32, hidden=True)
        self.work('e' * 32, wav=False)
        self.work('f' * 32)
        for ids in (['c' * 32], ['d' * 32], ['e' * 32], ['f' * 32, 'f' * 32], [], ['f' * 32] * 21, ['../x'], 'f' * 32):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                service.send_to_ditto({'job_ids': ids})
        self.assertEqual(self.opened, [])

    def test_missing_launcher_is_reported(self):
        self.work('a' * 32)
        self.bat.unlink()
        with self.assertRaisesRegex(ValueError, 'Send to Ditto'):
            service.send_to_ditto({'job_ids': ['a' * 32]})

    def test_album_sends_its_built_ditto_pack(self):
        identifier = '1' * 32
        folder = service.release_path(identifier)
        (folder / 'pack').mkdir(parents=True)
        base = {'id': identifier, 'created_at': 1, 'distributor': 'ditto', 'status': 'draft', 'tracks': [], 'build': {}}
        service.save(folder / 'release.json', base)
        with self.assertRaisesRegex(ValueError, '发行包'):
            service.release_action(identifier, 'ditto', {})
        (folder / 'pack/metadata.json').write_text('{}', encoding='utf-8')
        service.save(folder / 'release.json', {**base, 'distributor': 'offstep', 'status': 'ready'})
        with self.assertRaisesRegex(ValueError, 'Ditto'):
            service.release_action(identifier, 'ditto', {})
        service.save(folder / 'release.json', {**base, 'status': 'submitted'})
        with self.assertRaisesRegex(ValueError, '已提交'):
            service.release_action(identifier, 'ditto', {})
        self.assertEqual(self.opened, [])
        service.save(folder / 'release.json', {**base, 'status': 'ready'})
        service.release_action(identifier, 'ditto', {})
        self.assertEqual(self.opened, [['cmd.exe', '/c', str(self.bat), '--pack', str(folder / 'pack')]])


if __name__ == '__main__':
    unittest.main()
