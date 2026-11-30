import importlib.util
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

# The production host is Linux; archive validation can also run on Windows.
if sys.platform == 'win32':
    sys.modules.setdefault('fcntl', type('FcntlStub', (), {}))
spec = importlib.util.spec_from_file_location('poll_release', Path(__file__).parents[1] / 'poll-release.py')
poll = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poll)


class PackageSafetyTest(unittest.TestCase):
    def package(self, directory, malicious=None):
        package = Path(directory) / 'test.tar.gz'
        with tarfile.open(package, 'w:gz') as archive:
            for name in poll.FILES:
                entry = tarfile.TarInfo(name)
                entry.size = 2
                archive.addfile(entry, io.BytesIO(b'ok'))
            if malicious:
                archive.addfile(malicious)
        return package

    def test_complete_runtime_is_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'out'
            poll.extract_package(self.package(directory), output)
            self.assertTrue((output / 'deploy/nginx.conf').is_file())

    def test_traversal_and_secret_file_are_rejected_before_extraction(self):
        for path in ('../../outside', '/etc/cron.d/evil', 'secrets/backend.env'):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'out'
                with self.assertRaises(ValueError):
                    poll.extract_package(self.package(directory, tarfile.TarInfo(path)), output)
                self.assertFalse(output.exists())

    def test_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            link = tarfile.TarInfo('frontend/out/escape')
            link.type = tarfile.SYMTYPE
            link.linkname = '/etc'
            with self.assertRaises(ValueError):
                poll.extract_package(self.package(directory, link), Path(directory) / 'out')

    def test_failed_smoke_restores_previous_image_ids_and_checks_rollback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(poll, 'ROOT', root), \
                 patch.object(poll.subprocess, 'check_output', return_value='sha256:old\n'), \
                 patch.object(poll, 'run') as run, \
                 patch.object(poll, 'compose') as compose, \
                 patch.object(poll, 'smoke', side_effect=[RuntimeError('unhealthy'), None]) as smoke:
                with self.assertRaises(RuntimeError):
                    poll.deploy('a' * 40, root / 'package', root)
                for service in ('backend', 'frontend'):
                    run.assert_any_call('docker', 'tag', 'sha256:old', f'greentab-{service}:production')
                self.assertEqual(2, compose.call_count)
                self.assertEqual(2, smoke.call_count)


if __name__ == '__main__':
    unittest.main()
