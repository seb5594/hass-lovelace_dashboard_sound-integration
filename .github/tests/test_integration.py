"""Static checks that need no Home Assistant installation."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = next((ROOT / "custom_components").iterdir())


class IntegrationLayout(unittest.TestCase):
    def test_manifest_domain_matches_folder_and_constants(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertIn(f'DOMAIN = "{COMPONENT.name}"', (COMPONENT / "const.py").read_text())

    def test_translations_mirror_strings(self):
        strings = json.loads((COMPONENT / "strings.json").read_text())
        english = json.loads((COMPONENT / "translations/en.json").read_text())
        self.assertEqual(strings, english)

    def test_manifest_has_required_keys(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        for key in ("domain", "name", "version", "codeowners", "config_flow"):
            self.assertIn(key, manifest, f"manifest.json missing key: {key}")

    def test_frontend_script_exists(self):
        js_path = COMPONENT / "frontend" / "dashboard-sound.js"
        self.assertTrue(js_path.exists(), "Frontend script dashboard-sound.js is missing")

    def test_german_translation_exists(self):
        de_path = COMPONENT / "translations" / "de.json"
        self.assertTrue(de_path.exists(), "German translation is missing")
        de = json.loads(de_path.read_text())
        self.assertIn("config", de)
        self.assertIn("options", de)

    def test_hacs_json_matches_domain(self):
        hacs = json.loads((ROOT / "hacs.json").read_text())
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        expected_zip = f"{manifest['domain']}.zip"
        self.assertEqual(hacs["filename"], expected_zip)

    def test_store_module_exists(self):
        self.assertTrue((COMPONENT / "store.py").exists())

    def test_websocket_api_module_exists(self):
        self.assertTrue((COMPONENT / "websocket_api.py").exists())

    def test_sound_registry_module_exists(self):
        self.assertTrue((COMPONENT / "sound_registry.py").exists())


if __name__ == "__main__":
    unittest.main()
