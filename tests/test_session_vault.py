import os
import tempfile
import unittest

import session_guard
import session_vault


class TestSessionVault(unittest.TestCase):
    def test_load_and_save_vault_atomic(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            orig_dir = session_vault.VAULT_DIR
            orig_file = session_vault.VAULT_FILE
            try:
                session_vault.VAULT_DIR = tmpdir
                session_vault.VAULT_FILE = os.path.join(tmpdir, "vault.json")

                empty = session_vault.load_vault()
                self.assertEqual(empty["folders"], [])

                payload = {"folders": ["C:\\Projects"], "apps": ["VS Code"], "terminals": []}
                session_vault.save_vault(payload)
                loaded = session_vault.load_vault()
                self.assertEqual(loaded["folders"], ["C:\\Projects"])
                self.assertEqual(loaded["apps"], ["VS Code"])
                self.assertTrue(loaded["last_updated"])
            finally:
                session_vault.VAULT_DIR = orig_dir
                session_vault.VAULT_FILE = orig_file

    def test_is_real_user_app_filtering(self):
        self.assertTrue(session_vault.is_real_user_app("notepad.exe", r"C:\Windows\System32\notepad.exe"))
        self.assertTrue(session_vault.is_real_user_app("Code.exe", r"C:\Users\u\AppData\Local\Programs\Microsoft VS Code\Code.exe"))
        self.assertFalse(session_vault.is_real_user_app("svchost.exe", r"C:\Windows\System32\svchost.exe"))
        self.assertFalse(session_vault.is_real_user_app("chrome_crashpad_handler.exe", r"C:\Program Files\Google\Chrome\crashpad.exe"))

    def test_get_friendly_app_name(self):
        self.assertEqual(session_vault.get_friendly_app_name("Spotify.exe", ""), "Spotify")

    def test_guard_state_atomic_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            orig_dir = session_guard.VAULT_DIR
            orig_file = session_guard.GUARD_FILE
            try:
                session_guard.VAULT_DIR = tmpdir
                session_guard.GUARD_FILE = os.path.join(tmpdir, "guard_state.json")

                state = session_guard.load_guard_state()
                self.assertTrue(state["clean_exit"])
                state["clean_exit"] = False
                session_guard.save_guard_state(state)
                reloaded = session_guard.load_guard_state()
                self.assertFalse(reloaded["clean_exit"])
            finally:
                session_guard.VAULT_DIR = orig_dir
                session_guard.GUARD_FILE = orig_file


if __name__ == "__main__":
    unittest.main()
