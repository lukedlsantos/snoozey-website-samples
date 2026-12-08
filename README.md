# snoozey-website-samples

A Claude Code skill that proposes five page styles for a client, builds only the ones you pick, and shows them in a local review hub you open with a double-click.

## Who it is for

Web designers, agencies and freelancers who want to show a client real options before a full build, without building five whole sites first.

## What it does

- Makes a strategy page with exactly five page styles. Each one lists its reference sites, fonts, colour scheme, what it borrows and what moves.
- Builds nothing until you pick in chat. Only the picked styles become comparable homepage concepts.
- Runs one builder per concept, then a separate reviewer, then a checklist recheck, so the pages are checked against the brief and not against the builder's own summary.
- Checks the concept folder against a written contract (`check_concepts.py`): counts, files, no remote loads.
- Presents the concepts in a local review hub. The server listens on `127.0.0.1` only and keeps your pick, notes, tweaks and requests for more designs.
- Works offline: the strategy page and the hub load no CDN files and no web fonts.

## See it work

What you get when you use it:

- A `concepts/strategy.html` page, one self-contained file, with five style cards, two marked as recommended, and the reference pictures taken from saved captures.
- A `concepts/styles.json` with one entry per picked design, and one folder per concept under `concepts/`.
- A `Review hub.command` launcher (written by `review_hub.py launcher`) that opens the hub on your own machine. In it you compare the designs, pick one, leave notes and ask for edits.
- `review_hub.py status` prints the current pick, the notes and any open tweaks, so the next session knows where things stand.

## Install

Clone the repo and copy the skill folder into Claude Code's skills folder:

```sh
git clone https://github.com/lukedlsantos/snoozey-website-samples.git
cp -R snoozey-website-samples/snoozey-website-samples ~/.claude/skills/
```

To use it in one project only, copy it into `.claude/skills/` inside that project instead. Start a new Claude Code session so the skill is picked up.

## Requirements

- Claude Code, ideally with subagents available for the builders and the reviewer.
- Python 3.9 or newer. The scripts use the standard library only.
- Google Chrome or Chromium, only for `review_hub.py snap-site` (a screenshot of the client's current site).
- No API keys.

## Works with other skills

- [snoozey-design](https://github.com/lukedlsantos/snoozey-design): does the actual building and checking. This skill leans on its motion captures, `shots.mjs`, `finish-check.mjs`, its `references/qa.md` checklist and its starter reference library (`assets/starter-references/`). Install it next to this one.
- [snoozey-quiet-minimal](https://github.com/lukedlsantos/snoozey-quiet-minimal): a ready-made style you can offer as one of the five.

The review hub and the concept check run without snoozey-design. The build and capture steps need it.

## Make it yours

The hub page and the fonts it uses live in `assets/`. Edit `assets/review_hub.html` to change its look. Your own reference sites go in the shared `references/` folder that snoozey-design sets up, and the strategy page picks them up from there. A brand-free edition for partner agencies is available on request.

## Tests

Two test files cover the concept contract and the review hub, including its server round trip and its refusal of requests from other origins.

```sh
python3 -m unittest discover -s tests -v
```

## More snoozey skills

Website skills:

- [snoozey-design](https://github.com/lukedlsantos/snoozey-design): design, build and check a website
- [snoozey-quiet-minimal](https://github.com/lukedlsantos/snoozey-quiet-minimal): quiet minimal homepages
- [snoozey-showcase-video](https://github.com/lukedlsantos/snoozey-showcase-video): a cinematic video of a finished site
- [snoozey-seo](https://github.com/lukedlsantos/snoozey-seo): SEO and local SEO checks
- [snoozey-docs](https://github.com/lukedlsantos/snoozey-docs): proposals, one-pagers and decks

Other skills:

- [snoozey-reels](https://github.com/lukedlsantos/snoozey-reels)
- [snoozey-carousel](https://github.com/lukedlsantos/snoozey-carousel)
- [snoozey-captions](https://github.com/lukedlsantos/snoozey-captions)
- [snoozey-gtm](https://github.com/lukedlsantos/snoozey-gtm)
- [snoozey-capcut-editor](https://github.com/lukedlsantos/snoozey-capcut-editor)
- [snoozey-reel-copy](https://github.com/lukedlsantos/snoozey-reel-copy)
- [reanimate-snoozey](https://github.com/lukedlsantos/reanimate-snoozey)
- [snoozey-humanizer](https://github.com/lukedlsantos/snoozey-humanizer)

## Licence

MIT, copyright snoozey. Third-party parts keep their own licences; see [NOTICE.md](NOTICE.md).
