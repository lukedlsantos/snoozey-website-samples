#!/usr/bin/env python3
"""Review hub: a local page that shows a project's design concepts side by side and keeps the owner's choices.

  review_hub.py init --project DIR --name "Client" --website https://example.com
  review_hub.py launcher --project DIR           write "Review hub.command" (double-click to open the hub)
  review_hub.py snap-site --project DIR    screenshot the client's current site for the hub
  review_hub.py serve --project DIR [--port N] [--no-open]
  review_hub.py status --project DIR [--json]    the pick, notes, open tweaks and open design requests
  review_hub.py close-tweak --project DIR --number N [--reopen]
  review_hub.py settle-wish --project DIR --number N --design 03-slug   (or --dropped, or --reopen)

A project folder holds project.json, concepts/styles.json and one concepts/<slug>/index.html per design.
Choices live in concepts/review-state.json. The server listens on 127.0.0.1 only and serves nothing outside
concepts/<slug>/ and assets/. Standard library only (Python 3.9+).
"""
import argparse
import contextlib
import datetime
import http.server
import json
import mimetypes
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

try:
    import fcntl
except ImportError:  # not on Windows; the in-process lock still covers one server
    fcntl = None

HERE = Path(__file__).resolve().parent
PAGE_FILE = HERE.parent / "assets" / "review_hub.html"
FONT_FOLDER = HERE.parent / "assets" / "fonts"

LAUNCHER_NAME = "Review hub.command"
LAUNCHER_MARK = "# review-hub launcher, written by review_hub.py"
STATE_NAME = "review-state.json"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![0-9a-zA-Z])")
VIEWS = {"desktop": [1440, 900], "phone": [390, 844]}
SHOT_SIZES = {"desktop": (1440, 2000), "phone": (390, 1800)}
PHONE_AGENT = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
               "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
PORTS_TO_TRY = range(8750, 8771)
MAX_BODY = 64 * 1024
MAX_TEXT = 4000

_process_lock = threading.RLock()

for _ext, _type in ((".woff2", "font/woff2"), (".mjs", "text/javascript"), (".js", "text/javascript"),
                    (".webp", "image/webp"), (".avif", "image/avif"), (".svg", "image/svg+xml"),
                    (".glb", "model/gltf-binary"), (".wasm", "application/wasm"), (".mp4", "video/mp4"),
                    (".webm", "video/webm"), (".json", "application/json")):
    mimetypes.add_type(_type, _ext)


class ReviewError(Exception):
    """A problem the owner can fix; the message is shown as written."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def now():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def one_line(text, limit=1000):
    return " ".join(str(text or "").split())[:limit]


def flatten(value):
    """Turn a JSON value of any shape into plain text."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        return "; ".join(filter(None, (flatten(v) for v in value)))
    if isinstance(value, dict):
        return "; ".join(f"{k}: {flatten(v)}" for k, v in value.items())
    return "" if value is None else str(value)


def load_doc(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise ReviewError(f"{path.name} cannot be read as JSON ({exc}).")


def save_doc(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


# ---------------------------------------------------------------- project and its saved choices

class Project:
    def __init__(self, folder):
        self.root = Path(folder).expanduser().resolve()
        self.concepts = self.root / "concepts"
        self.state_path = self.concepts / STATE_NAME
        self.lock_path = self.concepts / ".review-state.lock"
        self.shots = self.root / "review" / "current-site"

    # -- reading

    def info(self):
        data = load_doc(self.root / "project.json")
        if not isinstance(data, dict):
            raise ReviewError(f"No project.json in {self.root}. Start one with: review_hub.py init --project . --name ... --website ...")
        return {"name": one_line(data.get("name"), 200) or self.root.name,
                "website": one_line(data.get("website"), 500)}

    def designs(self):
        """The styles listed in styles.json (dropped ones left out), with what the page needs to show them."""
        data = load_doc(self.concepts / "styles.json")
        if data is None:
            return []
        if not isinstance(data, list):
            raise ReviewError("concepts/styles.json must be an array of styles.")
        found = []
        for item in data:
            slug = item.get("slug") if isinstance(item, dict) else None
            if not isinstance(slug, str) or not SLUG.fullmatch(slug) or item.get("status") == "dropped":
                continue
            swatches = []
            for code in HEX.findall(flatten(item.get("palette"))):
                if code.lower() not in swatches:
                    swatches.append(code.lower())
            found.append({
                "slug": slug,
                "number": item.get("id"),
                "name": flatten(item.get("name")) or slug,
                "premise": flatten(item.get("premise")),
                "moment": flatten(item.get("signature_moment")),
                "typography": flatten(item.get("typography")),
                "composition": flatten(item.get("composition")),
                "swatches": swatches[:8],
                "status": flatten(item.get("status")),
                "origin": flatten(item.get("status_note")),
                "ready": (self.concepts / slug / "index.html").is_file(),
            })
        return found

    def current_site(self):
        meta = load_doc(self.shots / "site-shots.json")
        meta = meta if isinstance(meta, dict) else {}
        out = {"url": meta.get("url", ""), "at": meta.get("at", ""), "images": {}}
        for name in VIEWS:
            path = self.shots / f"{name}.png"
            if path.is_file():
                out["images"][name] = f"/current/{name}.png?v={int(path.stat().st_mtime)}"
        return out

    def ledger(self):
        data = load_doc(self.state_path) or {}
        if not isinstance(data, dict):
            raise ReviewError(f"concepts/{STATE_NAME} is not a JSON object. Fix it or delete it.")
        data.setdefault("choice", None)
        for key, empty in (("remarks", {}), ("tweaks", []), ("wishes", [])):
            if not isinstance(data.get(key), type(empty)):
                data[key] = empty
        return data

    def overview(self):
        problem = ""
        try:
            designs = self.designs()
        except ReviewError as exc:
            designs, problem = [], str(exc)
        return {"project": self.info(), "views": VIEWS, "designs": designs, "problem": problem,
                "current": self.current_site(), "ledger": self.ledger()}

    # -- saving (every save reads, edits and writes under one lock)

    @contextlib.contextmanager
    def _editing(self):
        with _process_lock:
            self.concepts.mkdir(parents=True, exist_ok=True)
            handle = open(self.lock_path, "a") if fcntl else None
            try:
                if handle:
                    fcntl.flock(handle, fcntl.LOCK_EX)
                ledger = self.ledger()
                yield ledger
                save_doc(self.state_path, ledger)
            finally:
                if handle:
                    handle.close()

    def _known(self, slug):
        if slug not in {d["slug"] for d in self.designs()}:
            raise ReviewError(f"There is no design called {slug!r} in styles.json.", 404)
        return slug

    def choose(self, slug):
        with self._editing() as ledger:
            ledger["choice"] = self._known(slug) if slug else None

    def remark(self, slug, text):
        text = str(text or "").replace("\r\n", "\n").strip()[:MAX_TEXT]
        with self._editing() as ledger:
            self._known(slug)
            if text:
                ledger["remarks"][slug] = text
            else:
                ledger["remarks"].pop(slug, None)

    def ask_tweak(self, slug, text, author=""):
        text = one_line(text)
        if not text:
            raise ReviewError("Write what to tweak first.")
        with self._editing() as ledger:
            self._known(slug)
            entry = {"number": 1 + max([c.get("number", 0) for c in ledger["tweaks"]] or [0]),
                     "design": slug, "text": text, "author": one_line(author, 80),
                     "state": "open", "opened": now(), "closed": ""}
            ledger["tweaks"].append(entry)
            return entry

    def set_tweak(self, number, state):
        if state not in ("open", "closed"):
            raise ReviewError("A tweak is either open or closed.")
        with self._editing() as ledger:
            entry = self._numbered(ledger["tweaks"], number, "tweak")
            entry["state"] = state
            entry["closed"] = now() if state == "closed" else ""
            return entry

    def ask_design(self, text, basis="", author=""):
        text = one_line(text)
        if not text:
            raise ReviewError("Describe the design you would like first.")
        with self._editing() as ledger:
            if basis:
                self._known(basis)
            entry = {"number": 1 + max([w.get("number", 0) for w in ledger["wishes"]] or [0]),
                     "text": text, "basis": basis or "", "author": one_line(author, 80),
                     "state": "open", "design": "", "opened": now(), "settled": ""}
            ledger["wishes"].append(entry)
            return entry

    def set_wish(self, number, state, design=""):
        if state not in ("open", "built", "dropped"):
            raise ReviewError("A design request is open, built or dropped.")
        with self._editing() as ledger:
            entry = self._numbered(ledger["wishes"], number, "design request")
            if state == "built":
                if not design:
                    raise ReviewError("Say which design was built from this request.")
                self._known(design)
            entry["state"] = state
            entry["design"] = design if state == "built" else ""
            entry["settled"] = "" if state == "open" else now()
            return entry

    @staticmethod
    def _numbered(entries, number, label):
        for entry in entries:
            if entry.get("number") == number:
                return entry
        raise ReviewError(f"There is no {label} number {number}.", 404)


# ---------------------------------------------------------------- the web server

def locate(project, urlpath):
    """Map a URL path to a file inside concepts/<slug>/ or assets/. Returns (file, wants_slash) or (None, False)."""
    raw = urllib.parse.unquote(urllib.parse.urlsplit(urlpath).path)
    if "\x00" in raw or "\\" in raw:
        return None, False
    parts = [p for p in raw.split("/") if p]
    if any(p.startswith(".") for p in parts) or not parts:
        return None, False
    if parts[0] == "assets":
        base, rest = project.root / "assets", parts[1:]
    elif parts[0] == "concepts" and len(parts) >= 2 and SLUG.fullmatch(parts[1]):
        base, rest = project.concepts / parts[1], parts[2:]
    else:
        return None, False
    target = base.joinpath(*rest)
    try:
        target.resolve().relative_to(base.resolve())
    except (ValueError, OSError):
        return None, False
    if target.is_dir():
        return (target / "index.html", not raw.endswith("/")) if (target / "index.html").is_file() else (None, False)
    return (target, False) if target.is_file() else (None, False)


def parse_range(header, size):
    """One byte range as (start, end) inclusive, None when absent, or False when it cannot be satisfied."""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", (header or "").strip())
    if not m or not (m.group(1) or m.group(2)):
        return None
    if m.group(1):
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else size - 1
    else:
        start, end = max(0, size - int(m.group(2))), size - 1
    end = min(end, size - 1)
    return (start, end) if start <= end and start < size else False


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "ReviewHub"
    project = None  # set on the subclass made by make_server

    def log_message(self, *args):
        pass

    # -- plumbing

    def _port(self):
        return self.server.server_address[1]

    def _reply(self, status, body=b"", ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _problem(self, status, message):
        self._reply(status, {"problem": message})

    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in (f"127.0.0.1:{self._port()}", f"localhost:{self._port()}")

    # -- GET and HEAD

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._problem(403, "This hub only answers on its own local address.")
        path = urllib.parse.urlsplit(self.path).path
        try:
            if path in ("/", "/index.html"):
                return self._reply(200, PAGE_FILE.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/ping":
                return self._reply(200, {"hub": str(self.project.root)})
            if path == "/api/overview":
                return self._reply(200, self.project.overview())
            m = re.fullmatch(r"/fonts/([A-Za-z0-9._-]+)", path)
            if m and (FONT_FOLDER / m.group(1)).is_file():
                return self._send_file(FONT_FOLDER / m.group(1))
            m = re.fullmatch(r"/current/(desktop|phone)\.png", path)
            if m:
                shot = self.project.shots / f"{m.group(1)}.png"
                return self._send_file(shot) if shot.is_file() else self._problem(404, "No screenshot yet.")
            target, slash = locate(self.project, self.path)
            if target is None:
                return self._problem(404, "Nothing is served at this address.")
            if slash:
                return self._reply(301, b"", "text/plain", {"Location": path + "/"})
            return self._send_file(target)
        except ReviewError as exc:
            return self._problem(exc.status, str(exc))

    def _send_file(self, path):
        size = path.stat().st_size
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "image/svg+xml", "application/javascript"):
            ctype += "; charset=utf-8"
        span = parse_range(self.headers.get("Range"), size)
        if span is False:
            return self._reply(416, b"", "text/plain", {"Content-Range": f"bytes */{size}"})
        start, end = span if span else (0, size - 1)
        self.send_response(206 if span else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1 if size else 0))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if span:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if self.command == "HEAD" or not size:
            return
        try:
            with open(path, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # -- POST: every route answers with the fresh overview

    def do_POST(self):
        if not self._host_ok():
            return self._problem(403, "This hub only answers on its own local address.")
        origin = self.headers.get("Origin")
        if origin and origin not in (f"http://127.0.0.1:{self._port()}", f"http://localhost:{self._port()}"):
            return self._problem(403, "Requests from other sites are refused.")
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            return self._problem(415, "Send JSON with Content-Type: application/json.")
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            return self._problem(413, "That request is too large.")
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self._problem(400, "The request body is not a JSON object.")
        route = urllib.parse.urlsplit(self.path).path
        p = self.project
        try:
            if route == "/api/choice":
                p.choose(body.get("design"))
            elif route == "/api/remark":
                p.remark(str(body.get("design") or ""), body.get("text"))
            elif route == "/api/tweak":
                p.ask_tweak(str(body.get("design") or ""), body.get("text"), body.get("author"))
            elif route == "/api/wish":
                p.ask_design(body.get("text"), str(body.get("basis") or ""), body.get("author"))
            else:
                m = re.fullmatch(r"/api/(tweak|wish)/(\d+)", route)
                if not m:
                    return self._problem(404, "Nothing is served at this address.")
                number, state = int(m.group(2)), body.get("state")
                if m.group(1) == "tweak":
                    p.set_tweak(number, state)
                elif state in ("open", "dropped"):  # only the lead marks a design built, from the command line
                    p.set_wish(number, state)
                else:
                    return self._problem(400, "From the page a design request can only be dropped or reopened.")
            return self._reply(200, p.overview())
        except ReviewError as exc:
            return self._problem(exc.status, str(exc))


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True


def make_server(project, port=0):
    """Bind 127.0.0.1. A port of 0 takes the first free port in 8750-8770, then any free port."""
    handler = type("ProjectHandler", (Handler,), {"project": project})
    candidates = [port] if port else [*PORTS_TO_TRY, 0]
    for number in candidates:
        try:
            return Server(("127.0.0.1", number), handler)
        except OSError as exc:
            if port:
                raise ReviewError(f"Port {port} is not available ({exc.strerror}).")
    raise ReviewError("Could not find a free port on this computer.")


def running_elsewhere(project):
    """The URL of a hub already serving this project, if there is one."""
    try:
        info = load_doc(project.root / "review" / ".running.json")
    except ReviewError:
        return None
    if not isinstance(info, dict) or not isinstance(info.get("port"), int):
        return None
    url = f"http://127.0.0.1:{info['port']}"
    try:
        with urllib.request.urlopen(url + "/api/ping", timeout=1.5) as reply:
            if json.load(reply).get("hub") == str(project.root):
                return url + "/"
    except (OSError, ValueError):
        pass
    return None


def run_hub(project, port=0, open_browser=True):
    project.info()  # fail early with a useful message when project.json is missing
    existing = running_elsewhere(project)
    if existing:
        print(f"The review hub is already running: {existing}")
        if open_browser:
            webbrowser.open(existing)
        return 0
    server = make_server(project, port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    marker = project.root / "review" / ".running.json"
    save_doc(marker, {"pid": os.getpid(), "port": server.server_address[1]})
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(f"Review hub for {project.info()['name']}: {url}\nPress Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        with contextlib.suppress(OSError):
            marker.unlink()
    return 0


# ---------------------------------------------------------------- command line helpers

def locate_browser():
    options = [os.environ.get("CHROME_PATH", ""),
               "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
               "/Applications/Chromium.app/Contents/MacOS/Chromium",
               "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium",
               "/usr/bin/chromium-browser", "/snap/bin/chromium",
               shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or ""]
    for option in options:
        if option and Path(option).exists():
            return option
    raise ReviewError("Chrome or Chromium was not found. Install it, or set CHROME_PATH to its executable.")


def snap_site(project):
    url = project.info()["website"]
    if not re.match(r"https?://", url or ""):
        raise ReviewError("project.json needs a website starting with http:// or https:// to capture.")
    chrome = locate_browser()
    project.shots.mkdir(parents=True, exist_ok=True)
    done = []
    for name, (width, height) in SHOT_SIZES.items():
        with tempfile.TemporaryDirectory(prefix="review-hub-") as scratch:
            out = Path(scratch) / "shot.png"
            cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                   "--no-default-browser-check", "--disable-extensions", f"--user-data-dir={scratch}/profile",
                   "--force-device-scale-factor=1", f"--window-size={width},{height}",
                   "--virtual-time-budget=8000", f"--screenshot={out}"]
            if name == "phone":
                cmd.append(f"--user-agent={PHONE_AGENT}")
            try:
                subprocess.run(cmd + [url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
            except subprocess.TimeoutExpired:
                raise ReviewError(f"Chrome took too long to load {url}.")
            if not out.is_file() or out.stat().st_size == 0:
                raise ReviewError(f"Chrome could not take the {name} screenshot of {url}.")
            shutil.move(str(out), str(project.shots / f"{name}.png"))
            done.append(name)
    save_doc(project.shots / "site-shots.json", {"url": url, "at": now()})
    return done


def write_launcher(project, force=False):
    path = project.root / LAUNCHER_NAME
    if path.exists() and LAUNCHER_MARK not in path.read_text(encoding="utf-8", errors="replace") and not force:
        raise ReviewError(f"{LAUNCHER_NAME} already exists and was not written by this tool. Use --force to replace it.")
    script = Path(__file__).resolve()
    try:
        shown = '"$HOME/' + script.relative_to(Path.home()).as_posix() + '"'
    except ValueError:
        shown = '"' + script.as_posix() + '"'
    path.write_text("\n".join([
        "#!/bin/bash", LAUNCHER_MARK,
        'cd "$(dirname "$0")" || exit 1',
        f"python3 {shown} serve --project . || {{ echo; read -n 1 -s -r -p 'The hub stopped with a problem. Press any key to close.'; }}",
        ""]), encoding="utf-8")
    path.chmod(0o755)
    return path


def write_project_file(project, name, website, force=False):
    path = project.root / "project.json"
    if path.exists() and not force:
        raise ReviewError("project.json already exists. Edit it, or use --force to replace it.")
    website = one_line(website, 500)
    if website and not re.match(r"[a-z][a-z0-9+.-]*://", website, re.I):
        website = "https://" + website
    if website and not re.match(r"https?://", website, re.I):
        raise ReviewError("The website must start with http:// or https://.")
    project.root.mkdir(parents=True, exist_ok=True)
    (project.root / "concepts").mkdir(exist_ok=True)
    (project.root / "assets").mkdir(exist_ok=True)
    save_doc(path, {"name": one_line(name, 200), "website": website})
    return path


def describe_status(project):
    view = project.overview()
    ledger, designs = view["ledger"], view["designs"]
    names = {d["slug"]: d["name"] for d in designs}
    lines = [f"{view['project']['name']} ({view['project']['website'] or 'no website set'})"]
    pick = ledger["choice"]
    lines.append(f"Pick: {pick} ({names.get(pick, '?')})" if pick else "Pick: none yet")
    waiting = [d["slug"] for d in designs if not d["ready"]]
    if waiting:
        lines.append("Being built: " + ", ".join(waiting))
    if ledger["remarks"]:
        lines.append("Notes:")
        lines += [f"  {slug}: {text}" for slug, text in ledger["remarks"].items()]
    open_tweaks = [c for c in ledger["tweaks"] if c.get("state") == "open"]
    lines.append("Open tweaks:" if open_tweaks else "Open tweaks: none")
    for c in open_tweaks:
        lines.append(f"  #{c['number']} [{c['design']}] {c['text']}" + (f" (from {c['author']})" if c.get("author") else ""))
    open_wishes = [w for w in ledger["wishes"] if w.get("state") == "open"]
    lines.append("Open design requests:" if open_wishes else "Open design requests: none")
    for w in open_wishes:
        start = f" starting from {w['basis']}" if w.get("basis") else ""
        lines.append(f"  #{w['number']}{start}: {w['text']}" + (f" (from {w['author']})" if w.get("author") else ""))
    return "\n".join(lines), view


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, **kw):
        p = sub.add_parser(name, **kw)
        p.add_argument("--project", default=".", help="the project folder (default: here)")
        return p

    p = command("init")
    p.add_argument("--name", required=True)
    p.add_argument("--website", default="")
    p.add_argument("--force", action="store_true")
    p = command("launcher")
    p.add_argument("--force", action="store_true")
    command("snap-site")
    p = command("serve")
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-open", action="store_true")
    p = command("status")
    p.add_argument("--json", action="store_true")
    p = command("close-tweak")
    p.add_argument("--number", type=int, required=True)
    p.add_argument("--reopen", action="store_true")
    p = command("settle-wish")
    p.add_argument("--number", type=int, required=True)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--design", help="the slug of the design that was built from this request")
    group.add_argument("--dropped", action="store_true")
    group.add_argument("--reopen", action="store_true")

    a = parser.parse_args(argv)
    project = Project(a.project)
    try:
        if a.command == "init":
            print(f"Wrote {write_project_file(project, a.name, a.website, a.force)}")
        elif a.command == "launcher":
            print(f"Wrote {write_launcher(project, a.force)}")
        elif a.command == "snap-site":
            print("Saved " + ", ".join(f"review/current-site/{n}.png" for n in snap_site(project)))
        elif a.command == "serve":
            return run_hub(project, a.port, not a.no_open)
        elif a.command == "status":
            text, view = describe_status(project)
            print(json.dumps(view, indent=2) if a.json else text)
        elif a.command == "close-tweak":
            e = project.set_tweak(a.number, "open" if a.reopen else "closed")
            print(f"Tweak #{e['number']} is {e['state']}.")
        else:
            state = "built" if a.design else "dropped" if a.dropped else "open"
            e = project.set_wish(a.number, state, a.design or "")
            print(f"Design request #{e['number']} is {e['state']}" + (f" ({e['design']})." if e["design"] else "."))
    except ReviewError as exc:
        print(f"review_hub: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
