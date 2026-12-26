# Edition 2 on the web reader (inthemindofgod.com)

The upcoming Second Edition lives in `editions/2nd-edition/` and is published
**only** on the web reader at inthemindofgod.com/mind until print (~2030). The
First Edition (`editions/1st-edition/`) is frozen. Never edit it.

**The rule (Brandan):** every Edition 2 addition, including glossary and index
entries, is visibly labeled "New in the upcoming Second Edition" on the web, so a
buyer of the printed book or ebook (the First Edition) is never misled.

First shipped 2026-12-10: Mind `720b749`, itmog `aac6248`. Second batch 2026-12-15 (men and
women in the resurrection, Costume 24): Mind `1a51c89`.

---

## Adding more Edition 2 content: the whole loop

### 1. Write it into `editions/2nd-edition/` with markers

Wrap every new block in markers on their own lines:

```markdown
<!-- ED2:START optional note -->

## A New Section

*A one-line italic note saying this is new in the upcoming Second Edition.*

...

<!-- ED2:END -->
```

- Markers must enclose **whole blocks**: complete sections, paragraphs, objection
  pairs, or study groups. Never open one inside a paragraph or a list.
- Keep the visible italic note. The note keeps even unstyled HTML honest.
- Objections: put the markers *between* objection pairs. The objection-card
  transform ends a card at a marker.
- Study groups: same idea, between `**Topic:** refs` paragraphs.
- **Glossary entry** (`appendix-r-glossary.md`): wrap the single entry paragraph
  in markers, and end its text with `*New in the upcoming Second Edition.*`.
  The popover turns that sentence into a badge.
- **Topical index** (`content/index-data/topical-index.json`): a new headword
  gets `"edition": 2` on the entry AND on each location. A new location on an
  existing headword gets `"edition": 2` on that location only. Phrases must
  occur verbatim in the chapter markdown once `*` is stripped. Avoid quote marks.
- **Glossary index** (`glossary-index.json`): `"edition": 2` on new terms.
- **Scripture index**: regenerate `content/appendix-p-scripture-index.md` with
  `engine/indexing/build_scripture_index.py <content dir>`. References found
  only inside ED2 markers come out as `Ch. N (Ed. 2)`.
- A **new chapter-level section** needs no TOC work. chapters.json picks up
  the `##` headings, and the label transform flags the ones inside markers.

**Check it first** (read-only): `python3 ~/inthemindofgod.com/scripts/check_edition2.py <last build-stamp commit>`.
It compares every new Scripture quote with the KJV, confirms the verses are indexed, checks the Ed. 2
index phrases and see-alsos, and lists files whose edits must be made by hand in the live page.

**Seam check, every time (Brandan's rule, 2026-12-20).** Every addition and every change gets a seam
check before it's proposed as done: read the last sentences before it and the first sentences after it
as one breath. This covers new sections, new paragraphs, new objections, and revised First Edition
lines, in the chapters and in the appendices. Run
`python3 tools/ed2_seams.py <the files you touched>` (add `--inline` for appendices, where only
additions inside existing sections need it) and look for:

- a pointer that now lands on the new material: "this," "it," "the last paragraph," "the previous
  section," "above," a "So" or "And" that leans on the paragraph before;
- a First Edition line the addition made false: "I want to end this chapter," a count ("twenty-three
  costumes"), "I said in Chapter N" before the reader reaches Chapter N;
- a new sentence that now says the opposite of what it means beside its neighbor (A5's Spurgeon
  paragraph read "exactly that state" after a paragraph describing the opposite state);
- a figure, table, or `**For further study:**` line separated from the section it belongs to.

Show each fix as BEFORE/AFTER and wait for Brandan's go. Apply it with the Edit tool, then rerun
`check_edition2.py`, because a reworded sentence can break an index phrase. The 2026-12-20 pass over
all Edition 2 material found 17 seams (Mind `45271dd`).

### 2. Build

```bash
cd ~/Anna/Mind && ./engine/build.sh 2nd-edition web-html
```

About 45 s. Look for this line in the output:

```
done (labeled N pages: ...; chapters.json flags: ...; scripture index Ed. 2 links: X retargeted, Y to region top; topical legend: yes)
```

`Y to region top` means a verse wasn't quoted verbatim in the new material, so
its link falls back to the first new section. That's fine, just worth a glance.
The build exits with an error if an ED2 region isn't self-contained (unbalanced
div/aside/ul).

### 3. Copy into the reader (selective, never the whole build)

```bash
cd ~/inthemindofgod.com
python3 scripts/sync_edition2.py --dry-run   # which pages it will take
python3 scripts/sync_edition2.py
```

It copies only the pages carrying Edition 2 material, plus appendix-p/q/r and
copyright. It merges just those pages' chapters.json entries and copies
glossary.json. It runs the song chips, undoes the chips' whitespace-only churn
in other pages, and checks every index/glossary deep link. Then it regenerates
`search-index.json` and prints `git diff --stat`.

**Why selective:** the live pages and the engine output differ in markup
(itmog's own July 2026 verse-card transform vs the engine's later port), and
About the Author has a hand edit on the live site (the inthemindofgod.com/contact
link). A full copy would rewrite about 44 pages for no content reason. The
`ix-`/`glx-` anchor ids in untouched pages were verified identical between
builds. The script re-checks that every time and stops if any anchor misses.
There should be 0 heading misses too since 2026-12-26 (`transform_scripture_links.py`).

If the script reports `!! <page> changed outside the Edition 2 set`, that's drift.
Stop and look before deploying.

**New glossary terms renumber anchors (2026-12-15).** Each `glx-` id after the new term
shifts, including in pages that aren't copied. The script now gives those live pages the
build's numbers (anchors only, and only where the surrounding words match). It should end
with `0 anchor misses`.

**New terms add anchors to untouched pages (2026-12-18).** A new glossary term discussed in a First Edition chapter
puts a new `glx-` anchor there (71 language terms added 14 anchors in 9 pages). The sync inserts each one where the build
has it, pairing anchors by kind and the words after them, and says `added N`. It still refuses a page whose anchors were
dropped or moved. The word check ignores song chips (the reader's chip markup is itmog's own). Since 2026-12-18
itmog's `inject_song_chips.py` reads the ENGINE's `transform_song_links.py` (it used PristineGrace's old copy, which
lacked 6 Thin Places chips); its `MARKER_OVERRIDES` are keyed by the engine's marker text.

**A page new to the book (2026-12-18, Appendix T).** Wrap the whole page in one ED2 region with a title, and add its
letter to the engine's appendix lists. The sync copies it and adds its `chapters.json` entry after the page before it in
the build's order (says `new entry`). The sidebar letter comes from the slug. What's New lists it as one "New appendix"
entry and counts it. Add the page to itmog's `sitemap.xml` by hand.

**Glossary popovers catch every form of a term (2026-12-19).** The sync runs itmog's `scripts/build_glossary_forms.py`
after it copies `glossary.json`. It writes `book-content/glossary-forms.json`: each headword's forms as the text uses them
("Bultmann, Rudolf" -> "Rudolf Bultmann", "Bultmann"; "Arius / Arianism" -> both; "Covenant Theology (CT)" -> both;
plurals; -ism -> -ist/-ian). The reader highlights each term once in every h2 section, in italics, bold, quotations and
tables too. For a NEW term the sync prints where it highlights, or `!! glossary: new term "X" matches nothing` when no
form occurs in the text: add the form the text uses to `FORMS` in that script (common-word forms go in `DROP`). Names,
councils and acronyms are case-sensitive. `--report` shows coverage across every page (558 of 683 terms reach the
text; the other 124 appear only in the glossary itself).

**Two-sense glossary terms are judged here, in context, before they highlight (2026-12-19).** B: "we evaluate here
before we determine if it gets the label by marking the two-sense words on new glossary items." Terms with an everyday
second sense in the book (Costume, Mass, Adoption, Host, Type, Canon, Creationism, Realism, Accountability, Fate,
Earnest, Indulgence, Icon, the Author) are marked two-sense in itmog's `book-content/glossary-senses.json`; on a page they
light ONLY at spots approved by `scripts/glossary_senses.py` (section, n-th match, word). The sync runs its `check`: it
re-finds approved spots in edited pages and prints `!! glossary senses: N new term(s) to classify` (do
`glossary_senses.py classify "TERM" two "the sense" | single` for each) and `!! ... spot(s) to judge in context`
(`glossary_senses.py list`, then `yes ID` / `no ID`, or `rest TERM yes|no [IDs to skip]`). Judge each by the glossary
sense; "no" moves the highlight to that section's next use. Lowercase "the author" is Brandan and never matches.

**Small edits outside ED2 markers are not copied.** A changed word in an unmarked
paragraph (Appendices B and O went from twenty-three to twenty-four costumes) has to be
made by hand in the live page too, then `python3 scripts/build_search_index.py`. Such
minor edits need no "new in the Second Edition" label; only new sections and entries do
(Brandan, 2026-12-15).

**Small edits are made by the sync (2026-12-16).** A reworded line in a page with no Ed. 2 markers (Appendix B, the
Preface, the Acknowledgments) is carried into the live page word by word by `sync_edition2.py`, which prints `small edit
in ...`. An edit that touches markup (a new italic quote, a link) brings the book's whole paragraph, with its anchors; only
what it can't place says `make this edit by hand`. Touched-up sections show on What's New as Revised. Either way the page passes only when its words are exactly the build's.

**Related Appendices (2026-12-17).** The list that ends each chapter is made by the build from what the appendices cite.
The sync puts the build's list into every chapter, so a chapter with nothing new of its own still links to new sections.

**Songs (2026-12-16).** A song button hangs on a phrase of the text. If a rewording removes the phrase, the sync stops and
says so: add the new wording to `MARKER_OVERRIDES` in itmog's `scripts/inject_song_chips.py` and run it again. (The same
"marker not found" lines in the engine's own build log don't matter; the reader uses itmog's script.)

**A commit that only moves words (2026-12-23).** What's New dates a line by the commit that last touched it, so a
layout-only commit (full verses given their own line, `18aa68f`, `7b4c44a`) made 71 sections look added to again. Add such a commit's
short hash to `LAYOUT_ONLY` in itmog's `scripts/build_second_edition.py` before syncing: its lines then keep the day their
words were written. Keep layout and new writing in separate commits, or the new words get no date of their own.

**A renamed heading changes its link (2026-12-23).** The id comes from the heading's words. Add the old id and the new one
to itmog's `book-content/renamed-sections.json`, under the chapter's slug, and commit it: shared links, `#` links,
bookmarks and reading history made before the rename then land on the section (first use: Ch 24, the pulpit).

**A section moved to another page (2026-12-26, the flow review).** Three things:
- Move it in a commit of its own and add that commit to `LAYOUT_ONLY`. The builder looks for each line's old day in every
  file the commit touched, and footnote labels don't matter. Rewordings go in the next commit.
- In `renamed-sections.json` write the new place as `"slug#id"` (`"21": {"modesty": "appendix-a7#on-modesty"}`). `?s=`
  links are redirected by `mind/index.php`; `#` links, bookmarks and history by `mind/reader.js`. A heading that's gone maps
  to `objections-and-answers`, or wherever its text went. Take old ids from the live page.
- First Edition text that moved is found by itself: What's New says "Moved to Appendix A7: Modesty" on the old page and
  "Moved here from Chapter 21" on the new one, not cut and added (Brandan, 2026-12-26). Second Edition sections that move
  get no such line, since they were never in print.

**Images (2026-12-15).** Put `NAME.jpg` and `NAME-web.jpg` beside the chapter. `sync_edition2.py` copies any image a
synced page shows into the site's `book-content/images/` and prints `image: ...`; that folder is tracked there, so
commit the file with the pages.

**Footnotes sit outside the ED2 markers (2026-12-18).** A verse named in a new footnote's text is indexed as First
Edition, because the footnote definitions live at the end of the file, outside any marker. Keep Scripture references
out of Ed. 2 footnotes, or the Scripture index loses the `(Ed. 2)` tag for verses the new section quotes.

**Rewording a sentence can break an older index entry (2026-12-15).** Index phrases must match the text word for
word, and Appendix B's section lists are quoted by many of them, so adding "Pacifism." to a list breaks the entries
for its neighbors. `check_edition2.py` now flags these ("an edit reworded this index phrase"); update the phrase in
`topical-index.json` or `glossary-index.json`. Also, a phrase lands on its FIRST match in the chapter: when a new
section quotes the same verse earlier, give the older entry a phrase only its own section has.

**Before building:** set `version_date` in `editions/2nd-edition/config/edition.toml` to
today, and commit the content first so the copyright stamp names that commit. `see_also`
targets in `topical-index.json` must be topical-index headwords, which can differ from the
glossary's name for the same thing ("Jehovah (divine name)", not "Jehovah / YHWH").

**The two "What's New in the Second Edition" pages update themselves.** `sync_edition2.py` ends by running
`scripts/build_second_edition.py`, which rewrites `/second-edition/` (main site) and
`/mind/chapter/second-edition` (reader). Brandan (2026-12-15) wants both current with every batch. Nothing is
kept by hand: additions come from the ED2 markers, corrections from comparing the First Edition's text with the
Second's (so the old wording shows beside the new), dates from git. So: commit the writing before syncing, keep
`editions/1st-edition/content` frozen, and give every marker a title (`<!-- ED2:START "On X" section, added in the
Second Edition, December 2026 -->`). The first view is one list in book order with each entry's date beside it (each date has its own color, kept for good and going round after eight; the newest is solid); a switch turns to the by-date
view (Brandan, 2026-12-16). A correction shows its section (linked) and its whole paragraph in both editions, and a glossary
correction is headed by its term. Glossary terms on those pages open their definition in place, on hover or tap
(`assets/second-edition.js`, definitions baked into the page from the glossary entry, Brandan 2026-12-17). After a hand edit to a live page, run `build_second_edition.py` and then
`build_search_index.py` again. Commit `second-edition/` and `book-content/web-html/second-edition.html` too.

### 4. Review, commit explicit paths, deploy

```bash
cd ~/inthemindofgod.com
python3 scripts/audit_edition2.py    # what a reader would see change, page by page: read it all
git diff --stat                      # expect only the Edition 2 pages + chapters.json,
                                     # glossary.json, search-index.json
git add <explicit paths>             # NEVER git add -A (index.html may hold unrelated work)
git commit -m "..."
./deploy.sh                          # takes no args; push + VPS pull + nginx purge
```

Commit the Mind side too, with explicit paths. Leave the Edition 1 stamp noise
(`editions/1st-edition/VERSION.txt`, its copyright pages, output PDFs) alone.

### 5. Verify live

- `https://inthemindofgod.com/mind/chapter/6?x=1`: badges + gold margin rule;
  `?s=<new-section-id>#<id>` shows the badge below the top bar.
- Sidebar section tags + chapter-row "Ed. 2" chip (sidebar and mobile modal).
- `/mind/chapter/appendix-q`, `appendix-p`, `appendix-r`: legends + markers;
  the glossary filter still finds new entries.
- Glossary popover on a new term shows the badge line.
- Search finds the new text and names the new section ("in ...").
- Assets: fetch the versioned `reader.css?v=` / `reader.js?v=` the page
  references, not the bare URL (Cloudflare keeps assets a year).
- Dark + light, desktop + 390 px.

Local preview without the Mac's broken PHP:

```bash
# router: /mind/chapter/{slug} -> mind/index.php?chapter={slug}
docker run -d --rm --name itmog-dev -v ~/inthemindofgod.com:/app:ro \
  -v <dir with router.php>:/router:ro -p 8097:8097 -w /app php:8.4-cli \
  php -S 0.0.0.0:8097 -t /app /router/router.php
```

```php
<?php // router.php
$p = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (preg_match('#^/mind/chapter/([^/]+)/?$#', $p, $m)) { $_GET['chapter'] = $m[1]; chdir('/app/mind'); require '/app/mind/index.php'; return true; }
return false;
```

Lint: `docker exec itmog-dev php -l /app/mind/index.php`; `node --check mind/reader.js`.

---

## How the labeling works (so you can change it)

| Piece | Where | What it does |
|---|---|---|
| `transforms/transform_edition_labels.py` | Mind engine, web build only, runs LAST in the post-build block of `build-book.sh` | Wraps each ED2 region in `div.ed2[data-edition=2]`. Puts a `div.ed2-badge` eyebrow before every id'd h2/h3 inside it (`.ed2-badge-head`), or at the region top when it doesn't open with a heading. Glossary entries get only `p.ed2` (the filter needs bare `<p>` children of `.glossary`). Wraps Scripture-index `(Ed. 2)` in `span.ix-ed2` and retargets those links into the new material. Adds `div.ed2-legend` to p/q/r. Writes `ed2: true` (not front matter) + `ed2_sections` into chapters.json. Idempotent. |
| `transform_objection_cards.py` | Mind | An `<!-- ED2:` marker ends a card body. Without it the last First Edition card swallowed the marker and the note. |
| `indexing/index_anchors.py` + `inject_web_index.py` | Mind | `render_index_markdown(..., ed2=True)`: `(Ed. 2)` after flagged locations, an `ix-ed2-entry` tag after new headwords. Only the web injector passes `ed2=True`. The EPUB and PDF render byte-identically to before (verified). |
| `build.sh` | Mind | Copies `glossary.json` into the flattened web-html output (it used to be lost). |
| `mind/index.php` | itmog | `build_toc()` adds `is-ed2` + a `title` to section links in `ed2_sections` and to the chapter row when `ed2`. |
| `mind/reader.css` | itmog | Bottom block "Second Edition material". The TOC "Ed. 2" chips are `::after`, so link text never changes (reader.js reads `.r-toc-section` textContent for search section names). Light theme uses solid `--gold-bright` (the foil gradient washed out on paper). |
| `mind/reader.js` | itmog | Glossary popover: a definition ending "New in the upcoming Second Edition." gets that sentence moved to a badge line. `ed2-badge`/`ed2-legend` are skipped by the tooltip scanner. |
| `scripts/build_search_index.py` | itmog | Rebuilds `search-index.json` from the pages on disk. |
| `scripts/sync_edition2.py` | itmog | Step 3 above. |

Wrapping a region in a div was safe because every heading feature uses
descendant selectors: the per-heading Share/Bookmark pills (`h2[id], h3[id]` under
`#article`), the scroll-spy, the `?s=` share previews in index.php (regex on the
heading, then the first `<p>`), and section bookmarks (keyed by heading id).
The only child-combinator consumers are the glossary (`.glossary > p`) and
topical-index (`.topical-index > ul > li`) filters, and neither is wrapped.

## Known gaps / later

- Edition 2 still carries the First Edition ISBNs (TODO in `edition.toml`
  before print).
- Edition 2 PDF/EPUB are on hold (~2030). When they come, decide how print
  marks ED2 material; nothing renders the markers there today.
- (Fixed 2026-12-26.) The legacy Scripture-index linker anchored by **book name**, so about 700 of 1,240 First Edition
  links opened the wrong section. `engine/transforms/transform_scripture_links.py` now runs last in the web build and sends
  every link to the section that cites the verse. The build prints `scripture index links: N, M corrected, 0 not found`;
  a verse named there is in the index and not in the text.
- Bibliography entries link by themselves (2026-12-26, `engine/transforms/transform_bibliography_links.py`): "Quoted in
  Appendix A5, On James" opens the footnote that cites the source. Naming the section in the entry picks the right note.
  Run it with `--report` to see the places it could only link to a page.
- `docs/deploy.md` still describes the old PristineGrace deploy path. The web
  reader's home is inthemindofgod.com now (pristinegrace.org/mind 301s there).
