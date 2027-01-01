import argparse
import difflib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import zlib
from contextlib import contextmanager
from datetime import datetime

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
CRITICS_DIR = os.path.join(SCRIPTS, "..", "agents", "critics")
LISTS = ("before_units", "units", "after_units", "agents", "findings", "decisions", "timeline", "waiting_on_you", "tokens", "suggestions", "handoffs")


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


@contextmanager
def locked(records):
    handle = os.open(records, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def load(records):
    with open(os.path.join(records, "state.json"), encoding="utf-8") as f:
        state = json.load(f)
    for key in LISTS:
        state.setdefault(key, [])
    return state


def save(records, state, event):
    state["updated"] = now()
    state["timeline"].append({"time": state["updated"], "event": event})
    path = os.path.join(records, "state.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(path + ".tmp", path)
    write_handoff(records, state)
    with open(os.path.join(records, "progress.md"), "a", encoding="utf-8") as f:
        f.write(f"- {state['updated']} {event}\n")
    subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "render.py"), records], check=True, stdout=subprocess.DEVNULL
    )


def write_handoff(records, state):
    lines = [f"# Handoff: {state['title']}", "", f"Phase: {state['phase']} (updated {state['updated']})"]
    findings = [f"{f['unit']} {f['critic']}: {f['text']}" for f in state["findings"]]
    for title, items in (("Waiting on you", state["waiting_on_you"]), ("Open findings", findings), ("Rulings", state["decisions"])):
        if items:
            lines += ["", f"## {title}", "", *(f"- {item}" for item in items)]
    for target in dict.fromkeys(note["target"] for note in state["handoffs"]):
        lines += note_section(state, target)
    path = os.path.join(records, "handoff.md")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(path + ".tmp", path)


def note_section(state, target):
    lines = ["", f"## {target}"]
    for note in state["handoffs"]:
        if note["target"] == target:
            lines += ["", f"### {note['by']} ({note['time']})", "", note["text"]]
    return lines


def notes(args):
    state = load(args.records)
    target = args.unit or args.stage
    rulings = ["## Rulings", "", *(f"- {item}" for item in state["decisions"])] if state["decisions"] else []
    found = any(note["target"] == target for note in state["handoffs"])
    section = note_section(state, target) if found else ["", f"no notes for {target}"]
    print("\n".join(rulings + section).strip())


def find(items, key, value):
    return next((item for item in items if item.get(key) == value), None)


def find_or_add(items, key, value, defaults):
    item = find(items, key, value)
    if item is None:
        item = {key: value, **defaults}
        items.append(item)
    return item


def stage_entry(steps, name):
    return find_or_add(steps, "name", name, {"status": "pending", "round": 1, "critics": {}, "history": []})


STAGES = ("Spec", "Design", "UI design", "Plan", "Final")
NO_TARGET = ("clerk", "researcher", "lead")
RUNNING = ("Tests", "Implement", "Critique")


def init(args):
    os.makedirs(os.path.join(args.records, "reports"), exist_ok=True)
    with locked(args.records):
        create(args)


def create(args):
    if os.path.exists(os.path.join(args.records, "state.json")):
        sys.exit("state.json already exists")
    state = {"title": args.title, "phase": "Starting", **{key: [] for key in LISTS}}
    save(args.records, state, "Records created")


def phase(state, args):
    state["phase"] = args.text
    return f"Phase: {args.text}"


def verdict(state, args):
    if args.unit:
        entry = find(state["units"], "id", args.unit)
        if entry is None:
            sys.exit(f"unknown unit {args.unit}; add it with the unit command first")
    else:
        entry = stage_entry(state["before_units"], args.stage)
    value = "happy" if args.happy else "changes wanted"
    entry.setdefault("critics", {})[args.critic] = value
    entry["round"] = args.round
    past = find_or_add(entry.setdefault("history", []), "round", args.round, {"critics": {}})
    past["critics"][args.critic] = value
    detail = value if args.happy else f"{value} {args.changes[0]}C {args.changes[1]}I"
    report = f" ({args.report})" if args.report else ""
    return f"{args.unit or args.stage} r{args.round} {args.critic}: {detail}{report}"


def unit(state, args):
    defaults = {"name": args.id, "deps": [], "stage": "Waiting", "round": 1, "tests": {"pass": 0, "fail": 0}, "critics": {}}
    entry = find_or_add(state["units"], "id", args.id, defaults)
    given = {"name": args.name, "stage": args.stage, "round": args.round, "commit": args.commit}
    changes = {key: value for key, value in given.items() if value is not None}
    if args.deps is not None:
        changes["deps"] = [d for d in args.deps.split(",") if d]
    if args.files is not None:
        changes["files"] = [f for f in args.files.split(",") if f]
    if args.tests:
        changes["tests"] = {"pass": args.tests[0], "fail": args.tests[1]}
    entry.update(changes)
    if args.critics:
        for critic in args.critics.split(","):
            entry["critics"].setdefault(critic, "pending")
        changes["critics"] = args.critics
    return f"Unit {args.id}: " + ", ".join(f"{key}={value}" for key, value in changes.items())


def step(state, args):
    steps = state[f"{args.where}_units"]
    if args.where == "before":
        entry = stage_entry(steps, args.name)
    else:
        entry = find_or_add(steps, "name", args.name, {"model": "", "status": "pending"})
    given = {"model": args.model, "status": args.status, "round": args.round, "result": args.result}
    entry.update({key: value for key, value in given.items() if value is not None})
    result = f", {args.result}" if args.result else ""
    return f"{args.name}: {entry['status']}{result}"


def named_for_target(state, name):
    targets = [*STAGES, *(u["id"] for u in state["units"]), *(s["name"] for s in state["after_units"])]
    return any(name.casefold().startswith(f"{t.casefold()} ") and name[len(t) + 1:].strip() for t in targets)


def start(state, args):
    if not args.model.strip() or not args.task.strip():
        sys.exit("start needs a --model and a --task")
    if args.agent not in NO_TARGET and not named_for_target(state, args.agent):
        sys.exit(f"name {args.agent!r} as '<stage or unit> <role>', e.g. 'U1 tester' (add the unit first)")
    entry = find_or_add(state["agents"], "agent", args.agent, {})
    entry.update({"model": args.model, "task": args.task, "status": "running"})
    return f"Started {args.agent} ({args.model})"


def stuck(entry):
    return entry.get("round", 1) >= 2 and "changes wanted" in entry.get("critics", {}).values()


def ready_units(state, cap):
    units = state["units"]
    done = {u["id"] for u in units if u["stage"] == "Done"}
    running = [u for u in units if u["stage"] in RUNNING]
    busy = {path for u in running for path in u.get("files", [])}
    ready = []
    for u in units:
        files = set(u.get("files", []))
        if len(running) + len(ready) >= cap:
            break
        if u["stage"] != "Waiting" or not set(u["deps"]) <= done or files & busy:
            continue
        ready.append(u["id"])
        busy |= files
    return ready


def next_actions(args):
    state = load(args.records)
    parked = [s["name"] for s in state["before_units"] if stuck(s) and s.get("status") not in ("done", "parked")]
    parked += [u["id"] for u in state["units"] if stuck(u) and u["stage"] not in ("Done", "Parked")]
    lines = [f"park {target}" for target in parked] + [f"start {key}" for key in ready_units(state, args.cap)]
    print("\n".join(lines) or "nothing to start")


def stop(state, args):
    entry = find_or_add(state["agents"], "agent", args.agent, {"model": "", "task": ""})
    entry["status"] = "finished"
    if args.tokens is None:
        return f"Stopped {args.agent}"
    entry["tokens"] = args.tokens
    state["tokens"].append({"agent": args.agent, "tokens": args.tokens})
    return f"Stopped {args.agent}, {args.tokens} tokens"


def ruling(state, args):
    state["decisions"].append(args.text)
    return f"RULING: {args.text}"


def finding(state, args):
    if args.clear:
        state["findings"] = [f for f in state["findings"] if f["unit"] != args.unit]
        return f"Cleared findings for {args.unit}"
    if not args.critic or not args.text:
        sys.exit("a finding needs --critic and --text")
    state["findings"].append({"critic": args.critic, "unit": args.unit, "text": args.text})
    return f"Finding {args.unit} {args.critic}: {args.text}"


def wait(state, args):
    items = [i for i in state["waiting_on_you"] if i != args.text]
    state["waiting_on_you"] = items if args.done else items + [args.text]
    return f"{'Done' if args.done else 'Waiting on you'}: {args.text}"


def suggest(state, args):
    defaults = {"text": args.text, "evidence": "", "status": "proposed"}
    matches = [s for s in state["suggestions"] if (s["target"], s["text"]) == (args.target, args.text)]
    entry = matches[0] if matches else {"target": args.target, **defaults}
    if not matches:
        state["suggestions"].append(entry)
    if args.evidence:
        entry["evidence"] = args.evidence
    if args.applied:
        entry["status"] = "applied"
    return f"Suggestion for {args.target} ({entry['status']}): {args.text}"


def handoff(state, args):
    with open(args.file, encoding="utf-8") as f:
        text = f.read().strip()
    if not text:
        sys.exit(f"empty handoff note: {args.file}")
    target = args.unit or args.stage
    note = next((n for n in state["handoffs"] if (n["target"], n["by"]) == (target, args.by)), None)
    if note is None:
        note = {"target": target, "by": args.by}
        state["handoffs"].append(note)
    note.update({"text": text, "time": now()})
    return f"Handoff note: {target} by {args.by}"


def missing_handoffs(state):
    done = [s["name"] for s in state["before_units"] if s.get("status") == "done"]
    done += [u["id"] for u in state["units"] if u.get("stage") == "Done"]
    if any(s.get("status") == "done" for s in state["after_units"]):
        done.append("Final")
    noted = {note["target"] for note in state["handoffs"]}
    return [f"{target} has no handoff note" for target in done if target not in noted]


def critic_names():
    return [name[:-3] for name in os.listdir(CRITICS_DIR) if name.endswith(".md")]


def recorded_reports(state):
    names = set()
    for entry in state["before_units"] + state["units"]:
        prefix = f"{entry['id']}-" if "id" in entry else ""
        for past in entry.get("history", []):
            names.update(f"{prefix}{critic}-r{past['round']}.md" for critic in past["critics"])
    return names


def written_reports(records):
    critics = critic_names()
    names = set()
    for name in os.listdir(os.path.join(records, "reports")):
        match = re.match(r"(.+)-r\d+\.md$", name)
        if not match:
            continue
        stem = match.group(1)
        if stem in critics or any(stem.endswith(f"-{critic}") for critic in critics):
            names.add(name)
    return names


def git_problems(units, repo):
    problems = []
    for entry in units:
        if entry.get("stage") != "Done":
            continue
        commit = entry.get("commit")
        if not commit:
            problems.append(f"{entry['id']} is Done with no commit")
            continue
        command = ["git", "-C", repo, "merge-base", "--is-ancestor", commit, "HEAD"]
        if subprocess.run(command, capture_output=True).returncode != 0:
            problems.append(f"{entry['id']} commit {commit} is not in HEAD")
    return problems


def check(args):
    state = load(args.records)
    recorded, written = recorded_reports(state), written_reports(args.records)
    problems = [f"{name} has no recorded verdict" for name in sorted(written - recorded)]
    problems += [f"{name} is missing from reports/" for name in sorted(recorded - written)]
    problems += git_problems(state["units"], args.repo)
    problems += missing_handoffs(state)
    if problems:
        sys.exit("\n".join(problems))
    print("records match")


def inside(repo, path):
    full = os.path.realpath(os.path.join(repo, path))
    if os.path.commonpath([full, repo]) != repo:
        sys.exit(f"{path} is outside the project")
    return os.path.relpath(full, repo)


def snapshot_dir(records, name):
    if os.path.basename(name) != name or name.startswith("."):
        sys.exit(f"bad snapshot name: {name}")
    return os.path.join(records, "snapshots", name)


def files_under(root, path, skip=None):
    full = os.path.normpath(os.path.join(root, path))
    if os.path.isfile(full):
        return {os.path.normpath(path)}
    found = set()
    for folder, subfolders, names in os.walk(full):
        subfolders[:] = [d for d in subfolders if d not in (".git", "__pycache__", "node_modules") and os.path.join(folder, d) != skip]
        found.update(os.path.relpath(os.path.join(folder, n), root) for n in names)
    return found


def snapshot(args):
    repo, records = os.path.realpath(args.repo), os.path.realpath(args.records)
    target = snapshot_dir(records, args.name)
    if os.path.exists(target):
        sys.exit(f"snapshot {args.name} already exists")
    paths = [inside(repo, path) for path in args.paths]
    os.makedirs(target)
    for path in paths:
        for name in files_under(repo, path, skip=records):
            copy = os.path.join(target, name)
            os.makedirs(os.path.dirname(copy), exist_ok=True)
            shutil.copy2(os.path.join(repo, name), copy)
    with open(target + ".paths", "w", encoding="utf-8") as f:
        json.dump(paths, f)
    print(target)


def read_lines(path):
    if not os.path.isfile(path):
        return []
    with open(path, "rb") as f:
        data = f.read()
    if b"\0" in data:
        return [f"binary, {len(data)} bytes, crc {zlib.crc32(data)}\n"]
    return data.decode("utf-8", errors="replace").splitlines(keepends=True)


def diff(args):
    repo, records = os.path.realpath(args.repo), os.path.realpath(args.records)
    before = snapshot_dir(records, args.name)
    if not os.path.isfile(before + ".paths"):
        sys.exit(f"unknown snapshot: {args.name}")
    with open(before + ".paths", encoding="utf-8") as f:
        paths = json.load(f)
    names = set()
    for path in paths:
        names |= files_under(before, path) | files_under(repo, path, skip=records)
    lines = []
    for name in sorted(names):
        old, new = read_lines(os.path.join(before, name)), read_lines(os.path.join(repo, name))
        for line in difflib.unified_diff(old, new, f"a/{name}", f"b/{name}"):
            lines.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    with open(before + ".diff", "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"{before}.diff")


def parser():
    root = argparse.ArgumentParser(description="Update factory records and re-render the dashboard.")
    commands = root.add_subparsers(dest="command", required=True)

    def command(name, handler):
        sub = commands.add_parser(name)
        sub.add_argument("records")
        sub.set_defaults(handler=handler)
        return sub

    command("init", init).add_argument("--title", required=True)
    command("phase", phase).add_argument("text")

    sub = command("verdict", verdict)
    target = sub.add_mutually_exclusive_group(required=True)
    target.add_argument("--stage")
    target.add_argument("--unit")
    result = sub.add_mutually_exclusive_group(required=True)
    result.add_argument("--happy", action="store_true")
    result.add_argument("--changes", nargs=2, type=int, metavar=("CRITICAL", "IMPORTANT"))
    sub.add_argument("--critic", required=True)
    sub.add_argument("--round", type=int, required=True)
    sub.add_argument("--report")

    sub = command("unit", unit)
    sub.add_argument("id")
    sub.add_argument("--name")
    sub.add_argument("--deps")
    sub.add_argument("--critics")
    sub.add_argument("--files")
    sub.add_argument("--stage", choices=["Waiting", "Tests", "Implement", "Critique", "Done", "Parked"])
    sub.add_argument("--round", type=int)
    sub.add_argument("--tests", nargs=2, type=int, metavar=("PASS", "FAIL"))
    sub.add_argument("--commit")

    sub = command("step", step)
    sub.add_argument("where", choices=["before", "after"])
    sub.add_argument("name")
    sub.add_argument("--model")
    sub.add_argument("--status", choices=["pending", "running", "done", "parked"])
    sub.add_argument("--round", type=int)
    sub.add_argument("--result")

    sub = command("suggest", suggest)
    sub.add_argument("--target", required=True)
    sub.add_argument("--text", required=True)
    sub.add_argument("--evidence")
    sub.add_argument("--applied", action="store_true")

    sub = command("start", start)
    sub.add_argument("agent")
    sub.add_argument("--model", required=True)
    sub.add_argument("--task", default="")

    sub = command("stop", stop)
    sub.add_argument("agent")
    sub.add_argument("--tokens", type=int)

    command("ruling", ruling).add_argument("text")

    sub = command("finding", finding)
    sub.add_argument("--unit", required=True)
    sub.add_argument("--critic")
    sub.add_argument("--text")
    sub.add_argument("--clear", action="store_true")

    sub = command("wait", wait)
    sub.add_argument("text")
    sub.add_argument("--done", action="store_true")

    sub = command("handoff", handoff)
    target = sub.add_mutually_exclusive_group(required=True)
    target.add_argument("--stage", choices=["Spec", "Design", "UI design", "Plan", "Final"])
    target.add_argument("--unit")
    sub.add_argument("--by", required=True)
    sub.add_argument("--file", required=True)

    sub = command("notes", notes)
    target = sub.add_mutually_exclusive_group(required=True)
    target.add_argument("--stage", choices=STAGES)
    target.add_argument("--unit")

    command("next", next_actions).add_argument("--cap", type=int, required=True)

    command("check", check).add_argument("--repo", default=".")

    sub = command("snapshot", snapshot)
    sub.add_argument("name")
    sub.add_argument("paths", nargs="+")
    sub.add_argument("--repo", default=".")

    sub = command("diff", diff)
    sub.add_argument("name")
    sub.add_argument("--repo", default=".")
    return root


def main():
    args = parser().parse_args()
    if args.handler in (init, notes, next_actions, check, snapshot, diff):
        args.handler(args)
        return
    with locked(args.records):
        state = load(args.records)
        save(args.records, state, args.handler(state, args))


if __name__ == "__main__":
    main()
