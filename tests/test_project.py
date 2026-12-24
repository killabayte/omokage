"""Reproducible, offline acceptance checks with synthetic data only."""
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import omokage as m


DAY = date(2026, 12, 18)
SAMPLE = dict(key="stage.probe", base=0, value="Use /ready in staging", source="ADR-7",
              readers=["shogun", "niten"], expires=str(DAY))
PIN = {"key": SAMPLE["key"], "version": 1}
REQUEST = {"reader": "shogun", "versions": {"stage.probe": 1}}


class Project(unittest.TestCase):
    def setUp(self):
        self.state = {"facts": {}}
        m.propose(self.state, SAMPLE, DAY)

    def call(self, operation, data, today=DAY):
        return m.project_action(self.state, "p1", operation, data, today)

    def confirm(self):
        self.call("confirm", PIN)

    def test_explicit_decision_and_limited_output(self):
        with self.assertRaises(ValueError):
            self.call("context", REQUEST)
        self.confirm()
        envelope = self.call("context", REQUEST)
        body = envelope["payload"]
        self.assertEqual(set(body["facts"][0]), {"key", "version", "source", "expires", "value"})
        self.assertEqual(body["facts"][0]["source"], "ADR-7")
        raw = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        digest = hashlib.sha256(raw).hexdigest()
        reply = self.call("check", dict(REQUEST, sha256=digest, nonce="run-1"))
        self.assertEqual(reply, {"current": True, "sha256": digest, "nonce": "run-1", "checked": reply["checked"]})
        self.assertRegex(reply["checked"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")
        for reader in ("kagami", "tengu", "kurama", "shinobi", "tenjin", "other"):
            with self.subTest(reader=reader), self.assertRaises(ValueError):
                self.call("context", dict(REQUEST, reader=reader))
        with self.assertRaises(ValueError):
            self.call("check", dict(REQUEST, reader="niten", sha256=digest))
        with self.assertRaises(ValueError):
            m.project_action(self.state, "p2", "check", dict(REQUEST, sha256=digest), DAY)

    def test_correction_suspends_old_approval(self):
        self.confirm()
        self.call("propose", dict(SAMPLE, base=1, value="New rule"))
        for method, data in [("context", REQUEST), ("confirm", PIN), ("revoke", PIN),
                             ("propose", dict(SAMPLE, base=1))]:
            with self.subTest(method=method), self.assertRaises(ValueError):
                self.call(method, data)
        self.assertEqual(self.call("find", {"query": "probe"})["matches"], [])
        self.call("confirm", dict(PIN, version=2))
        req = dict(REQUEST, versions={"stage.probe": 2})
        self.assertEqual(self.call("context", req)["payload"]["facts"][0]["value"], "New rule")
        self.call("revoke", dict(PIN, version=2))
        for selection in (REQUEST, req):
            with self.assertRaises(ValueError):
                self.call("context", selection)
        with self.assertRaises(ValueError):
            self.call("confirm", dict(PIN, version=2))

    def test_expiry_is_inclusive(self):
        self.confirm()
        tomorrow = DAY + timedelta(days=1)
        self.assertTrue(self.call("context", REQUEST))
        with self.assertRaises(ValueError):
            self.call("context", REQUEST, tomorrow)
        self.assertEqual(self.call("find", {"query": "probe"}, tomorrow)["matches"], [])
        with self.assertRaises(ValueError):
            self.call("propose", dict(SAMPLE, base=1), tomorrow)

    def test_no_extra_fields_or_elevated_roles(self):
        for changes in ({"readers": ["kagami"]}, {"readers": []}, {"confirmed": True},
                        {"readers": ["shogun", "shogun"]}, {"base": False},
                        {"source": ""}, {"value": "ę"*513}, {"expires": "yesterday"}):
            with self.subTest(fields=changes), self.assertRaises(ValueError):
                self.call("propose", dict(SAMPLE, key="other", **changes))
        self.assertEqual(set(self.state["facts"]), {SAMPLE["key"]})

    def test_invalid_selection_rejects_whole_request(self):
        self.confirm()
        for versions in ({}, {"stage.probe": True}, {"stage.probe": 1, "other": 1},
                         {str(i): 1 for i in range(6)}):
            with self.subTest(versions=versions), self.assertRaises(ValueError):
                self.call("context", dict(REQUEST, versions=versions))
        with self.assertRaises(ValueError):
            self.call("context", dict(REQUEST, scope="other"))

    def test_budget_and_discovery(self):
        self.confirm()
        for i in range(11):
            key = "x" + str(i)
            self.call("propose", dict(SAMPLE, key=key, value="a"*1024))
            self.call("confirm", dict(PIN, key=key))
        hits = self.call("find", {"query": "x"})
        self.assertTrue(hits["truncated"])
        self.assertEqual(len(hits["matches"]), 10)
        self.assertEqual(self.call("find", {"query": "PROBE staging"})["matches"],
                         [dict(PIN, expires=str(DAY))])
        with self.assertRaisesRegex(ValueError, "too large"):
            self.call("context", dict(REQUEST, versions={"x"+str(i): 1 for i in range(4)}))
        pins = {"x3": 1, "x1": 1}
        self.assertEqual(self.call("context", dict(REQUEST, versions=pins)),
                         self.call("context", dict(REQUEST, versions=dict(reversed(list(pins.items()))))))


class Storage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "vault with spaces"
        self.secret = b"synthetic-only-passphrase"
        env = patch.dict(os.environ, {"OMOKAGE_HOME": str(self.home)}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_impact_knows_only_the_cases_that_a_store_holds(self):
        """No action of the CLI writes a case: a store that only the CLI wrote lists none."""
        with m.vault("p1", self.secret, True) as personal:
            m.remember(personal, dict(SAMPLE, confirmed=True), DAY)
            m.remember(personal, dict(SAMPLE, base=1, value="second version", confirmed=True), DAY)
            self.assertEqual(personal["cases"], {})
            self.assertEqual(m.impact(personal, "stage.probe"), [])

    def test_the_skill_asks_for_itself_and_edits_nothing(self):
        head = (Path(m.__file__).parent/"skills/omokage/SKILL.md").read_text(encoding="utf-8").split("---")[1]
        for line in ("disable-model-invocation: true", "disallowed-tools: Edit Write NotebookEdit"):
            self.assertIn(line, head.splitlines())

    def test_separate_domains_and_read_only_restore(self):
        with m.vault("p1", self.secret, True) as personal:
            m.remember(personal, dict(SAMPLE, value="personal-only", confirmed=True), DAY)
            personal["cases"]["c1"] = {"facts": {"stage.probe": 1}}
            personal["cases"]["c2"] = {"facts": {}}
        with m.vault("p1", self.secret, True, project=True) as project:
            self.assertEqual(project, {"facts": {}})
            m.propose(project, SAMPLE, DAY)
            m.decide(project, PIN, DAY, "confirm")
            m.propose(project, dict(SAMPLE, base=1, value="second version"), DAY)
        restored = self.root/"restored"
        shutil.copytree(self.home, restored)
        os.environ["OMOKAGE_HOME"] = str(restored)
        with m.vault("p1", self.secret, readonly=True) as db:
            self.assertEqual(m.impact(db, "stage.probe"), [{"case": "c1", "version": 1}])
            self.assertEqual(m.recall(db, "personal", DAY)["stage.probe"]["value"], "personal-only")
        with m.vault("p1", self.secret, project=True, readonly=True) as db:
            self.assertEqual(db, project)
            db["facts"].clear()
        for file in ("projects.sqlite", "vault.sqlite"):
            snapshot = (restored/file).read_bytes()
            self.assertEqual(snapshot, (self.home/file).read_bytes())
            self.assertNotIn(b"personal-only", snapshot)
            self.assertNotIn(b"second version", snapshot)
        shutil.copyfile(restored/"vault.sqlite", restored/"projects.sqlite")
        with self.assertRaises(ValueError), m.vault("p1", self.secret, project=True, readonly=True):
            self.fail("personal records must not decrypt in the project domain")

    def test_missing_scope_or_database_never_created_on_read(self):
        with self.assertRaises(OSError), m.vault("absent", self.secret, project=True, readonly=True):
            self.fail()
        self.assertFalse(self.home.exists())
        with m.vault("p1", self.secret, True, project=True):
            pass
        with self.assertRaises(ValueError), m.vault("other", self.secret, project=True, readonly=True):
            self.fail()
        with self.assertRaises(sqlite3.Error), m.vault("p1", self.secret, readonly=True):
            self.fail()
        self.assertFalse((self.home/"vault.sqlite").exists())

    def cli(self, action, data=None, project=True, fail=False):
        with tempfile.TemporaryFile() as secret:
            secret.write(self.secret)
            secret.seek(0)
            cmd = [sys.executable, "-B", str(Path(m.__file__).resolve()), "p1", action]
            if project:
                cmd.append("--project")
            proc = subprocess.run(cmd, text=True, capture_output=True, timeout=15, cwd=self.root,
                                  input=data if isinstance(data, str) else json.dumps(data),
                                  env=dict(os.environ, OMOKAGE_KEY_FD=str(secret.fileno())),
                                  pass_fds=(secret.fileno(),))
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        if fail:
            self.assertEqual(proc.stdout, "")
            self.assertNotIn("Traceback", proc.stderr)
            self.assertNotIn("sensitive-example", proc.stderr)
        else:
            return json.loads(proc.stdout)

    def test_end_to_end_and_refusals(self):
        self.assertEqual(subprocess.check_output([sys.executable, m.__file__, "--version"], text=True),
                         "Omokage 1.0.1\n")
        self.cli("init")
        self.cli("propose", dict(SAMPLE, expires="2099-12-31"))
        self.cli("confirm", PIN)
        self.assertEqual(self.cli("history", {"key": "stage.probe"})[0]["status"], "confirmed")
        self.assertEqual(self.cli("find", {"query": "ready"})["matches"][0]["version"], 1)
        result = self.cli("context", REQUEST)
        check = dict(REQUEST, sha256=result["sha256"])
        self.assertTrue(self.cli("check", check)["current"])
        self.cli("check", dict(check, sha256="wrong"), fail=True)
        self.cli("context", dict(REQUEST, reader="kagami"), fail=True)
        self.cli("revoke", PIN)
        self.cli("check", check, fail=True)
        self.cli("remember", SAMPLE, fail=True)
        self.cli("context", REQUEST, project=False, fail=True)
        self.cli("history", {"key": "sensitive-example"}, fail=True)
        self.cli("propose", '{"key":"abc","key":"sensitive-example"}', fail=True)
