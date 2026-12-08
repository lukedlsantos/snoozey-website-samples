#!/usr/bin/env python3
"""Check the concept contract (only styles the owner picked or asked for); browser QA and design judgment are separate."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

FIELDS = {"id", "slug", "name", "premise", "audience_fit", "reference_mechanisms", "palette",
          "typography", "composition", "imagery", "signature_moment", "motion"}
LAUNCHER = "Review hub.command"
REMOTE = re.compile(r"^\s*(?:https?:)?//", re.I)
CSS_REMOTE = re.compile(r"(?:url\(\s*['\"]?|@import\s+['\"])\s*(?:https?:)?//", re.I)
# Attributes that make the browser fetch something. Plain <a href> links may point anywhere.
LOADS = {"script": ("src",), "img": ("src", "srcset"), "source": ("src", "srcset"), "iframe": ("src",),
         "video": ("src", "poster"), "audio": ("src",), "embed": ("src",), "object": ("data",), "track": ("src",)}


class Loads(HTMLParser):
    """Collect everything a concept page would fetch from outside the project."""

    def __init__(self):
        super().__init__()
        self.remote, self.in_style = [], False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        names = LOADS.get(tag, ())
        if tag == "link" and not {"canonical", "alternate"} & set((attrs.get("rel") or "").lower().split()):
            names = ("href",)
        for name in names:
            value = attrs.get(name) or ""
            if any(REMOTE.match(part) for part in value.split(",")):
                self.remote.append(f"<{tag} {name}={value.strip()[:80]}>")
        if CSS_REMOTE.search(attrs.get("style") or ""):
            self.remote.append(f"<{tag} style> url()")
        self.in_style = tag == "style"

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style and CSS_REMOTE.search(data):
            self.remote.append("<style> url() or @import")


STATUSES = {"picked", "added", "dropped"}


def check(folder, built=False):
    try:
        data = json.loads((folder / "styles.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read styles.json: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise ValueError("styles.json must be an array of the styles the owner picked")
    slugs = set()
    for number, style in enumerate(data, 1):
        if not isinstance(style, dict) or FIELDS - style.keys():
            raise ValueError(f"Style {number} needs fields: {', '.join(sorted(FIELDS))}")
        slug = style["slug"]
        if style["id"] != number or not isinstance(slug, str) or not re.fullmatch(f"{number:02d}-[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Style {number} needs id {number} and a slug starting {number:02d}-")
        # Every style exists only because the owner picked it on the strategy page or asked for it later.
        if style.get("status") not in STATUSES:
            raise ValueError(f"Style {number} needs a \"status\" of picked, added or dropped")
        note = style.get("status_note")
        if not (isinstance(note, str) and note.strip()):
            raise ValueError(f"Style {number} needs a \"status_note\" saying who picked, dropped or asked for it, where and when")
        if any(style[key] in (None, "", []) for key in FIELDS):
            raise ValueError(f"Style {number} has an empty planning field")
        slugs.add(slug)
    active = [s for s in data if s["status"] != "dropped"]
    if not active:
        raise ValueError("Every style in styles.json is dropped; at least one must be picked or added")
    if built:
        for style in active:
            page = folder / style["slug"] / "index.html"
            if not page.is_file() or not page.read_text(encoding="utf-8").strip():
                raise ValueError(f"Missing built page: {page}")
            parser = Loads()
            parser.feed(page.read_text(encoding="utf-8"))
            if parser.remote:
                raise ValueError(f"{page} loads from outside the project, which breaks the hub and offline showing: "
                                 + "; ".join(parser.remote[:5]))
    for i, a in enumerate(active):
        for b in active[i + 1:]:
            if a["composition"] == b["composition"] and a["signature_moment"] == b["signature_moment"]:
                raise ValueError(f"Differentiate {a['slug']} and {b['slug']} in composition or signature moment; human review still checks visual variety")
    if built:
        if not (folder.parent / LAUNCHER).is_file():
            raise ValueError(f"Missing {LAUNCHER} in the project; run review_hub.py launcher --project <project>")
        extra = [p.parent.name for p in folder.glob("*/index.html") if p.parent.name not in slugs]
        if extra:
            raise ValueError(f"Extra built concepts found: {', '.join(extra)}")
    return f"{len(active)}-concept structure passed; browser checks and visual review remain separate."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--built", action="store_true")
    args = parser.parse_args()
    try:
        print(check(args.dir, args.built))
        return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
