#!/usr/bin/env python3
"""Web build only: the Bibliography says where each source is used ("Quoted in Appendix A5, On James"), and each of those
places becomes a link to the spot itself (Brandan, 2026-12-26):
  1. the footnote that cites the source: the link goes to its number in the text (#fnref60)
  2. else the words that name the source: ?w=<name>#<section>, which the reader finds and lands on
  3. an image credit: the image (?w=<caption>&in=figure#<section>)
  4. else the section the entry names, else the page
The note is chosen by the source's title and author, inside the section the entry names when it names one, and between two
notes by the words the entry's own sentence shares with them. A chapter of somebody else's book ("Chapter 3. Quotes Plato")
is left alone. Idempotent. Prints a count.

    python3 transform_bibliography_links.py <dir of web html> [--report]
"""
import html
import os
import re
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
D, REPORT = sys.argv[1], '--report' in sys.argv
sys.path.insert(0, HERE)
from transform_edition_labels import HEADING_RE, file_for  # noqa: E402

gap = lambda m: re.sub(r'\S', ' ', m[0])                                    # a tag becomes spaces: positions hold
flat = lambda t: re.sub(r'<!--[\s\S]*?-->|<[^>]+>', gap, t)
text = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<!--[\s\S]*?-->|<[^>]+>', '', t))).strip()
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', text(t).lower().replace('’', '').replace("'", '')).strip()
SMALL = set('the a an of and on in to for from his her its is as by with at that this which who it new upcoming second edition quoted cited see chapter appendix also he she they was were are be or not'.split())
ONE = r'(?:[1-9]\d?|[A-U]\d{0,2})'
MENTION = re.compile(rf'\b(Chapters?|Appendix|Appendices)\s+({ONE})\b(?!\.\d)')
MORE = re.compile(rf'(?:\s*,\s*(?:and\s+)?|\s+and\s+)({ONE})\b(?![\w.]*\d)')


class Page:
    def __init__(self, slug):
        p = os.path.join(D, file_for(slug))
        self.ok = os.path.exists(p)
        h = open(p, encoding='utf-8').read() if self.ok else ''
        cut = re.search(r'<section[^>]*footnotes', h)
        self.body = flat(h[:cut.start()] if cut else h).replace('’', "'")
        ms = [m for m in HEADING_RE.finditer(h) if not cut or m.start() < cut.start()]
        self.heads = []                                                     # (start, end, id, words)
        for n, m in enumerate(ms):
            end = ms[n + 1].start() if n + 1 < len(ms) else (cut.start() if cut else len(h))
            inner = re.match(r'<h([23])\b[^>]*>([\s\S]*?)</h\1>', h[m.start():])
            self.heads.append((m.start(), end, m.group(2), norm(inner[2]) if inner else ''))
        self.figures = [(m.start(), norm(m[1]), text(m[1])[:40]) for m in re.finditer(r'<figcaption[^>]*>([\s\S]*?)</figcaption>', h)]
        self.notes = []                                                     # (where its number stands, id of the number, words)
        for m in re.finditer(r'<li id="(fn\d+)"[^>]*>([\s\S]*?)</li>', h[cut.start():] if cut else ''):
            at = h.find(f'href="#{m[1]}"')
            if at >= 0:
                self.notes.append((at, m[1].replace('fn', 'fnref', 1), norm(m[2])))


def section_named(page, after):
    """the heading the entry names after the place: "Appendix A5, On James", "Appendix N, Costume 26", "in The Spirit's Gifts chart" """
    t = ' ' + norm(after)[:120] + ' '
    best = None
    for hd in page.heads:
        w = hd[3]
        for form in {w, re.sub(r'^on ', '', w), *re.findall(r'^(?:costume|chapter) \d+', w)}:
            at = t.find(f' {form} ') if len(form) > 3 else -1
            if 0 <= at < 14 and (not best or len(form) > best[0]):
                best = (len(form), hd)
    return best and best[1]


def main():
    path = os.path.join(D, 'appendix-s.html')
    if not os.path.exists(path):
        return
    src, pages, tally, report = open(path, encoding='utf-8').read(), {}, {}, []

    def entry(p):
        h = p[0]
        if 'class="bib-at"' in h:
            return h
        t = flat(h)
        lead = re.split(r'[.,(“"]', text(h), maxsplit=1)[0].strip()
        author = norm(lead) if 2 < len(lead) < 40 else ''
        first = h[:max(260, h.find('</em>') + 5)]
        titles = [norm(x) for x in re.findall(r'<em>([\s\S]*?)</em>', first) + re.findall(r'“([\s\S]*?)”', first)]
        titles = [x for x in titles if len(x) > 5 and 'upcoming second edition' not in x]
        short = [' '.join(x.split(' ')[:4]) for x in titles if len(x.split(' ')) > 4]
        out, done, ok = [], 0, False
        for m in MENTION.finditer(t):
            before = t[max(0, m.start() - 14):m.start()]
            if m.start() < done:                                            # "Appendix I, in the Chapter 30 chart": one place
                continue
            credit = re.match(r'\.\s*Credit:', t[m.end():])                  # an image, and where it's shown
            # an appendix is always this book's. A chapter may be the source's own: it needs a word that says otherwise
            ok = (m[1].startswith('Append') or bool(credit) or bool(re.search(r'(?i)(?:\b(?:in|and|or|see|also|to|of|at|on|by|the|that)\s+|\()$', before))
                  or (ok and bool(re.search(r'[,;]\s*$', before))))
            if not ok:
                report.append(f'  left alone: ...{t[max(0, m.start() - 40):m.end() + 20]!r}')
                continue
            kind, spots, at = m[1], [(m.start() if not m[1].endswith('s') and m[1] != 'Appendices' else m.start(2), m.end(2), m[2])], m.end(2)
            while (x := MORE.match(t, at)):
                if kind.startswith('Chapter') != x[1].isdigit() or kind == 'Appendix' or kind == 'Chapter':
                    break
                spots.append((x.start(1), x.end(1), x[1]))
                at = x.end(1)
            nxt = MENTION.search(t, at)
            chart = re.match(r',?\s+in\s+the\s+Chapter\s+\d+\s+chart', t[at:])
            if chart:
                done = at + chart.end()
                nxt = MENTION.search(t, done)
            after = t[at:nxt.start() if nxt else len(t)]
            s0 = max(t.rfind('. ', 0, m.start()), t.rfind('; ', 0, m.start())) + 1
            said = set(norm(t[s0:m.start()] + ' ' + after).split()) - SMALL
            for a, b, n in spots:
                slug = n if n.isdigit() else f'appendix-{n.lower()}'
                page = pages.get(slug) or pages.setdefault(slug, Page(slug))
                if not page.ok:
                    continue
                sec = section_named(page, after) if len(spots) == 1 or b == at else None
                span = (sec[0], sec[1]) if sec else (0, 10 ** 9)

                def score(w):
                    return (4 if any(x in w for x in titles) else 3 if any(x in w for x in short) else 0) + (2 if author and re.search(rf'\b{author}\b', w) else 0)
                shown = credit and next((f for f in page.figures if author and author.split(' ')[-1] in f[1].split()), None)
                notes = [] if credit else [(score(w), len(said & set(w.split())), -p_, i) for p_, i, w in page.notes if span[0] <= p_ < span[1] and score(w) >= 2]
                how = None
                if shown:
                    on = next((hd for hd in page.heads if hd[0] <= shown[0] < hd[1]), None)
                    how, to = 'picture', f'?w={quote(shown[2])}&in=figure' + (f'#{on[2]}' if on else '')
                elif notes:
                    how, to = 'note', '#' + max(notes)[3]
                else:
                    part, base = page.body[span[0]:span[1]], span[0]
                    for w in [*[re.sub(r'\s+', ' ', text(x)).strip(' .,') for x in re.findall(r'<em>([\s\S]*?)</em>', first)], lead]:
                        w = w.replace('’', "'")
                        hit = len(w) > 3 and 'upcoming Second Edition' not in w and re.search(r'(?<!\w)' + r'\s+'.join(map(re.escape, w.split())) + r'(?!\w)', part)
                        if hit:
                            on = sec or next((hd for hd in page.heads if hd[0] <= base + hit.start() < hd[1]), None)
                            how, to = 'words', f'?w={quote(w)}' + (f'#{on[2]}' if on else '')
                            break
                    if not how:
                        how, to = ('section', '#' + sec[2]) if sec else ('page', '')
                tally[how] = tally.get(how, 0) + 1
                if how in ('page', 'section'):
                    report.append(f'  {how} only: {lead} -> {n} {to}')
                out.append((a, b, f'/mind/chapter/{slug}{to}'))
        for a, b, u in sorted(out, reverse=True):
            h = h[:a] + f'<a class="bib-at" href="{html.escape(u)}">{h[a:b]}</a>' + h[b:]
        return h

    new = re.sub(r'<p\b[^>]*>[\s\S]*?</p>', entry, src)
    if new != src:
        open(path, 'w', encoding='utf-8').write(new)
    print('  bibliography links:', ', '.join(f'{v} to {dict(note="a note", picture="a picture", words="the words", section="a section", page="a page")[k]}' for k, v in sorted(tally.items())) or 'already there')
    if REPORT:
        print('\n'.join(report))


if __name__ == '__main__':
    main()
