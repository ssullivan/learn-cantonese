"""Run with python3 tools/worksheets/test_edition.py."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import edition as e


class Publication(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.object(e, 'PDF', self.root))
        self.enterContext(patch.object(e, 'MANIFEST', self.root / 'edition.json'))
        self.record = dict(tag='worksheets-test', inputs='abc', units={'unit-01-test.pdf':'hash'},
                           assets={name:e.digest(name.encode()) for name in e.ASSETS})
        for name in e.ASSETS:
            (self.root / name).write_text(name)

    def test_failed_upload_stays_draft(self):
        with patch.object(e, 'run', side_effect=[json.dumps({'isDraft':True}),
                                                subprocess.CalledProcessError(1, 'upload')]) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                e.publish_release(self.record, 'abc')
            self.assertEqual(run.call_args.args[2], 'upload')
            self.assertEqual(run.call_count, 2)

    def test_rerun_checks_public_assets_without_replacing(self):
        published = {'isDraft':False, 'assets':[{'name':f} for f in e.ASSETS]}
        with patch.object(e, 'run', return_value=json.dumps(published)) as run, \
             patch.object(e, 'fetch', side_effect=lambda url: Path(url).name.encode()) as fetch:
            e.publish_release(self.record, 'abc')
            self.assertEqual(run.call_count, 1)
            self.assertEqual(fetch.call_count, 2)

    def test_new_push_during_upload_skips_commit_and_deploy(self):
        with patch.dict(os.environ, GITHUB_SHA='abc', GITHUB_REF='refs/heads/main'), \
             patch.object(e, 'run', side_effect=['abc','abc refs/heads/main','def refs/heads/main']), \
             patch.object(e, 'publish_release') as publish:
            e.publish(self.record)
            publish.assert_called_once()

    def test_unrelated_edit_reuses_edition(self):
        (self.root / 'unit-01-test.pdf').write_bytes(b'practice')
        self.record['units']['unit-01-test.pdf'] = e.digest(b'practice')
        e.MANIFEST.write_text(json.dumps(self.record))
        with patch.object(e, 'inputs', return_value='abc'), patch.object(e, 'update_links') as links:
            e.prepare(False)
            links.assert_called_once_with(self.record)

    def test_retries_stale_download(self):
        with patch.object(e, 'fetch', side_effect=[b'old', b'new']), patch.object(e.time, 'sleep'):
            e.retry(lambda: e.check_url('test.pdf', e.digest(b'new')))


if __name__ == '__main__':
    unittest.main()
