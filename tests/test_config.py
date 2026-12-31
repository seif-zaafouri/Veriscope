import os
from unittest import TestCase
from unittest.mock import patch

from veriscope.config import required, setting


class SettingsTests(TestCase):
    @patch.dict(os.environ, {"PAPERTRACE_MODEL": "legacy"}, clear=True)
    def test_explicit_setting_overrides_legacy_name(self):
        self.assertEqual(required("MODEL"), "legacy")
        os.environ["VERISCOPE_MODEL"] = ""
        self.assertEqual(setting("MODEL", "default"), "")
        self.assertEqual(setting("MISSING", "default"), "default")
        with self.assertRaisesRegex(KeyError, "VERISCOPE_MISSING"):
            required("MISSING")
