import os,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import omokage as k

class Vault(unittest.TestCase):
    def test_vault_selection_after_rename(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"HOME":folder}, clear=True):
            base = Path(folder)/".local/state"
            current, previous, legacy = base/"omokage", base/"kuebiko", base/"kioku"
            self.assertEqual(k.vault_home(), current)
            previous.mkdir(mode=0o700, parents=True)
            (previous/"vault.sqlite").touch()
            self.assertEqual(k.vault_home(), previous)
            legacy.mkdir(mode=0o700, parents=True)
            (legacy/"vault.sqlite").touch()
            with self.assertRaisesRegex(ValueError, "OMOKAGE_HOME"):
                k.vault_home()
            (previous/"vault.sqlite").unlink()
            self.assertEqual(k.vault_home(), legacy)
            current.mkdir(mode=0o700)
            (current/"vault.sqlite").touch()
            with self.assertRaisesRegex(ValueError, "OMOKAGE_HOME"):
                k.vault_home()
            os.environ["KIOKU_HOME"] = str(legacy)
            self.assertEqual(k.vault_home(), legacy)
            os.environ["KUEBIKO_HOME"] = str(previous)
            self.assertEqual(k.vault_home(), previous)
            os.environ["OMOKAGE_HOME"] = str(current)
            self.assertEqual(k.vault_home(), current)

    def test_legacy_key_descriptor(self):
        with tempfile.TemporaryFile() as key:
            key.write(b"synthetic-password\n")
            for name in ("KIOKU_KEY_FD", "KUEBIKO_KEY_FD", "OMOKAGE_KEY_FD"):
                key.seek(0)
                with patch.dict(os.environ, {name:str(key.fileno())}, clear=True):
                    self.assertEqual(k.password(), b"synthetic-password")

    def test_encrypted(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,OMOKAGE_HOME=folder):
            key=b"fictional-password"
            with k.vault("life",key,True) as v:
                v["cases"]["test"]="never-in-cleartext"
            self.assertNotIn(b"never-in-cleartext",(Path(folder)/"vault.sqlite").read_bytes())
            with self.assertRaises(ValueError), k.vault("life",b"wrong-key"):
                pass
            with self.assertRaises(ValueError), k.vault("other",key):
                pass
            with self.assertRaises(RuntimeError), k.vault("life",key) as v:
                v["cases"].clear()
                raise RuntimeError()
            with k.vault("life",key) as v:
                self.assertIn("test",v["cases"])
    def test_version(self):
        state={"facts":{}}
        today=date(2026,12,14)
        row=dict(key="address",value="Alpha",source="test",confirmed=True,expires=str(today))
        k.remember(state,row,today)
        self.assertTrue(k.recall(state,"ALPHA",today))
        self.assertFalse(k.recall(state,"ALPHA",date(2026,12,15)))
        k.remember(state,dict(row,confirmed=False),today)
        self.assertFalse(k.recall(state,"alpha",today))
        self.assertEqual(len(state["facts"]["address"]),2)
