"""Check the packaged monitor command across abrupt owner exits, without networking."""
import json
import os
from pathlib import Path
import re
import select
import subprocess
import tempfile
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")


@unittest.skipUnless(SOURCE, "requires a built shell")
class MonitorLifetime(unittest.TestCase):
    def test_no_orphan_after_owner_exit(self):
        source = (Path(SOURCE) / "services/NetworkManager.qml").read_text()
        command = json.loads(re.search(r"id: _monitor\s+running: true\s+command: (\[.*?\])", source)[1])
        self.assertEqual(command[-2:], ["nmcli", "monitor"])
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder) / "nmcli"
            fake.write_text('#!/bin/sh\ntest "$1" = monitor || exit 1\necho $$\nexec sleep 10\n')
            fake.chmod(0o700)
            env = dict(os.environ, PATH=folder + ":" + os.environ["PATH"])
            for _ in range(20):
                with subprocess.Popen(["sh", "-c", '"$@" & wait', "owner", *command],
                                      stdout=subprocess.PIPE, env=env) as owner:
                    try:
                        self.assertTrue(select.select([owner.stdout], [], [], 2)[0])
                        pid = int(owner.stdout.readline())
                        fd = os.pidfd_open(pid)
                        try:
                            self.assertFalse(select.select([fd], [], [], 0)[0])
                            owner.kill()
                            owner.wait(timeout=2)
                            self.assertTrue(select.select([fd], [], [], 2)[0], "orphan monitor")
                        finally:
                            os.close(fd)
                    finally:
                        owner.kill()
