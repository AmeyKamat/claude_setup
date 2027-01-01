import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

RECORD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "record.py")


class RecordTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = tmp.name
        self.records = os.path.join(self.repo, "docs", "factory")
        self.record("init", "--title", "Demo")

    def record(self, command, *args, code=0):
        result = subprocess.run(
            [sys.executable, RECORD, command, self.records, *args], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def state(self):
        with open(os.path.join(self.records, "state.json")) as f:
            return json.load(f)

    def read(self, name):
        with open(os.path.join(self.records, name)) as f:
            return f.read()

    def detail(self, node):
        found = re.search(f'<section class="detail" data-id="{node}" hidden>(.*?)</section>', self.read("dashboard.html"), re.S)
        self.assertIsNotNone(found, f"no detail for {node}")
        return found.group(1)

    def tooltip(self, node):
        return re.search(f'data-id="{node}"><title>(.*?)</title>', self.read("dashboard.html"), re.S).group(1)

    def legacy_agent(self, name, model="sonnet"):
        state = self.state()
        state["agents"].append({"agent": name, "model": model, "task": "t", "status": "running"})
        with open(os.path.join(self.records, "state.json"), "w") as f:
            json.dump(state, f)
        self.record("phase", "Build")

    def report(self, name):
        path = os.path.join(self.records, "reports", name)
        with open(path, "w") as f:
            f.write("report\n")

    def git(self, *args):
        result = subprocess.run(
            ["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t@t", *args],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()

    def commit(self):
        self.git("commit", "-q", "--allow-empty", "-m", "c")
        return self.git("rev-parse", "HEAD")

    def test_init_creates_records_and_dashboard(self):
        self.assertEqual(self.state()["title"], "Demo")
        self.assertIn("Demo", self.read("dashboard.html"))
        self.assertTrue(os.path.isdir(os.path.join(self.records, "reports")))

    def test_init_refuses_to_overwrite(self):
        self.record("init", "--title", "Other", code=1)
        self.assertEqual(self.state()["title"], "Demo")

    def test_stage_verdicts_keep_every_round(self):
        self.record("verdict", "--stage", "Spec", "--critic", "spec-user", "--round", "1", "--changes", "0", "2")
        self.record("verdict", "--stage", "Spec", "--critic", "spec-user", "--round", "2", "--happy")
        spec = self.state()["before_units"][0]
        self.assertEqual(
            [r["critics"]["spec-user"] for r in spec["history"]], ["changes wanted", "happy"]
        )
        self.assertEqual(spec["critics"]["spec-user"], "happy")
        self.assertEqual(spec["round"], 2)
        self.assertIn("changes wanted 0C 2I", self.read("progress.md"))

    def test_unit_verdict_is_recorded_on_the_unit(self):
        self.record("unit", "U1", "--name", "Store", "--critics", "code-functionality")
        self.assertEqual(self.state()["units"][0]["critics"], {"code-functionality": "pending"})
        self.record("verdict", "--unit", "U1", "--critic", "code-functionality", "--round", "1", "--happy")
        unit = self.state()["units"][0]
        self.assertEqual(unit["critics"]["code-functionality"], "happy")
        self.assertEqual(unit["history"][0], {"round": 1, "critics": {"code-functionality": "happy"}})

    def test_verdict_for_unknown_unit_fails(self):
        self.record("verdict", "--unit", "U9", "--critic", "code-api", "--round", "1", "--happy", code=1)
        self.assertEqual(self.state()["units"], [])

    def test_unit_update_keeps_other_fields(self):
        self.record("unit", "U1", "--name", "Store", "--deps", "U0,U2")
        self.record("unit", "U1", "--stage", "Implement", "--tests", "3", "1")
        unit = self.state()["units"][0]
        self.assertEqual(
            (unit["name"], unit["deps"], unit["stage"], unit["tests"]),
            ("Store", ["U0", "U2"], "Implement", {"pass": 3, "fail": 1}),
        )

    def test_step_updates_stage_status(self):
        self.record("step", "after", "Holistic review", "--model", "opus", "--status", "running")
        self.assertEqual(
            self.state()["after_units"], [{"name": "Holistic review", "model": "opus", "status": "running"}]
        )

    def test_dashboard_shows_the_final_review_verdict(self):
        self.record("step", "after", "Holistic review", "--result", "CHANGES 0C 1I")
        self.record("step", "after", "Holistic review", "--result", "HAPPY 0C 0I <2M>", "--status", "done")
        self.assertEqual(self.state()["after_units"][0]["result"], "HAPPY 0C 0I <2M>")
        dashboard = self.read("dashboard.html")
        self.assertIn("HAPPY 0C 0I &lt;2M&gt;", dashboard)
        self.assertNotIn("CHANGES 0C 1I</td>", dashboard)

    def test_dashboard_lists_retrospective_suggestions(self):
        self.assertIn("No suggestions yet", self.read("dashboard.html"))
        self.record("suggest", "--target", "skill", "--text", "Cap builds", "--evidence", "4 at once")
        self.record("suggest", "--target", "skill", "--text", "Cap builds", "--applied")
        self.assertEqual(
            self.state()["suggestions"],
            [{"target": "skill", "text": "Cap builds", "evidence": "4 at once", "status": "applied"}],
        )
        dashboard = self.read("dashboard.html")
        for shown in ("Retrospective suggestions", "Cap builds", "4 at once", "applied"):
            self.assertIn(shown, dashboard)

    def test_agent_start_and_stop_record_tokens(self):
        self.record("unit", "U1", "--name", "a")
        self.record("start", "U1 tester", "--model", "sonnet", "--task", "tests")
        self.assertEqual(self.state()["agents"][0]["status"], "running")
        self.record("stop", "U1 tester", "--tokens", "1200")
        state = self.state()
        self.assertEqual(state["agents"][0]["status"], "finished")
        self.assertEqual(state["tokens"], [{"agent": "U1 tester", "tokens": 1200}])

    def test_dashboard_keeps_each_agents_model_after_it_finishes(self):
        self.record("unit", "U1", "--name", "a")
        self.record("start", "U1 tester", "--model", "sonnet", "--task", "tests")
        self.record("start", "Spec spec-user", "--model", "opus", "--task", "review")
        self.record("stop", "U1 tester", "--tokens", "1200")
        dashboard = self.read("dashboard.html")
        self.assertIn("<td>U1 tester</td><td>sonnet</td><td>tests</td><td>finished</td><td>1200</td>", dashboard)
        self.assertIn("<td>Spec spec-user</td><td>opus</td><td>review</td><td>running</td><td></td>", dashboard)

    def test_resumed_agent_has_one_row(self):
        self.record("start", "Plan planner", "--model", "opus", "--task", "t")
        self.record("stop", "Plan planner", "--tokens", "10")
        self.record("start", "Plan planner", "--model", "opus", "--task", "t")
        self.assertEqual([a["status"] for a in self.state()["agents"]], ["running"])

    def test_only_rulings_become_decisions(self):
        self.record("start", "clerk", "--model", "haiku", "--task", "t")
        self.record("ruling", "Keep SQLite")
        self.assertEqual(self.state()["decisions"], ["Keep SQLite"])
        self.assertIn("RULING: Keep SQLite", self.read("progress.md"))

    def test_findings_and_waiting_items_can_be_added_and_removed(self):
        self.record("finding", "--unit", "U1", "--critic", "code-api", "--text", "slow")
        self.record("wait", "Check VoiceOver")
        self.assertEqual(len(self.state()["findings"]), 1)
        self.record("finding", "--unit", "U1", "--clear")
        self.record("wait", "Check VoiceOver", "--done")
        self.assertEqual((self.state()["findings"], self.state()["waiting_on_you"]), ([], []))

    def handoff(self, by, text, *target, code=0):
        note = os.path.join(self.repo, f"{by}.md")
        with open(note, "w") as f:
            f.write(text)
        return self.record("handoff", *(target or ("--stage", "Spec")), "--by", by, "--file", note, code=code)

    def test_handoff_note_is_added_after_each_stage(self):
        self.handoff("product-manager", "Spec approved.")
        self.handoff("planner", "Start with U1.", "--stage", "Plan")
        notes = self.read("handoff.md")
        for shown in ("## Spec", "### product-manager", "Spec approved.", "## Plan", "Start with U1."):
            self.assertIn(shown, notes)

    def test_handoff_update_replaces_only_that_authors_note(self):
        self.handoff("tester", "3 failing tests", "--unit", "U1")
        self.handoff("implementer", "first try", "--unit", "U1")
        self.handoff("implementer", "fixed after review", "--unit", "U1")
        notes = self.read("handoff.md")
        self.assertIn("3 failing tests", notes)
        self.assertIn("fixed after review", notes)
        self.assertNotIn("first try", notes)

    def test_handoff_shows_open_items(self):
        self.record("ruling", "Keep SQLite")
        self.record("wait", "Check VoiceOver")
        self.record("finding", "--unit", "U1", "--critic", "code-api", "--text", "slow")
        notes = self.read("handoff.md")
        for shown in ("Keep SQLite", "Check VoiceOver", "U1 code-api: slow"):
            self.assertIn(shown, notes)

    def test_notes_prints_one_section_and_rulings(self):
        self.handoff("tester", "3 failing tests", "--unit", "U1")
        self.handoff("tester", "other unit", "--unit", "U2")
        self.record("ruling", "Keep SQLite")
        before = self.state()
        shown = self.record("notes", "--unit", "U1")
        for expected in ("Keep SQLite", "## U1", "### tester", "3 failing tests"):
            self.assertIn(expected, shown)
        self.assertNotIn("other unit", shown)
        self.assertEqual(self.state(), before)

    def test_notes_for_a_stage_without_notes(self):
        self.assertEqual(self.record("notes", "--stage", "Plan").strip(), "no notes for Plan")

    def test_empty_handoff_note_is_refused(self):
        self.handoff("planner", "  \n", code=1)
        self.assertEqual(self.state()["handoffs"], [])

    def test_concurrent_writers_lose_nothing(self):
        writers = []
        for i in range(20):
            note = os.path.join(self.repo, f"n{i}.md")
            with open(note, "w") as f:
                f.write(f"note {i}")
            command = [sys.executable, RECORD, "handoff", self.records, "--unit", f"U{i}", "--by", "tester", "--file", note]
            writers.append(subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
        for writer in writers:
            _, error = writer.communicate()
            self.assertEqual(writer.returncode, 0, error)
        self.assertEqual(len(self.state()["handoffs"]), 20)
        notes = self.read("handoff.md")
        for i in range(20):
            self.assertIn(f"note {i}", notes)

    def test_check_finds_finished_work_with_no_handoff_note(self):
        self.record("step", "before", "Plan", "--status", "done")
        self.record("step", "after", "Holistic review", "--status", "done")
        self.record("unit", "U1", "--name", "a", "--stage", "Done")
        output = self.record("check", "--repo", self.repo, code=1)
        for missing in ("Plan", "U1", "Final"):
            self.assertIn(f"{missing} has no handoff note", output)

    def test_check_passes_on_matching_records(self):
        self.git("init", "-q")
        sha = self.commit()
        self.record("unit", "U1", "--name", "Store", "--stage", "Done", "--commit", sha)
        self.record("verdict", "--unit", "U1", "--critic", "code-api", "--round", "1", "--happy")
        self.record("verdict", "--stage", "Spec", "--critic", "spec-user", "--round", "1", "--happy")
        self.report("U1-code-api-r1.md")
        self.report("spec-user-r1.md")
        self.report("holistic-r1.md")
        self.handoff("implementer", "done", "--unit", "U1")
        self.record("check", "--repo", self.repo)

    def test_check_finds_report_without_verdict_and_verdict_without_report(self):
        self.record("unit", "U1", "--name", "Store")
        self.record("verdict", "--stage", "Spec", "--critic", "spec-user", "--round", "1", "--happy")
        self.report("U1-code-api-r1.md")
        output = self.record("check", "--repo", self.repo, code=1)
        self.assertIn("U1-code-api-r1.md has no recorded verdict", output)
        self.assertIn("spec-user-r1.md is missing", output)

    def test_check_finds_done_unit_that_is_not_in_git(self):
        self.git("init", "-q")
        self.commit()
        self.git("checkout", "-q", "-b", "side")
        unmerged = self.commit()
        self.git("checkout", "-q", "-")
        self.record("unit", "U1", "--name", "a", "--stage", "Done")
        self.record("unit", "U2", "--name", "b", "--stage", "Done", "--commit", unmerged)
        output = self.record("check", "--repo", self.repo, code=1)
        self.assertIn("U1 is Done with no commit", output)
        self.assertIn(f"U2 commit {unmerged} is not in HEAD", output)

    def test_dashboard_leaves_unassigned_critic_cells_blank(self):
        self.record("unit", "U1", "--name", "a", "--critics", "code-api")
        self.record("unit", "Q1", "--name", "b", "--critics", "code-quality")
        self.assertEqual(self.read("dashboard.html").count('<span class="pill muted">pending</span>'), 2)


    def write(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def test_snapshot_diff_shows_changed_added_and_removed_files(self):
        self.write("src/a.py", "old\n")
        self.write("src/gone.py", "bye\n")
        self.record("snapshot", "U1-r1", "src", "new.py", "--repo", self.repo)
        self.write("src/a.py", "new\n")
        self.write("new.py", "hello\n")
        os.remove(os.path.join(self.repo, "src/gone.py"))
        self.record("diff", "U1-r1", "--repo", self.repo)
        diff = self.read("snapshots/U1-r1.diff")
        for shown in ("-old", "+new", "-bye", "+hello", "b/src/a.py", "b/new.py"):
            self.assertIn(shown, diff)

    def test_snapshot_of_the_project_leaves_out_records_and_git(self):
        self.write("a.py", "a\n")
        self.write(".git/config", "x\n")
        self.record("snapshot", "Plan-r1", ".", "--repo", self.repo)
        copy = os.path.join(self.records, "snapshots", "Plan-r1")
        self.assertTrue(os.path.exists(os.path.join(copy, "a.py")))
        self.assertFalse(os.path.exists(os.path.join(copy, ".git")))
        self.assertFalse(os.path.exists(os.path.join(copy, "docs", "factory")))

    def test_snapshot_of_a_records_file_can_be_diffed(self):
        self.write("docs/factory/spec.md", "one\n")
        self.record("snapshot", "Spec-r1", "docs/factory/spec.md", "--repo", self.repo)
        self.write("docs/factory/spec.md", "two\n")
        self.record("diff", "Spec-r1", "--repo", self.repo)
        self.assertIn("+two", self.read("snapshots/Spec-r1.diff"))

    def test_snapshot_never_replaces_a_baseline(self):
        self.write("a.py", "first\n")
        self.record("snapshot", "U1-r1", "a.py", "--repo", self.repo)
        self.write("a.py", "second\n")
        self.record("snapshot", "U1-r1", "a.py", "--repo", self.repo, code=1)
        self.assertEqual(self.read("snapshots/U1-r1/a.py"), "first\n")

    def test_snapshot_refuses_paths_outside_the_project(self):
        self.record("snapshot", "U1-r1", "../other", "--repo", self.repo, code=1)
        self.record("snapshot", "../U1", "a.py", "--repo", self.repo, code=1)

    def test_diff_of_unknown_snapshot_fails(self):
        self.record("diff", "nope", "--repo", self.repo, code=1)

    def test_graph_marks_nodes_and_edges_for_hover_highlighting(self):
        self.record("unit", "U1", "--name", "a")
        self.record("unit", "U2", "--name", "b", "--deps", "U1")
        dashboard = self.read("dashboard.html")
        self.assertIn('data-id="U2"', dashboard)
        self.assertIn('data-from="U1" data-to="U2"', dashboard)
        self.assertIn("mouseover", dashboard)

    def test_graph_keeps_its_scroll_position_across_reloads(self):
        self.record("unit", "U1", "--name", "a")
        dashboard = self.read("dashboard.html")
        self.assertIn('sessionStorage.setItem("graphScroll"', dashboard)
        self.assertIn('sessionStorage.getItem("graphScroll")', dashboard)

    def test_tooltip_shows_stage_running_agents_tests_and_findings(self):
        self.record("unit", "U1", "--name", "Parser", "--stage", "Implement", "--round", "2", "--tests", "12", "1")
        self.record("start", "U1 implementer", "--model", "sonnet", "--task", "build")
        self.record("finding", "--unit", "U1", "--critic", "code-api", "--text", "bad name")
        self.assertEqual(
            self.tooltip("U1"),
            "U1 Parser\nImplement \u00b7 round 2\nRunning: U1 implementer\nTests: 12 pass, 1 fail \u00b7 1 open finding",
        )

    def test_running_step_is_not_labelled_critique(self):
        self.record("step", "before", "spec", "--status", "running")
        self.assertTrue(self.tooltip("spec").startswith("spec\nRunning"))
        self.assertNotIn("Critique", self.tooltip("spec"))

    def test_node_detail_holds_only_that_nodes_records(self):
        self.record("unit", "U1", "--name", "a")
        self.record("unit", "U10", "--name", "b", "--deps", "U1")
        self.record("start", "U1 tester", "--model", "sonnet", "--task", "tests")
        self.record("start", "U10 tester", "--model", "opus", "--task", "tests")
        self.record("finding", "--unit", "U10", "--critic", "code-api", "--text", "bad name")
        first, second = self.detail("U1"), self.detail("U10")
        self.assertIn("<td>U1 tester</td>", first)
        self.assertNotIn("U10 tester", first)
        self.assertNotIn("bad name", first)
        self.assertNotIn("Started U10", first)
        self.assertIn("bad name", second)
        self.assertIn("Started U10", second)
        self.assertIn("<dt>Depends on</dt><dd>U1</dd>", second)

    def test_unmatched_agents_and_findings_stay_visible(self):
        self.assertNotIn("Other agents", self.read("dashboard.html"))
        self.record("start", "researcher", "--model", "haiku", "--task", "notes")
        self.record("finding", "--unit", "cleanup", "--critic", "code-api", "--text", "stray")
        dashboard = self.read("dashboard.html")
        self.assertIn("Other agents", dashboard)
        self.assertIn("<td>researcher</td>", dashboard)
        self.assertIn("stray", dashboard)

    def test_pane_opens_on_click_and_is_remembered(self):
        self.record("unit", "U1", "--name", "a")
        dashboard = self.read("dashboard.html")
        self.assertIn('<aside id="pane" class="card" hidden>', dashboard)
        self.assertIn('sessionStorage.setItem("node"', dashboard)
        self.assertNotIn("<h2>Build units</h2>", dashboard)

    def test_stage_agents_show_under_their_stage(self):
        stages = {
            "Spec": ("product-manager", "spec-user"),
            "Design": ("system-designer", "design-api"),
            "UI design": ("ui-designer", "ui-usability"),
            "Plan": ("planner", "plan-coverage"),
        }
        for stage, agents in stages.items():
            self.record("step", "before", stage, "--status", "done")
            for agent in agents:
                self.legacy_agent(agent, "opus")
        for stage, agents in stages.items():
            for agent in agents:
                self.assertIn(f"<td>{agent}</td>", self.detail(stage))
        self.assertNotIn("Other agents", self.read("dashboard.html"))

    def test_agents_named_role_then_unit_show_under_that_unit(self):
        self.record("unit", "S1", "--name", "a")
        self.record("unit", "S10", "--name", "b")
        for agent in ("implementer-S1", "code-security-S1-fix", "tester-S10"):
            self.legacy_agent(agent)
        self.assertIn("<td>implementer-S1</td>", self.detail("S1"))
        self.assertIn("<td>code-security-S1-fix</td>", self.detail("S1"))
        self.assertNotIn("tester-S10", self.detail("S1"))
        self.assertIn("<td>tester-S10</td>", self.detail("S10"))

    def test_clerk_is_not_listed(self):
        self.record("start", "clerk", "--model", "haiku", "--task", "notes")
        self.assertNotIn("Other agents", self.read("dashboard.html"))

    def test_pane_overlays_the_page_and_keeps_its_scroll(self):
        dashboard = self.read("dashboard.html")
        self.assertIn("#pane { position: fixed;", dashboard)
        self.assertIn('sessionStorage.setItem("paneScroll"', dashboard)

    def test_a_reader_never_sees_a_half_written_dashboard(self):
        before = self.read("dashboard.html")
        with open(os.path.join(self.records, "dashboard.html")) as open_page:
            self.record("unit", "U1", "--name", "a")
            self.assertEqual(open_page.read(), before)
        self.assertIn("U1", self.read("dashboard.html"))

    def test_pane_has_a_resize_grip_and_remembers_its_width(self):
        dashboard = self.read("dashboard.html")
        self.assertIn('<div id="grip" role="separator"', dashboard)
        self.assertIn('sessionStorage.setItem("paneWidth"', dashboard)

    def test_start_refuses_a_name_that_is_not_target_then_role(self):
        self.record("unit", "U1", "--name", "a")
        for name in ("tester", "implementer-U1", "U2 tester", "U1"):
            self.record("start", name, "--model", "sonnet", "--task", "t", code=1)
        for name in ("U1 tester", "Spec spec-user", "UI design ui-designer", "Final holistic", "clerk", "researcher", "lead"):
            self.record("start", name, "--model", "sonnet", "--task", "t")

    def test_start_requires_a_model_and_task(self):
        self.record("unit", "U1", "--name", "a")
        self.record("start", "U1 tester", "--model", "sonnet", code=1)
        self.record("start", "U1 tester", "--model", "", "--task", "t", code=1)

    def test_next_lists_units_whose_deps_are_done_and_files_are_free(self):
        self.record("unit", "U1", "--name", "a", "--files", "a.py", "--stage", "Done")
        self.record("unit", "U2", "--name", "b", "--files", "b.py", "--stage", "Implement")
        self.record("unit", "U3", "--name", "c", "--files", "b.py,c.py", "--deps", "U1")
        self.record("unit", "U4", "--name", "d", "--files", "d.py", "--deps", "U1")
        self.record("unit", "U5", "--name", "e", "--files", "d.py")
        self.record("unit", "U6", "--name", "f", "--files", "f.py", "--deps", "U2")
        self.assertEqual(self.record("next", "--cap", "3").split("\n")[:-1], ["start U4"])

    def test_next_stays_under_the_cap(self):
        for number in (1, 2, 3):
            self.record("unit", f"U{number}", "--name", "a", "--files", f"{number}.py")
        self.assertEqual(self.record("next", "--cap", "2"), "start U1\nstart U2\n")

    def test_next_says_to_park_after_two_rounds_of_wanted_changes(self):
        self.record("unit", "U1", "--name", "a", "--stage", "Critique")
        self.record("verdict", "--unit", "U1", "--critic", "code-api", "--round", "1", "--changes", "0", "1")
        self.assertNotIn("park", self.record("next", "--cap", "3"))
        self.record("verdict", "--unit", "U1", "--critic", "code-api", "--round", "2", "--changes", "0", "1")
        self.assertIn("park U1", self.record("next", "--cap", "3"))
        self.record("step", "before", "Spec", "--status", "running")
        self.record("verdict", "--stage", "Spec", "--critic", "spec-user", "--round", "2", "--changes", "1", "0")
        self.assertIn("park Spec", self.record("next", "--cap", "3"))


if __name__ == "__main__":
    unittest.main()
