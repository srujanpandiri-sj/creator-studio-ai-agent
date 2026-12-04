import os
import unittest

from core.agent import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OPENAI_MODEL,
    get_configured_keys,
    resolve_provider,
)


class AgentProviderTests(unittest.TestCase):
    def setUp(self):
        self._saved_env = {
            key: os.environ.get(key)
            for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "GEMINI_MODEL", "OPENAI_MODEL")
        }
        for key in self._saved_env:
            os.environ.pop(key, None)

    def tearDown(self):
        for key, value in self._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_detects_gemini_key(self):
        os.environ["GEMINI_API_KEY"] = "AQ.test-key"
        provider, key, model = resolve_provider()
        self.assertEqual(provider, "gemini")
        self.assertEqual(key, "AQ.test-key")
        self.assertEqual(model, DEFAULT_GEMINI_MODEL)

    def test_detects_gemini_key_placed_in_openai_env(self):
        os.environ["OPENAI_API_KEY"] = "AQ.misplaced-key"
        gemini_key, openai_key = get_configured_keys()
        self.assertEqual(gemini_key, "AQ.misplaced-key")
        self.assertEqual(openai_key, "")
        provider, key, model = resolve_provider(model="gpt-5.4")
        self.assertEqual(provider, "gemini")
        self.assertEqual(key, "AQ.misplaced-key")
        self.assertEqual(model, DEFAULT_GEMINI_MODEL)

    def test_selects_openai_when_only_openai_key_set(self):
        os.environ["OPENAI_API_KEY"] = "sk-proj-test"
        provider, key, model = resolve_provider()
        self.assertEqual(provider, "openai")
        self.assertEqual(key, "sk-proj-test")
        self.assertEqual(model, DEFAULT_OPENAI_MODEL)

    def test_raises_when_no_key_configured(self):
        with self.assertRaises(RuntimeError):
            resolve_provider()


if __name__ == "__main__":
    unittest.main()
