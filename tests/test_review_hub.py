import importlib.util
import json
from pathlib import Path
import re
import socket
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import skill

SKILL = skill("website-samples")
spec = importlib.util.spec_from_file_location("review_hub", SKILL / "scripts/review_hub.py")
rh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rh)


def make_project(root):
    (root / "project.json").write_text(json.dumps({"name": "Acme", "website": "https://example.com"}))
    (root / "concepts").mkdir()
    (root / "assets/fonts").mkdir(parents=True)
    (root / "assets/fonts/a.woff2").write_bytes(b"0123456789")
    (root / "BRIEF.md").write_text("Private brief")
    (root / ".env").write_text("SECRET=1")
    designs = []
    for n, slug in ((1, "01-calm"), (2, "02-bold")):
        designs.append({"id": n, "slug": slug, "status": "picked", "status_note": "Owner, strategy page, 2026-01-15", "name": slug.title(), "premise": "p", "palette": "ink #112233 and #AABBCC",
                        "signature_moment": "m", "audience_fit": "private reasoning"})
        (root / "concepts" / slug).mkdir()
        (root / "concepts" / slug / "index.html").write_text(f"<title>{slug}</title>")
    (root / "concepts/styles.json").write_text(json.dumps(designs))


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        make_project(self.root)
        self.project = rh.Project(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_one_choice_at_a_time_and_it_can_be_cleared(self):
        self.project.choose("01-calm")
        self.project.choose("02-bold")
        self.assertEqual(self.project.ledger()["choice"], "02-bold")
        self.project.choose(None)
        self.assertIsNone(self.project.ledger()["choice"])
        with self.assertRaises(rh.ReviewError):
            self.project.choose("03-ghost")

    def test_remarks_and_tweaks_are_saved_on_disk(self):
        self.project.remark("01-calm", "Lovely hero")
        self.project.ask_tweak("01-calm", "  Swap the   photo ", "Sam")
        self.project.ask_tweak("02-bold", "Darker footer")
        self.project.set_tweak(1, "closed")
        saved = json.loads((self.root / "concepts/review-state.json").read_text())
        self.assertEqual(saved["remarks"], {"01-calm": "Lovely hero"})
        self.assertEqual([(c["number"], c["text"], c["state"]) for c in saved["tweaks"]],
                         [(1, "Swap the photo", "closed"), (2, "Darker footer", "open")])
        self.project.set_tweak(1, "open")
        self.assertEqual(self.project.ledger()["tweaks"][0]["closed"], "")
        self.project.remark("01-calm", "   ")  # an empty note removes it
        self.assertEqual(self.project.ledger()["remarks"], {})
        for bad in (lambda: self.project.ask_tweak("01-calm", "   "), lambda: self.project.set_tweak(9, "closed"),
                    lambda: self.project.ask_tweak("09-ghost", "x"), lambda: self.project.set_tweak(1, "weird")):
            with self.assertRaises(rh.ReviewError):
                bad()

    def test_design_requests_are_queued_and_settled_with_a_built_design(self):
        self.project.ask_design(" Like   01 but dark ", basis="01-calm", author="Sam")
        self.project.ask_design("Something with 3D")
        for bad in (lambda: self.project.ask_design("  "), lambda: self.project.ask_design("x", basis="09-ghost")):
            with self.assertRaises(rh.ReviewError):
                bad()
        styles = json.loads((self.root / "concepts/styles.json").read_text())
        styles.append({"id": 3, "slug": "03-dark", "name": "Dark", "premise": "p", "status": "added", "status_note": "review #1"})
        (self.root / "concepts/styles.json").write_text(json.dumps(styles))
        self.assertEqual({d["slug"]: d["ready"] for d in self.project.designs()},
                         {"01-calm": True, "02-bold": True, "03-dark": False})
        self.project.set_wish(1, "built", "03-dark")
        self.project.set_wish(2, "dropped")
        wishes = self.project.ledger()["wishes"]
        self.assertEqual([(w["number"], w["state"], w["design"], w["text"]) for w in wishes],
                         [(1, "built", "03-dark", "Like 01 but dark"), (2, "dropped", "", "Something with 3D")])
        with self.assertRaises(rh.ReviewError):
            self.project.set_wish(2, "built", "04-missing")
        with self.assertRaises(rh.ReviewError):
            self.project.set_wish(2, "built")

    def test_dropped_styles_are_hidden_from_the_hub(self):
        styles = json.loads((self.root / "concepts/styles.json").read_text())
        styles[1]["status"] = "dropped"
        (self.root / "concepts/styles.json").write_text(json.dumps(styles))
        self.assertEqual([d["slug"] for d in self.project.designs()], ["01-calm"])
        with self.assertRaises(rh.ReviewError):
            self.project.choose("02-bold")

    def test_overview_keeps_internal_reasoning_out_and_reads_swatches(self):
        data = self.project.overview()
        self.assertNotIn("private reasoning", json.dumps(data))
        self.assertEqual(data["designs"][0]["swatches"], ["#112233", "#aabbcc"])

    def test_a_broken_state_file_is_reported_not_overwritten(self):
        (self.root / "concepts/review-state.json").write_text("{nope")
        with self.assertRaises(rh.ReviewError):
            self.project.choose("01-calm")
        self.assertEqual((self.root / "concepts/review-state.json").read_text(), "{nope")


class ServingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        make_project(self.root)
        self.project = rh.Project(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_only_design_folders_and_assets_are_reachable(self):
        self.assertEqual(rh.locate(self.project, "/concepts/01-calm/")[0], self.root / "concepts/01-calm/index.html")
        self.assertEqual(rh.locate(self.project, "/concepts/01-calm"), (self.root / "concepts/01-calm/index.html", True))
        self.assertEqual(rh.locate(self.project, "/assets/fonts/a.woff2")[0], self.root / "assets/fonts/a.woff2")
        for path in ("/BRIEF.md", "/project.json", "/.env", "/concepts/../BRIEF.md", "/concepts/%2e%2e/BRIEF.md",
                     "/assets/../.env", "/assets/%2e%2e/.env", "/concepts/review-state.json", "/concepts/styles.json",
                     "/concepts/01-calm/../../BRIEF.md", "/concepts/01-calm/%2e%2e/%2e%2e/BRIEF.md",
                     "/concepts//BRIEF.md", "/concepts/01-calm\\..\\..\\BRIEF.md", "/concepts/%00", "/", "/review/x"):
            self.assertIsNone(rh.locate(self.project, path)[0], path)

    def test_range_parsing(self):
        self.assertEqual(rh.parse_range("bytes=2-5", 10), (2, 5))
        self.assertEqual(rh.parse_range("bytes=4-", 10), (4, 9))
        self.assertEqual(rh.parse_range("bytes=-3", 10), (7, 9))
        self.assertEqual(rh.parse_range("bytes=2-99", 10), (2, 9))
        self.assertIsNone(rh.parse_range(None, 10))
        self.assertIs(rh.parse_range("bytes=20-30", 10), False)

    def test_launcher_is_ours_to_rewrite_but_not_anyone_elses(self):
        path = rh.write_launcher(self.project)
        text = path.read_text()
        self.assertTrue(path.stat().st_mode & 0o111)
        self.assertIn("review_hub.py", text)
        self.assertIn("serve --project .", text)
        rh.write_launcher(self.project)  # ours, so it is replaced quietly
        path.write_text("#!/bin/sh\necho custom\n")
        with self.assertRaises(rh.ReviewError):
            rh.write_launcher(self.project)
        rh.write_launcher(self.project, force=True)
        self.assertIn("serve --project .", path.read_text())

    def test_init_writes_project_file_once(self):
        fresh = rh.Project(self.root / "new")
        path = rh.write_project_file(fresh, "Riverside", "riverside.example")
        self.assertEqual(json.loads(path.read_text()), {"name": "Riverside", "website": "https://riverside.example"})
        with self.assertRaises(rh.ReviewError):
            rh.write_project_file(fresh, "Other", "")
        with self.assertRaises(rh.ReviewError):
            rh.write_project_file(fresh, "Other", "ftp://x.example", force=True)

    def test_page_has_no_unfilled_tokens_and_no_remote_loads(self):
        page = (SKILL / "assets/review_hub.html").read_text()
        self.assertNotIn("{{", page)
        self.assertIn("#7d6bea", page)
        self.assertIsNone(re.search(r"(?:src|href)=[\"']https?://", page))

    def test_server_round_trip(self):
        server = rh.make_server(self.project, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"

        def call(path, body=None, headers=None, raw=None, method=None):
            data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
            h = {"Content-Type": "application/json"} if data is not None else {}
            h.update(headers or {})
            return urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=h, method=method))

        def refused(code, *args, **kw):
            with self.assertRaises(urllib.error.HTTPError) as err:
                call(*args, **kw)
            self.assertEqual(err.exception.code, code)
            text = err.exception.read()
            return json.loads(text) if text else {}

        with call("/") as r:
            self.assertIn(b"Review hub", r.read())
        overview = json.load(call("/api/overview"))
        self.assertEqual([d["slug"] for d in overview["designs"]], ["01-calm", "02-bold"])
        self.assertEqual(overview["project"]["name"], "Acme")
        with call("/concepts/01-calm") as r:
            self.assertEqual(r.geturl(), base + "/concepts/01-calm/")
            self.assertIn(b"01-calm", r.read())
        refused(404, "/BRIEF.md")
        refused(404, "/concepts/styles.json")
        with call("/assets/fonts/a.woff2", headers={"Range": "bytes=2-4"}) as r:
            self.assertEqual((r.status, r.read(), r.headers["Content-Range"]), (206, b"234", "bytes 2-4/10"))
        refused(416, "/assets/fonts/a.woff2", headers={"Range": "bytes=50-"})

        self.assertEqual(json.load(call("/api/choice", {"design": "02-bold"}))["ledger"]["choice"], "02-bold")
        refused(404, "/api/choice", {"design": "09-ghost"})
        tweak = json.load(call("/api/tweak", {"design": "01-calm", "text": "Bigger logo", "author": "Sam"}))
        self.assertEqual(tweak["ledger"]["tweaks"][0]["state"], "open")
        self.assertEqual(json.load(call("/api/tweak/1", {"state": "closed"}))["ledger"]["tweaks"][0]["state"], "closed")
        wish = json.load(call("/api/wish", {"text": "A 3D hero"}))
        self.assertEqual(wish["ledger"]["wishes"][0]["state"], "open")
        refused(400, "/api/wish/1", {"state": "built"})  # only the command line marks a design built
        self.assertEqual(json.load(call("/api/wish/1", {"state": "dropped"}))["ledger"]["wishes"][0]["state"], "dropped")

        refused(403, "/api/tweak", {"design": "01-calm", "text": "x"}, headers={"Origin": "https://evil.example"})
        refused(403, "/api/overview", headers={"Host": "evil.example"})
        refused(415, "/api/tweak", raw=b"design=01-calm&text=x", headers={"Content-Type": "application/x-www-form-urlencoded"})
        refused(400, "/api/tweak", raw=b"[1]")

    def test_second_server_can_take_the_next_port(self):
        a = rh.make_server(self.project, 0)
        b = rh.make_server(self.project, 0)
        self.addCleanup(a.server_close)
        self.addCleanup(b.server_close)
        self.assertNotEqual(a.server_address[1], b.server_address[1])
        busy = socket.socket()
        busy.bind(("127.0.0.1", 0))
        self.addCleanup(busy.close)
        with self.assertRaises(rh.ReviewError):
            rh.make_server(self.project, busy.getsockname()[1])


if __name__ == "__main__":
    unittest.main()
