import os
import re
import subprocess
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")


def run_line():
    with open(os.path.join(ROOT, "action.yml")) as f:
        return re.search(r"^\s+run: (.+)$", f.read(), re.M).group(1)


class ActionStep(unittest.TestCase):
    def test_script_failure_fails_the_step(self):
        # GitHub runs composite bash steps as `bash -eo pipefail`
        env = {k: v for k, v in os.environ.items() if not k.startswith("KPC_")}
        with tempfile.NamedTemporaryFile() as out:
            env.update(GITHUB_ACTION_PATH=ROOT, GITHUB_OUTPUT=out.name)  # no KPC_USERNAME -> script exits 1
            r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", run_line()],
                               env=env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
