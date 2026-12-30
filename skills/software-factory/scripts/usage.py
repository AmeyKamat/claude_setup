import argparse
import glob
import json
import os
import re
import sys

FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def log_folder(path):
    if glob.glob(os.path.join(path, "*.jsonl")):
        return path
    name = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))
    return os.path.join(os.path.expanduser("~/.claude/projects"), name)


def replies(path):
    found = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            message = json.loads(line).get("message")
            if isinstance(message, dict) and message.get("usage"):
                found[message["id"]] = (message["model"], message["usage"])
    return found.values()


def agent_name(path):
    meta = path[: -len(".jsonl")] + ".meta.json"
    if not os.path.exists(meta):
        return "orchestrator"
    with open(meta, encoding="utf-8") as f:
        return json.load(f).get("description", "agent")


def session(folder, path):
    return os.path.relpath(path, folder).split(os.sep)[0].replace(".jsonl", "")[:8]


def rows(folder):
    totals = {}
    for path in glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True):
        name = agent_name(path)
        for model, usage in replies(path):
            row = totals.setdefault((path, model), [0, 0, 0, 0, model, session(folder, path), name])
            for i, field in enumerate(FIELDS):
                row[i] += usage.get(field) or 0
    return sorted(totals.values(), key=lambda row: -sum(row[:4]))


def main():
    args = argparse.ArgumentParser(description="Tokens per agent, from Claude Code session logs.")
    args.add_argument("project", help="project folder, or its folder of session logs")
    found = rows(log_folder(args.parse_args().project))
    if not found:
        sys.exit("no session logs found")
    print("input cache_write cache_read output model session agent")
    for row in found:
        print(*row)
    print(*(sum(row[i] for row in found) for i in range(4)), "total")


if __name__ == "__main__":
    main()
