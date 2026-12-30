import json
import os
import subprocess
import sys
import tempfile
import unittest

USAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage.py")


def reply(message_id, model, output, cache_read=100):
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 10, "cache_read_input_tokens": cache_read, "output_tokens": output}
    return {"message": {"id": message_id, "model": model, "usage": usage}}


class UsageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.logs = tmp.name

    def log(self, name, *lines):
        path = os.path.join(self.logs, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("".join(json.dumps(line) + "\n" for line in lines))

    def usage(self, code=0):
        result = subprocess.run([sys.executable, USAGE, self.logs], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return [line.split() for line in result.stdout.splitlines()]

    def test_counts_each_reply_once_for_every_agent(self):
        self.log("s1.jsonl", {"type": "user"}, reply("m1", "sonnet", 5))
        self.log("s1/subagents/agent-a.jsonl", reply("m2", "opus", 1), reply("m2", "opus", 7), reply("m3", "opus", 3))
        with open(os.path.join(self.logs, "s1/subagents/agent-a.meta.json"), "w") as f:
            json.dump({"description": "Critic: U1"}, f)
        rows = self.usage()
        self.assertIn(["2", "20", "200", "10", "opus", "s1", "Critic:", "U1"], rows)
        self.assertIn(["1", "10", "100", "5", "sonnet", "s1", "orchestrator"], rows)
        self.assertIn(["3", "30", "300", "15", "total"], rows)

    def test_no_logs_is_an_error(self):
        self.usage(code=1)


if __name__ == "__main__":
    unittest.main()
