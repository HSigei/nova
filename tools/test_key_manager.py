"""Offline tests for key preference and local .env management."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from brain.backends import BrainRouter, KeyPool
from core import key_manager


class KeyManagementTests(unittest.TestCase):
    def test_preferred_key_keeps_automatic_fallback(self):
        pool = KeyPool(
            ["first-test-key", "second-test-key"],
            key_ids=["TEST_API_KEY_1", "TEST_API_KEY_2"],
            preferred_id="TEST_API_KEY_2",
        )

        self.assertEqual(pool.candidates(), ["second-test-key", "first-test-key"])
        pool.cooldown("second-test-key", 60)
        self.assertEqual(pool.candidates(), ["first-test-key"])
        status = pool.statuses()
        self.assertEqual([key["id"] for key in status if key["preferred"]], ["TEST_API_KEY_2"])
        self.assertNotIn("second-test-key", repr(status))

    def test_router_picks_up_added_key_without_restart(self):
        first_name, second_name = "NOVATEST_API_KEY_1", "NOVATEST_API_KEY_2"
        with patch.dict(os.environ, {first_name: "first-test-key"}, clear=False):
            os.environ.pop(second_name, None)
            try:
                router = BrainRouter({
                    "agent_name": "Nova",
                    "cloud": {
                        "enabled": True,
                        "order": ["novatest"],
                        "timeout_seconds": 1,
                        "key_preferences": { "novatest": second_name },
                        "novatest": {"base_url": "https://example.test", "models": ["test-model"]},
                    },
                })
                os.environ[second_name] = "second-test-key"
                router.sync_keys()
                provider = router.providers[0]
                self.assertEqual(provider.pool.candidates(),
                                 ["second-test-key", "first-test-key"])
            finally:
                os.environ.pop(first_name, None)
                os.environ.pop(second_name, None)

    def test_add_key_appends_local_env_and_updates_process(self):
        variable = "NOVATEST_API_KEY_1"
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(key_manager, "ROOT", Path(temp)), patch.dict(os.environ, {}, clear=False):
                os.environ.pop(variable, None)
                try:
                    name = key_manager.add_api_key("novatest", "new-test-key-12345", {"novatest"})
                    self.assertEqual(name, variable)
                    self.assertEqual(os.environ[variable], "new-test-key-12345")
                    self.assertIn(f"{variable}=new-test-key-12345",
                                  (Path(temp) / ".env").read_text(encoding="utf-8"))
                finally:
                    os.environ.pop(variable, None)

    def test_invalid_key_is_not_saved(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(key_manager, "ROOT", Path(temp)):
            with self.assertRaises(ValueError):
                key_manager.add_api_key("novatest", "bad key", {"novatest"})
            self.assertFalse((Path(temp) / ".env").exists())


if __name__ == "__main__":
    unittest.main()
