import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import skill

spec = importlib.util.spec_from_file_location("concept_check", skill("website-samples") / "scripts/check_concepts.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class ConceptCountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name) / "concepts"
        self.folder.mkdir()
        self.styles = [{key: f"Plan {number}: {key}" for key in check.FIELDS} for number in (1, 2)]
        for number, item in enumerate(self.styles, 1):
            item.update(id=number, slug=f"0{number}-style", status="picked", status_note="Owner, strategy page, 2026-01-15")
        self.write(self.styles)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, data):
        (self.folder / "styles.json").write_text(json.dumps(data))

    def test_two_plans_pass_and_extra_styles_need_a_status(self):
        self.assertIn("passed", check.check(self.folder))
        third = dict(self.styles[0], id=3, slug="03-extra", composition="other")
        third.pop("status"), third.pop("status_note")
        self.write(self.styles + [third])
        with self.assertRaises(ValueError):
            check.check(self.folder)  # nobody asked for it
        third.update(status="added", status_note="Owner, in the hub: a darker variation")
        self.write(self.styles + [third])
        self.assertIn("3-concept", check.check(self.folder))
        self.write(self.styles + [dict(third, id=4)])
        with self.assertRaises(ValueError):
            check.check(self.folder)  # numbering must continue 03, 04, ...

    def test_picks_set_the_count(self):
        picks = [dict(d) for d in self.styles]
        self.write(picks[:1])
        self.assertIn("1-concept", check.check(self.folder))
        three = picks + [dict(picks[0], id=3, slug="03-third", composition="other")]
        self.write(three)
        self.assertIn("3-concept", check.check(self.folder))
        unpicked = dict(picks[0], id=4, slug="04-unpicked", composition="another")
        del unpicked["status"]
        self.write(three + [unpicked])
        with self.assertRaises(ValueError):
            check.check(self.folder)  # never picked
        self.write([picks[0], dict(picks[0], id=2, slug="02-same")])
        with self.assertRaises(ValueError):
            check.check(self.folder)  # same composition and signature moment

    def test_dropped_styles_stay_on_record_but_are_not_built_or_compared(self):
        dropped = dict(self.styles[0], id=3, slug="03-gone", status="dropped", status_note="Owner, chat, 2026-01-20")
        self.write(self.styles + [dropped])  # same composition as 01, but dropped
        self.assertIn("2-concept", check.check(self.folder))
        for item in self.styles:
            p = self.folder / item["slug"]
            p.mkdir()
            (p / "index.html").write_text("<!doctype html><title>Concept</title>")
        (self.folder.parent / check.LAUNCHER).write_text("#!/bin/sh")
        check.check(self.folder, built=True)  # no page needed for the dropped style
        self.write(self.styles + [dict(dropped, status="removed")])
        with self.assertRaises(ValueError):
            check.check(self.folder)
        self.write([dict(d, status="dropped") for d in self.styles])
        with self.assertRaises(ValueError):
            check.check(self.folder)  # nothing left to build

    def test_build_check_requires_both_pages_and_rejects_third(self):
        with self.assertRaises(ValueError):
            check.check(self.folder, built=True)
        for item in self.styles:
            p = self.folder / item["slug"]
            p.mkdir()
            (p / "index.html").write_text("<!doctype html><title>Concept</title>")
        with self.assertRaises(ValueError):
            check.check(self.folder, built=True)  # no review hub launcher yet
        (self.folder.parent / check.LAUNCHER).write_text("#!/bin/sh")
        check.check(self.folder, built=True)
        extra = self.folder / "03-extra"
        extra.mkdir()
        (extra / "index.html").write_text("Extra concept")
        with self.assertRaises(ValueError):
            check.check(self.folder, built=True)

    def test_built_pages_must_not_load_from_outside_the_project(self):
        (self.folder.parent / check.LAUNCHER).write_text("#!/bin/sh")
        local = ('<!doctype html><title>Concept</title><link rel="stylesheet" href="../../assets/vendor/lenis.css">'
                 '<a href="https://www.linkedin.com/company/example">LinkedIn</a><script src="../../assets/vendor/gsap.min.js"></script>'
                 '<style>@font-face{src:url(../../assets/fonts/a.woff2)}</style>')
        for item in self.styles:
            p = self.folder / item["slug"]
            p.mkdir()
            (p / "index.html").write_text(local)
        check.check(self.folder, built=True)
        for remote in ('<link href="https://fonts.googleapis.com/css2?family=Inter" rel="stylesheet">',
                       '<script src="//cdn.jsdelivr.net/npm/gsap"></script>',
                       '<img srcset="a.jpg 1x, https://example.com/b.jpg 2x">',
                       '<style>@import "https://example.com/a.css";</style>',
                       '<div style="background:url(https://example.com/a.png)"></div>'):
            (self.folder / "01-style/index.html").write_text(local + remote)
            with self.assertRaises(ValueError, msg=remote):
                check.check(self.folder, built=True)

    def test_unsafe_slug_fails_before_build_path_checks(self):
        self.styles[0]["slug"] = "../outside"
        self.write(self.styles)
        with self.assertRaises(ValueError):
            check.check(self.folder)
