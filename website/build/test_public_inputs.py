"""Check that public-copy inputs require the recorded original and copy hashes."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import project_data


def digest(body):
    return hashlib.sha256(body).hexdigest()


class PublicInputs(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.original_root = project_data.PKG
        project_data.PKG = str(self.root)
        self.original = b'original input'
        self.public = b'path-free input'
        (self.root / 'PROTOCOL.md').write_bytes(self.public)
        (self.root / 'public').mkdir()
        (self.root / 'public/receipt.json').write_bytes(b'public receipt')
        self.manifest = {
            'path_replaced_in_public_release': [
                {'file': 'PROTOCOL.md', 'sha256': digest(self.original), 'public_copy_sha256': digest(self.public)}
            ],
            'copies': [
                {'source': 'private-receipt.json', 'source_sha256': digest(b'private receipt'),
                 'copy': 'public/receipt.json', 'copy_sha256': digest(b'public receipt')}
            ],
        }

    def tearDown(self):
        project_data.PKG = self.original_root
        self.directory.cleanup()

    def test_private_mode_stays_strict(self):
        self.assertFalse(project_data.input_matches('PROTOCOL.md', digest(self.original)))
        self.assertTrue(project_data.input_matches('PROTOCOL.md', digest(self.public)))

    def test_documented_path_replacement(self):
        self.assertTrue(project_data.input_matches('PROTOCOL.md', digest(self.original), self.manifest))
        (self.root / 'PROTOCOL.md').write_bytes(b'unrecorded edit')
        self.assertFalse(project_data.input_matches('PROTOCOL.md', digest(self.original), self.manifest))

    def test_withheld_original_requires_both_hashes(self):
        self.assertTrue(project_data.input_matches('private-receipt.json', digest(b'private receipt'), self.manifest))
        self.assertFalse(project_data.input_matches('private-receipt.json', digest(b'other receipt'), self.manifest))
        (self.root / 'public/receipt.json').write_bytes(b'edited copy')
        self.assertFalse(project_data.input_matches('private-receipt.json', digest(b'private receipt'), self.manifest))

    def test_changed_present_original_cannot_fall_back_to_copy(self):
        (self.root / 'private-receipt.json').write_bytes(b'changed original')
        self.assertFalse(project_data.input_matches('private-receipt.json', digest(b'private receipt'), self.manifest))

    def test_missing_copy_is_rejected(self):
        (self.root / 'public/receipt.json').unlink()
        self.assertFalse(project_data.input_matches('private-receipt.json', digest(b'private receipt'), self.manifest))

    def test_unknown_input_has_no_fallback(self):
        self.assertFalse(project_data.input_matches('unknown.json', digest(b'unknown'), self.manifest))


if __name__ == '__main__':
    unittest.main()
