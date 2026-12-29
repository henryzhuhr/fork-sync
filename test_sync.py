import io
import json
import os
import runpy
import unittest
from subprocess import CompletedProcess
from unittest.mock import patch


class SyncTest(unittest.TestCase):
    def run_sync(self, dry=False):
        calls = []
        names = ["stats", "oh-my-cv", "OPPO-Pad-Mini-macOS-Release",
                 "diverged", "same", "denied", "unreadable", "still-on", "ok", "off"]
        public = dict(private=False, visibility="public", fork=True, archived=False, disabled=False)

        def gh(cmd, **kwargs):
            path, *args = cmd[2:]
            name = path.split("/")[2]
            if path.startswith("users/"):
                data = [[dict(public, name=n) for n in names]]
            elif path.endswith("/commits/main"):
                data = {"sha": "new"}
            elif "/git/ref/" in path:
                data = {"object": {"sha": "new" if name == "same" else "old"}}
            elif "/compare/" in path:
                data = dict(status="ahead", behind_by=int(name == "diverged"),
                            ahead_by=1, merge_base_commit={"sha": "old"})
            elif path.endswith("/actions/permissions"):
                if name == "unreadable" or (name == "denied" and args):
                    return CompletedProcess(cmd, 1, "", "HTTP 403")
                if args:
                    self.assertEqual(args, ["-X", "PUT", "-F", "enabled=false"])
                    calls.append(("disable", name))
                    return CompletedProcess(cmd, 0, "", "")
                data = {"enabled": name == "still-on" or
                        (name != "off" and ("disable", name) not in calls)}
            elif "/git/refs/" in path:
                calls.append(("sync", name))
                data = {"object": {"sha": "new"}}
            else:
                self.assertNotIn(name, names[:3])
                data = dict(public, owner={"login": "henryzhuhr"}, default_branch="main",
                            parent=dict(public, full_name="org/up", default_branch="main"))
            return CompletedProcess(cmd, 0, json.dumps(data), "")

        with patch.dict(os.environ, SYNC_TOKEN="test", DRY_RUN=str(dry).lower(),
                        GITHUB_STEP_SUMMARY=os.devnull), patch("subprocess.run", gh), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            runpy.run_path("sync.py")
            self.assertIn("| unreadable | 跳过", out.getvalue())
            if not dry:
                for name in ("denied", "still-on"):
                    self.assertIn(f"| {name} | 跳过", out.getvalue())
        return calls

    def test_guard(self):
        self.assertEqual(self.run_sync(), [("disable", "same"), ("disable", "still-on"),
                                           ("disable", "ok"), ("sync", "ok"), ("sync", "off")])

    def test_dry_run(self):
        self.assertEqual(self.run_sync(True), [])
