# Strategy page

The first step before any build. One local HTML page that shows the owner exactly five page styles, the parts to mix in, and the two you recommend. The owner picks any number in chat, and only those are built. Nothing is built until they do.

Files named below: `references/websites.md`, `references/motion-notes.md` and `references/shots/` come from the design skill's starter set (`assets/starter-references/`), copied once into your shared references folder; `scripts/shots.mjs` and `references/qa.md` ship inside the design skill.

## When it runs

- **Every time** before concepts are built.
- **Skip it** when the owner has already named the reference to use. Record the skip and the reference in `DECISIONS.md`.
- A written planning-only request can stop at this page.

## Where it lives

- Page: `concepts/strategy.html` in the project folder.
- Pictures: `concepts/strategy-img/`, copied from the shared `references/shots/<host>/`. Shrink them to JPEG, about 1400px wide, so the page stays light.
- One self-contained file. No CDN, no Google Fonts, no outside links for images, so it opens offline with a double-click.
- Reveal it (`open -R concepts/strategy.html` on macOS) and tell the owner to open it. Never publish it.

## Sources

- **Your list first.** Start from `references/websites.md`: its "references by client type" table, then the full-page, navbar, footer, call-to-action and "ideas only" sections. (The library ships as an empty starter in the design skill's `assets/starter-references/`, and fills up as you use the kit.)
- **Then find strong sites for this niche.** Look for real businesses in the same field that rank at the top of Google or Maps for the client's main search, have strong reviews, or are simply excellent websites in your own judgement; and for sites listed by the galleries that allow AI agents (Httpster, navbar.gallery, footer.design, cta.gallery, sitebuilderreport.com lists). Never fetch the ones `websites.md` and your design-sources notes say block AI agents.
  - Check each find's robots file, then capture it in motion like any reference.
  - Mark it "my find, not on your list" with one line on why it's strong (its ranking, its reviews, or what makes the site good). Finds never replace the owner's list; they sit beside it.
  - A find joins `websites.md` and `motion-notes.md` only after the owner approves it.
- **Pictures come from saved captures,** frames from the motion capture's scroll sheets where one exists. A site without a motion capture gets one (`snoozey-design` step 2) when it has none or it's older than 90 days. Each card says in one line what moves on that site, from `references/motion-notes.md`, so the owner picks on motion as well as looks. Save new captures in the shared `references/shots/<host>/`, never in the project. Never capture or fetch a site the library says blocks AI agents. Their old captures may be shown but not used to start new work.
- Picks from the "ideas only" section are ideas only. Say so on the card, because they get rebuilt from scratch.
- Facts about the client come from `BRIEF.md` with its sources. A gap is written as a question, never a guess.

## What the page holds, top to bottom

### 1. The business

Five or six short lines:
- what the business does;
- the job of the site, meaning the one action it must get;
- what the layout has to handle, such as many products, repeating pages or a booking flow;
- what the audience needs to feel, such as trust, warmth or excitement;
- the current site in one line, marked as your read if not checked that day.

### 2. Five page styles

Exactly five. you mark your two recommendations "my pick". Each style is one card with:
- **Name, link and a label:** "my pick", "my find, not on your list", or "you said this one is okay" when the owner already commented.
- **Two to four pictures** from the motion capture's scroll sheets. Click opens full size.
- **Why it fits.** Two or three sentences tied to this business and its audience.
- **Which designs it uses.** The main reference site, plus any other site a part comes from, each named with the part it gives.
- **Elements that fit.** Hero, menu, footer, form, scroll and motion, call to action: what each one becomes for this client.
- **What moves.** One line from `references/motion-notes.md`, so the owner picks on motion as well as looks.
- **Fonts.** A heading face and a body face, and why they suit this business. The client's own fonts when the brand fixes them, with a free stand-in named if theirs are paid and not yet supplied. Only fonts that can be self-hosted.
- **Colour scheme.** The scheme you think looks best for this style, following [colour schemes](colour.md): swatches with names, hex codes, where each colour is used and how readable the text on it is. Two base colours plus one accent is the usual starting point, never forced; say so when another scheme suits better, and why. Colours come from the client's brand first; flag in one line when the plan lands close to the reference's own colours.
- **How much it borrows.** A split from 90/10 to 30/70 (reference / our own), with the reason. Parts of a reference that don't apply to this client are named and dropped.
- **How it gets leads.** Where the button or form sits and how it stays in reach.
- **What we'd change.** What goes, such as boxed tags, fake widgets or numbered labels, and what gets swapped for the client's own material.
- **Section by section.** A list that walks down the page from top to bottom. Each line names what the reference has in that spot and what ours becomes. For example: "Facts line: the reference has four boxed number cards. Ours is one plain line of real facts."

### 3. Parts to mix in

Single sections that can go into any page style, each with a picture and two or three sentences on what it becomes for this client. Cover at least:
- **Menu:** one pick and a second choice.
- **Footer.**
- **Form:** the enquiry, quote or booking form.
- **Scroll and motion:** reveals, a sticky scene, a drawn line, a cursor effect. Motion follows the scroll or the cursor, never a timed scene. Sticky holds release when the motion ends.
- **Call to action:** how the main button stays in reach.

Add a "how it works" or product part when the business needs one.

### 4. Our recommendation

The two you would build first, and why these two together. They differ in composition, density, image direction or signature moment, following [style lenses](style-lenses.md). One short paragraph each. The owner may pick more, fewer or different ones.

### 5. What the owner picks

A short closing list of what the owner answers in chat:
- the picks, any number of the five, or yes to the two recommended;
- one part for each slot, or yes to the proposed parts;
- the colour scheme per style, or yes to the proposed ones;
- any change to the section-by-section lists;
- which "my find" sites, if any, join your library.

## Writing and look

- Short sentences, common words, one idea per sentence. Problem first, then the fix.
- None of the AI tells (see `snoozey-design`) on the page itself: no decorative 01/02/03 numbering, no chip tags or pill labels, no boxed stat cards, no shades behind text.
- A calm, plain document look, with light and dark both readable, and comfortable at desktop width. It is a working page, not a client deliverable, so no branding is needed.
- No invented numbers, reviews or client facts.

## Check before showing the owner

- Self-critique first. Check five cards, all fields filled (fonts, colour scheme, borrow split and what moves included), every section-by-section list complete, colours shown, every picture loading and nothing loaded from outside.
- Open the page once rendered (`snoozey-design`'s `scripts/shots.mjs` on a local URL, `--top` plus one full sweep at desktop) and read the printed summary for missing images.

## After the owner picks

- Copy the picks, parts, colours and edits into `DECISIONS.md` word for word where the owner gave wording.
- Write each picked style into `concepts/styles.json`, numbered in the owner's order, with `"status": "picked"` and a `status_note`. Its section-by-section list becomes that builder's plan.
- Add the finds the owner approved to `references/websites.md` and `references/motion-notes.md`.
- Only then hand the builds to the builders.
