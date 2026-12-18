import os,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import omokage as k

class Vault(unittest.TestCase):
    def test_vault_location(self):
        with patch.dict(os.environ, {"HOME":"/home/example"}, clear=True):
            self.assertEqual(k.vault_home(), Path("/home/example/.local/state/omokage"))
            os.environ["OMOKAGE_HOME"] = ""
            with self.assertRaises(ValueError):
                k.vault_home()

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
