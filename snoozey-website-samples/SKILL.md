---
name: snoozey-website-samples
description: Propose five page styles for a client from your reference library and strong sites found for the client's niche, then build only the ones you pick, and present them in the project's review hub, a local site opened with a double-click. The strategy page gives each style its references, elements, fonts, colour scheme and how much it borrows, and builds nothing until you pick. Use for website samples or design options before a full build, a strategy or reference picks page, and to open, present or act on the review hub.
---

# Website concepts

Default: five page styles on the strategy page, then you pick any number and only those are built, as comparable homepage concepts (not complete multi-page sites). A written planning request produces a written plan only. More designs later need your request, made in chat or with the hub's **Add a design** box (see below). Preserve the client's brand constraints and approved copy across every design.

**Size: full homepages by default; short ones only when asked.**
- **Ask once, before building:** "Full homepages, or short versions (the first screen plus the two or three sections that make the case) to save credits?" Full is the default. If the answer is already given, or recorded in `DECISIONS.md`, don't ask again.
- **Record the answer** in `DECISIONS.md`.
- **Designs added later** match the size already chosen, unless told otherwise.
- **A planning-only request** doesn't need the question; ask when the build is approved.

## First: the strategy page

Before any concept is built, make the [strategy page](references/strategy-page.md): `concepts/strategy.html`. It shows exactly five page styles, with two recommendations marked. Each style says why it fits, which reference sites and parts it uses, the fonts, the colour scheme, how much it borrows, and what moves. Then the parts to mix in (menu, footer, form, scroll and motion, call to action).
- **Hard stop.** No builder starts until you pick in chat. Record the picks in `DECISIONS.md`.
- **Skip it** only when you have already named the reference. Record that in `DECISIONS.md`.
- Each picked style, with its section-by-section list, becomes one entry in `concepts/styles.json`, with `"status": "picked"` and a `status_note` (who, where, when).
- **A client's inspiration or current site** can be picked like any style: "their inspiration, improved" or "their site, refined". The current site is then captured in motion like a reference.

## Planning the picks

Where the shared files come from: `references/websites.md`, `references/motion-notes.md` and `references/shots/` are the starter set in the design skill's `assets/starter-references/`, copied once into your shared references folder. `qa.md` and `scripts/shots.mjs` belong to the design skill (`snoozey-design`), not to this one.

Read `BRIEF.md`, the shared `references/websites.md` (starter files are in the design skill's `assets/starter-references/`; they fill up as you use the kit) and `references/motion-notes.md`, [style lenses](references/style-lenses.md), [colour schemes](references/colour.md), and the `snoozey-design` skill.
- **Reference captures:** look first in the shared `references/shots/<host>/` and `references/motion-notes.md`. Every project reuses the same captures. A reference without a motion capture (`<date>-motion/`, desktop and phone) counts as missing: still sheets lead to flat builds. Capture it with `snoozey-design`'s `motion-capture.mjs` (see that skill's step 2) and add its notes, when it's missing or older than 90 days.
- **Find strong sites for this niche too** (see "Sources" in the strategy page guide). They are marked "my find, not on your list" and join the library only when you approve.
- **Don't capture references per concept or per builder.** The lead captures once, before the builders start.
- **Historical reference notes** are inspiration, not evidence of how the site looks now.

For a written planning-only request, approved or historical reference notes can supply provisional direction ideas without building pages or requiring rendered evidence. Mark any uninspected current reference as such; inspect the relevant reference before borrowing its current layout or behaviour during a build.

Name the picked styles `01-<slug>`, `02-<slug>` and on, in your order. Record each in `concepts/styles.json` with: id, slug, name, premise, audience fit, reference mechanisms, palette, typography, composition, imagery, signature moment, motion, `status` and `status_note`. Where the client's brand fixes fonts or colours, distinguish composition, imagery and interactions instead.

The JSON is an array of objects with IDs `1`, `2` and on. Use keys `id`, `slug`, `name`, `premise`, `audience_fit`, `reference_mechanisms`, `palette`, `typography`, `composition`, `imagery`, `signature_moment`, `motion`, plus `status` and `status_note`. `status` is `picked` (you chose it on the strategy page), `added` (you asked for it later) or `dropped` (taken out; keep the record, and the hub and the build checks skip it). `status_note` says who, where and when. The hub shows the name, premise and signature moment to clients in Present mode, so write those three for the client to read; put the internal reasoning in `audience_fit`. Write palette colours as hex codes so the hub can show swatches. `<skill>` means the directory containing this SKILL.md. Run `python3 <skill>/scripts/check_concepts.py --dir concepts` before building; add `--built` after building to check every page, the hub launcher and that nothing loads from outside the project. This checks structure, not visual quality or browser behaviour.

Keep sourced text and approved imagery in `concepts/content.md` and `assets/`. Every builder uses that content. Label stand-ins and missing assets. Do not invent testimonials or proof.

Use one builder subagent per concept when the environment supports delegation, on your strongest model (in Claude Code, the Agent tool with `model: "opus"`), because builders make the design itself. The lead keeps the session's model. Give each builder the same brief/content, its `styles.json` entry, the relevant design/reference instructions (named files and sections, not "read everything"), the paths to any saved reference sheets, asset paths and its exact writable directory. They must not edit each other's concept, shared content, `styles.json`, decisions or handoff. Static concepts use `concepts/<slug>/index.html` and relative paths into project assets. In a shared checkout these disjoint directories suffice; use separate git worktrees for shared application-code edits. Pass the relevant skill text or paths explicitly: do not assume subagents inherit loaded skills.

## Building: the steps, in order

Nothing here starts before you have picked on the strategy page.

1. **Reference first.** The builder reads its references' entries in `references/motion-notes.md` and their motion sheets (paths in its task), then writes the reference map: one line per section on what the reference does there (layout, what moves, timing) and what this build does instead. No code before the map.
2. **Build off the references.** Follow "Building off a reference" in `snoozey-design` step 2: keep what applies of the reference's structure, pacing, motion and richness (the split runs from 90/10 to 30/70, judged per section and written in the map); change the identity to the client's; add at least one moment of your own; fix what breaks the design rules; never copy assets, code or copy. When done, the builder captures its own page with `motion-capture.mjs` and compares its sheets with the reference's at the same points, fixing any section that came out flatter or emptier.
3. **Review.** A separate reviewer subagent, on the same strong model as the builders, checks each build against the brief and against its references, using the builder's sheets beside the reference sheets. It opens single shots only to confirm a finding. It flags lost motion, lost richness, sections copied too closely, AI tells and broken things. Builders fix the findings.
4. **Checklist recheck.** After the fixes, each page goes through `snoozey-design`'s `references/qa.md` again: "Checklist before saying done" and "Design finish", with `finish-check.mjs` numbers in a ticked table. An item is dropped only when following it looks worse, with the reason. The lead re-runs `finish-check.mjs` to verify the builder's numbers.
5. **You look.** The lead presents the concepts in the review hub (below). You pick, leave notes and ask for tweaks there.
6. **Share with the client, on your yes.** A live link, or a self-contained HTML folder you can send or open in a meeting (Present mode in the hub works offline). Which one, and which host, is your call for that engagement. Nothing goes online without it.

Each builder renders phone and desktop, fixes overflow and runtime errors, tests reduced motion and the relevant interactions, and returns: the reference map, the side-by-side result, the ticked checklist table, evidence paths and limitations. Checking follows `snoozey-design` step 6:
- read the printed summary;
- use `--top` or `--at` on changed sections while iterating;
- run one full sweep at the end and look at its sheets;
- open single shots only where a sheet shows a problem.

Builders return paths, not images. If delegation or rendering tools are missing, perform the passes sequentially and disclose the limitation, never claim they happened independently.

## Review hub

Every project presents its concepts in one review hub: a local site opened by double-clicking `Review hub.command` (macOS) in the project folder, or by running `review_hub.py serve`. It shows the current site's screenshots, then every concept as a live preview you can switch between desktop and phone, and opens each full page with one click. You can pick a design, leave notes, add tweaks (and mark them done) and ask for new designs. Everything you enter saves to `concepts/review-state.json`. **Present** mode shows one design at a time (arrow keys step through them, Escape goes back) and hides the tools, the notes and the current site, for showing a client in person. The hub listens on 127.0.0.1 only, serves nothing but `concepts/<design>/` and `assets/` (plus its own page, fonts and the current-site screenshots) and publishes nothing.

A project folder needs a `project.json` with the client's `name` and `website`. Start one with `review_hub.py init`.

```sh
python3 <skill>/scripts/review_hub.py init --project . --name "Riverside Plumbing" --website https://example.com
python3 <skill>/scripts/review_hub.py launcher --project .         # writes Review hub.command
python3 <skill>/scripts/review_hub.py snap-site --project .        # current-site screenshots for the hub (needs Chrome)
python3 <skill>/scripts/review_hub.py serve --project .             # what the launcher runs; add --no-open for headless checks, --port N for a fixed port
python3 <skill>/scripts/review_hub.py status --project .            # pick, notes, open tweaks and open design requests (add --json)
python3 <skill>/scripts/review_hub.py close-tweak --project . --number 3     # after making tweak 3 (--reopen undoes it)
python3 <skill>/scripts/review_hub.py settle-wish --project . --number 1 --design 03-name  # after building design request 1 (or --dropped, --reopen)
```

If the hub is already running for the project, `serve` and the launcher just open the running one.

### Adding a design

You ask for another design with the hub's **Add a design** box, optionally starting from an existing one, or in chat. `review_hub.py status` lists open design requests. For each:
- Plan it as the next entry in `styles.json` (`03-<slug>`, then `04-`…) with the usual fields plus `"status": "added"` and a `status_note`: who asked, when, and what for (the checker rejects a style without a valid `status` and a `status_note`). When it starts from an existing design, it may keep that design's fonts and palette.
- Capture any new reference you name once, in motion, into the shared `references/shots/<host>/` (`motion-capture.mjs`, desktop and phone), and add it to `references/websites.md` and `references/motion-notes.md`.
- Build it with one builder, in its own folder, following the same building steps as the others. Add new self-hosted fonts or libraries to `assets/` (three.js for real 3D, pinned and loaded as a module from `../../assets/vendor/`).
- The hub shows the new card as "being built" until its `index.html` exists. Then run `check_concepts.py --built`, have it reviewed, and link the request with `settle-wish`.

For the hub to show them, concepts load only relative files from the project: self-hosted fonts and scripts in `assets/`, no CDN or Google Fonts. That also keeps them working offline when you show them in person. The hub renders each page in an iframe at 1440×900 and 390×844, so the first screen must stand on its own and entrance motion must finish quickly. Don't add a loader. Forms in concepts must show a visible preview state and never send data.

After every builder returns, the lead writes the launcher if it's missing, captures the current site, serves the hub and screenshots it at desktop and phone width, in both modes, as evidence. Then tell the owner to open the hub. When it has been used, read `review_hub.py status`, make each edit in its concept, re-check it, close it with `close-tweak`, and copy the pick and notes into `DECISIONS.md`.
- **Re-check only what changed:** `shots.mjs --at` on the edited sections, and the checklist items those sections touch. A full sweep and the side-by-side are not repeated for a small edit.

Sharing a design with the client (a live link or an HTML folder) is step 6 above and needs your yes for that engagement. Building the chosen design on the client's real platform, and launching it, comes later, when the client signs, through `snoozey-design`.

Save evidence in this project's `review/`. Record the selection and edits in `DECISIONS.md`. Build the selected concept through `snoozey-design`; do not restart exploration unless requested.
