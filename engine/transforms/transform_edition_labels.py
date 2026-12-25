#!/usr/bin/env python3
"""
Web-only: label every Second Edition addition so a reader can never mistake it
for First Edition material (Brandan's rule: buyers of the printed book or the
ebook, which are the First Edition, must never be misled).

Source convention (markdown, carried into the HTML by pandoc as comments):

    <!-- ED2:START [optional note] -->
    ...new material...
    <!-- ED2:END -->

What this does, per rendered page in <chapters_dir>:

  * Chapter regions: wrap the region in <div class="ed2" data-edition="2"> (CSS
    draws a thin gold margin rule down it) and put a badge reading "New in the
    upcoming Second Edition" before every headed section inside it, or at the top
    if the region does not open with a heading. Every heading keeps its id and
    stays a descendant of #article, so the reader's per-heading Share/Bookmark
    pills, section scroll-spy, ?s= share previews and the TOC sections all work
    unchanged (they all use descendant selectors). The ED2 comments stay in place.
  * Glossary (appendix-r): entries are NOT wrapped and get no extra element,
    because the reader's filter treats each direct <p> child of .glossary as an
    entry. Each new entry's <p> gets class="ed2" instead; its text already ends
    with "New in the upcoming Second Edition."
  * Scripture index (appendix-p): the generated "(Ed. 2)" text becomes a styled
    marker, and each "Ch. N (Ed. 2)" link is retargeted to the section inside the
    new material where that verse is quoted (the legacy linker anchors by book
    name only, so it pointed above the new region).
  * Index pages (p, q) and the glossary get a one-line legend.
  * chapters.json (one level up): chapters holding new material get
    "ed2": true (front matter excluded) and "ed2_sections": [...] naming the
    sections that are wholly new, for the reader's TOC tags.

Must run AFTER the objection/study card transforms and after inject_web_index /
inject_web_glossary (it reads their final markup). Idempotent: a page that
already carries class="ed2" markup is skipped.

Usage: transform_edition_labels.py <chapters_dir>
"""
import glob
import json
import os
import re
import sys

BADGE_TEXT = 'New in the upcoming Second Edition'
START_RE = re.compile(r'<!--\s*ED2:START\b.*?-->', re.S)
END_RE = re.compile(r'<!--\s*ED2:END\s*-->')
HEADING_RE = re.compile(r'<h([23])\b[^>]*\bid="([^"]+)"[^>]*>', re.I)
FRONT_MATTER = {'cover', 'title-page', 'about', 'copyright', 'dedication'}
GLOSSARY_FILE = 'appendix-r.html'
SCRIPTURE_FILE = 'appendix-p.html'
TOPICAL_FILE = 'appendix-q.html'

ED2_MARK = f'<span class="ix-ed2" title="{BADGE_TEXT}">(Ed. 2)</span>'


def badge(head=False):
    # ed2-badge-head = an eyebrow directly above a section heading (CSS tightens
    # the heading's top margin and widens its scroll margin so a deep link to the
    # section still shows the badge).
    cls = 'ed2-badge ed2-badge-head' if head else 'ed2-badge'
    return f'<div class="{cls}" role="note">{BADGE_TEXT}</div>\n'


def slug_for(fname):
    m = re.match(r'chapter-(\d+)\.html$', fname)
    return str(int(m.group(1))) if m else fname[:-5]


def file_for(slug):
    return f'chapter-{int(slug):02d}.html' if slug.isdigit() else f'{slug}.html'


def toc_make_id(text):
    """Mirror of toc_make_id() in the reader's index.php."""
    t = text.lower()
    t = re.sub(r'[^\w\s.\-]', '', t)
    t = re.sub(r'\s+', '-', t)
    return t.strip()


def regions(html):
    """[(start_comment_start, start_comment_end, end_comment_start, end_comment_end)]"""
    out, pos = [], 0
    while True:
        s = START_RE.search(html, pos)
        if not s:
            break
        e = END_RE.search(html, s.end())
        if not e:
            sys.exit(f'transform_edition_labels: unclosed ED2:START at offset {s.start()}')
        out.append((s.start(), s.end(), e.start(), e.end()))
        pos = e.end()
    return out


def check_balanced(fragment, where):
    for tag in ('div', 'aside', 'section', 'blockquote', 'ul', 'ol', 'table'):
        opens = len(re.findall(rf'<{tag}\b', fragment, re.I))
        closes = len(re.findall(rf'</{tag}>', fragment, re.I))
        if opens != closes:
            sys.exit(f'transform_edition_labels: ED2 region in {where} is not '
                     f'self-contained (<{tag}> {opens} open / {closes} close). '
                     f'Fix the markers or the transform that split it.')


def label_chapter_region(inner):
    """Badge before every id'd h2/h3, plus one at the top if the region does not
    open with a heading. Returns the labeled inner html."""
    first = re.sub(r'^(\s|<!--.*?-->)*', '', inner, flags=re.S)
    labeled = HEADING_RE.sub(lambda m: badge(head=True) + m.group(0), inner)
    if not HEADING_RE.match(first):
        labeled = '\n' + badge() + labeled.lstrip('\n')
    return labeled


def add_class(open_tag, cls):
    if re.search(r'\bclass="', open_tag):
        return re.sub(r'\bclass="', f'class="{cls} ', open_tag, count=1)
    return open_tag[:-1] + f' class="{cls}">'


def legend_after_intro(html, text):
    """Insert a legend right after the page's h1 + first intro paragraph."""
    m = re.search(r'<h1\b.*?</h1>\s*(?:<p\b.*?</p>)?', html, re.S)
    at = m.end() if m else 0
    return html[:at] + f'\n<div class="ed2-legend" role="note">{text}</div>\n' + html[at:]


def process_page(path, ed2_ids):
    fname = os.path.basename(path)
    html = open(path, encoding='utf-8').read()
    regs = regions(html)
    if not regs or 'class="ed2' in html:
        return False
    out, cursor, ids = [], 0, []
    for s0, s1, e0, e1 in regs:
        inner = html[s1:e0]
        check_balanced(inner, fname)
        ids += [m.group(2) for m in HEADING_RE.finditer(inner)]
        out.append(html[cursor:s1])
        if fname == GLOSSARY_FILE:
            out.append(re.sub(r'<p\b[^>]*>', lambda m: add_class(m.group(0), 'ed2'), inner))
        elif not re.sub(r'<!--.*?-->|<(?!img|svg|hr)[^>]*>|\s', '', inner, flags=re.S):
            # only footnotes in it, and they moved to the foot of the page: no label over nothing (2026-12-25, Ch 26).
            # The empty box stays, because What's New counts the regions in order.
            out.append('\n<div class="ed2" data-edition="2" style="display:none"></div>\n')
        else:
            out.append(f'\n<div class="ed2" data-edition="2">'
                       f'{label_chapter_region(inner)}</div>\n')
        out.append(html[e0:e1])
        cursor = e1
    out.append(html[cursor:])
    html = ''.join(out)
    if fname == GLOSSARY_FILE:
        html = legend_after_intro(
            html, f'Entries new in the upcoming Second Edition are marked with a gold rule '
                  f'and say so at the end. They are not in the printed First Edition or the '
                  f'current ebook.')
    open(path, 'w', encoding='utf-8').write(html)
    ed2_ids[slug_for(fname)] = ids
    return True


# ---- Scripture index --------------------------------------------------------

def _ref_pattern(ref):
    """Regexes for a verse reference as quoted in prose ("Exodus 3:15") and as
    abbreviated in study cards ("Ex. 3:15")."""
    m = re.match(r'^([1-3]\s+)?([A-Za-z]+(?: of [A-Za-z]+)?)\s+(\d+:[\d,\-]+)$', ref.strip())
    if not m:
        return []
    num, book, cv = (m.group(1) or ''), m.group(2), m.group(3)
    num_re = re.escape(num.strip()) + r'\s+' if num else ''
    full = num_re + re.escape(book) + r's?\s+' + re.escape(cv) + r'(?![\d])'
    abbr = num_re + re.escape(book[:2]) + r'[a-z]*\.?\s+' + re.escape(cv) + r'(?![\d])'
    return [re.compile(full), re.compile(abbr)]


def _section_for(chapter_html, pos):
    best = None
    for m in HEADING_RE.finditer(chapter_html):
        if m.start() > pos:
            break
        best = m.group(2)
    return best


def label_scripture_index(chapters_dir):
    path = os.path.join(chapters_dir, SCRIPTURE_FILE)
    if not os.path.exists(path):
        return 0, 0
    html = open(path, encoding='utf-8').read()
    if 'class="ix-ed2"' in html or '(Ed. 2)' not in html:
        return 0, 0
    cache = {}

    def chapter(slug):
        if slug not in cache:
            p = os.path.join(chapters_dir, file_for(slug))
            h = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
            flat = re.sub(r'\s+', ' ', h)          # pandoc wraps refs across lines
            cache[slug] = (flat, regions(flat))
        return cache[slug]

    stats = {'retargeted': 0, 'fallback': 0}
    link_re = re.compile(r'<a href="/mind/chapter/([^"#]+)(?:#[^"]*)?" class="idx-link">([^<]+)</a>\s*\(Ed\. 2\)')

    def fix_li(li):
        ref = re.sub(r'<[^>]+>', '', li.group(1)).split(' - ')[0].strip()

        def fix_link(m):
            slug, label = m.group(1), m.group(2)
            flat, regs = chapter(slug)
            target = None
            for rx in _ref_pattern(ref):
                for s0, s1, e0, e1 in regs:
                    hit = rx.search(flat, s1, e0)
                    if hit:
                        target = _section_for(flat, hit.start())
                        break
                if target:
                    break
            if target:
                stats['retargeted'] += 1
            elif regs:
                # Not quoted verbatim: land at the top of the first new section.
                stats['fallback'] += 1
                first = HEADING_RE.search(flat, regs[0][1], regs[0][2])
                target = first.group(2) if first else _section_for(flat, regs[0][0])
            anchor = f'#{target}' if target else ''
            return f'<a href="/mind/chapter/{slug}{anchor}" class="idx-link">{label}</a> {ED2_MARK}'

        return li.group(0).replace(li.group(1), link_re.sub(fix_link, li.group(1)))

    html = re.sub(r'<li>(.*?)</li>', fix_li, html, flags=re.S)
    if '(Ed. 2)</span>' in html:
        html = legend_after_intro(
            html, f'References marked {ED2_MARK} point to material new in the upcoming '
                  f'Second Edition. It is not in the printed First Edition or the current ebook.')
    open(path, 'w', encoding='utf-8').write(html)
    return stats['retargeted'], stats['fallback']


def legend_topical_index(chapters_dir):
    path = os.path.join(chapters_dir, TOPICAL_FILE)
    if not os.path.exists(path):
        return False
    html = open(path, encoding='utf-8').read()
    if 'class="ix-ed2' not in html or 'ed2-legend' in html:
        return False
    html = legend_after_intro(
        html, f'Entries tagged <span class="ix-ed2-entry">{BADGE_TEXT}</span> and references '
              f'marked {ED2_MARK} point to material that is not in the printed First Edition '
              f'or the current ebook.')
    open(path, 'w', encoding='utf-8').write(html)
    return True


# ---- chapters.json ----------------------------------------------------------

def flag_chapters_json(chapters_dir, ed2_ids):
    cj = os.path.join(os.path.dirname(os.path.abspath(chapters_dir)), 'chapters.json')
    if not os.path.exists(cj) or not ed2_ids:
        return []
    data = json.load(open(cj, encoding='utf-8'))
    flagged = []
    for c in data.get('chapters', []):
        ids = ed2_ids.get(c.get('slug'))
        if ids is None:
            continue
        idset = set(ids)
        secs = []
        for sec in c.get('sections') or []:
            disp = re.sub(r'^~(group|sub)~', '', sec)
            mm = re.match(r'^(.*?)\s*\{#([^}]+)\}\s*$', disp)
            sid = mm.group(2) if mm else toc_make_id(disp)
            if sid in idset:
                secs.append(sec)
        if secs:
            c['ed2_sections'] = secs
        if c['slug'] not in FRONT_MATTER:
            c['ed2'] = True
        flagged.append(c['slug'])
    with open(cj, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')
    return flagged


def main():
    chapters_dir = sys.argv[1]
    ed2_ids = {}
    pages = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(chapters_dir, '*.html')))
             if process_page(p, ed2_ids)]
    flagged = flag_chapters_json(chapters_dir, ed2_ids)
    re_ok, re_fb = label_scripture_index(chapters_dir)
    q = legend_topical_index(chapters_dir)
    print(f' done (labeled {len(pages)} pages: {", ".join(pages) or "none"}; '
          f'chapters.json flags: {", ".join(flagged) or "none"}; '
          f'scripture index Ed. 2 links: {re_ok} retargeted, {re_fb} to region top; '
          f'topical legend: {"yes" if q else "no"})')


if __name__ == '__main__':
    main()
