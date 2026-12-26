#!/usr/bin/env python3
"""Web build only: every link of the Scripture Index opens the section that cites the verse.

The legacy linker (build-book.sh) picks the first section that names the same BOOK of the Bible, so on 2026-12-26 some 700
of 1,240 First Edition links opened the wrong section of the right chapter ("Exodus 22:2-3" opened the one on UFOs) and nine
an id that never existed. This finds the verse itself, with the same pattern that made the index, so what the index lists
is what is found here:
  - a link marked "(Ed. 2)" looks inside the <!-- ED2 --> regions, any other link outside them
  - a verse in a footnote belongs to the section its number stands in
  - a verse quoted and never cited is found by its words
  - "For further study" lists are not indexed, so they're the last resort
  - a verse written without its book ("(25:18)", or the 12 of "Psalm 5:9, 12") counts where its book was last named before it
  - above the first heading, the link is the page itself
Runs after transform_edition_labels.py. Prints a count, and names any verse it can't find (that link opens the page's top).

    python3 transform_scripture_links.py <dir of web html>
"""
import bisect
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1]
sys.argv = sys.argv[:1]                                   # build_scripture_index reads argv for its content folder
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'indexing')]
from build_scripture_index import BIBLE_BOOKS, BOOK_FORMS  # noqa: E402
from transform_edition_labels import HEADING_RE, file_for, regions  # noqa: E402

CV, MORE = r'\d+:\d+(?:-\d+)?', r'(?:\s*,\s*\d+(?:-\d+)?(?![\d:]))*'
MENTION = re.compile(r'\b(?P<book>' + '|'.join(re.escape(f).replace(r'\ ', r'\s') for f in sorted(BOOK_FORMS, key=len, reverse=True))
                     + rf')\b\.?(?:\s+(?P<cv>{CV})(?P<more1>{MORE}))?|(?<![\d:.])(?P<bare>{CV})(?![\d:])(?P<more2>{MORE})')
blank = lambda m: re.sub(r'\S', ' ', m[0])                # tags become spaces, so every position stays what it was


def kjv(book, c, v, cache=[]):
    """the words of a verse, without the red-letter and italic marks"""
    if not cache:
        cache.append(json.load(open(os.path.join(HERE, '..', 'data', 'kjv.json'), encoding='utf-8')))
    try:
        t = cache[0][[b for b in BIBLE_BOOKS if b != 'Psalms'].index(book)]['chapters'][c - 1][v - 1]
    except (ValueError, IndexError):
        return []
    return re.findall(r"[a-z']+", re.sub(r'\{[^}]*:[^}]*\}|<[^>]+>', '', t).lower())


class Page:
    def __init__(self, slug):
        p = os.path.join(D, file_for(slug))
        h = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        self.heads = [(m.start(), m.group(2)) for m in HEADING_RE.finditer(h)]
        new = [(a, b) for _, a, b, _ in regions(h)]
        notes = re.search(r'<(?:section|aside|div)[^>]*(?:class="[^"]*footnotes|id="footnotes")', h)
        notes = notes.start() if notes else len(h)
        study = [m.span() for m in re.finditer(r'<div class="study-card">[\s\S]*?</div>\s*</div>|<p[^>]*>\s*<strong>For further study:?</strong>[\s\S]*?</p>', h)]
        within = lambda at, spans: any(a <= at < b for a, b in spans)
        self.at = {}                                      # "Exodus 22:2-3" -> [(position, new in Ed. 2, in a study list, where it is written)]
        self.named = {}                                   # book -> where it is named
        text = re.sub(r'<!--[\s\S]*?-->|<[^>]+>', blank, h)

        def place(start):
            at, new_ = start, within(start, new)
            if at > notes:                                # where the note's number stands
                li = re.findall(r'<li\b[^>]*\bid="([^"]+)"', h[notes:at])
                num = h.find(f'href="#{li[-1]}"') if li else -1
                if num < 0:
                    return None
                at = num
            return at, new_, within(at, study) or self.section(at) == 'for-further-study', start

        def found():
            """(position, "Exodus 25:18") for each verse written with its book, (position, "25:18") for each without"""
            for m in MENTION.finditer(text):
                book = m['book'] and BOOK_FORMS[re.sub(r'\s+', ' ', m['book'])]
                if book:
                    self.named.setdefault(book, []).append(m.start())
                if not (m['cv'] or m['bare']):
                    continue
                c, v = (m['cv'] or m['bare']).split(':')
                yield m.start(), f'{book} {c}:{v}' if book else f'{c}:{v}'
                for x in re.findall(r'\d+(?:-\d+)?', m['more1'] or m['more2'] or ''):
                    yield m.start(), f'{book} {c}:{x}' if book else f'{c}:{x}'
        for start, ref in found():
            here = place(start)
            if here:
                self.at.setdefault(ref, []).append(here)
        self.text, self.place, self.words = text, place, text.lower().replace('’', "'")

    def hits(self, ref):
        """where the page cites it. Written without its book, it counts where that book was the one last named before it,
        as near as can be ("Moses" is no book, but "John" may be John Gill: the index says which book is meant)"""
        if ref in self.at:
            return self.at[ref]
        book, cv = ref.rsplit(' ', 1)
        def gap(x):
            n = bisect.bisect_left(self.named.get(book, []), x[3])
            return x[3] - self.named[book][n - 1] if n else 10 ** 9
        near = sorted(self.at.get(cv, []), key=gap)
        if near:
            return near[:1]
        c, v = cv.split(':')
        v = int(v.split('-')[0])
        out = []                                          # inside a longer passage: John 10:28 in "John 10:27-29"
        for k, places in self.at.items():
            m = re.match(rf'(?:{re.escape(book)} )?{c}:(\d+)-(\d+)$', k)
            if m and int(m[1]) <= v <= int(m[2]):
                out += places if k.startswith(book) else [x for x in places if gap(x) < 3000]
        if not out and c == '1' and book in ('Obadiah', 'Philemon', '2 John', '3 John', 'Jude'):      # "2 John 9"
            name = '(?:' + '|'.join(re.escape(f) for f, b in BOOK_FORMS.items() if b == book) + ')'
            for m in re.finditer(rf'\b{name}\.?\s+(\d+)(?:-(\d+))?(?![\d:])', self.text):
                if int(m[1]) <= v <= int(m[2] or m[1]):
                    out.append(self.place(m.start()))
        out = [x for x in out if x]
        words = [] if out else kjv(book, int(c), v)
        for n in range(min(12, len(words)), 3, -1):       # quoted but never cited: the longest run of its words
            for i in range(len(words) - n + 1):
                m = re.search(r"[^a-z']+".join(map(re.escape, words[i:i + n])), self.words)
                if m and self.place(m.start()):
                    return [self.place(m.start())]
        return out

    def section(self, at):
        n = bisect.bisect_right([p for p, _ in self.heads], at)
        return self.heads[n - 1][1] if n else ''


def main():
    path = os.path.join(D, 'appendix-p.html')
    if not os.path.exists(path):
        return
    html, pages, lost, moved, total = open(path, encoding='utf-8').read(), {}, [], 0, 0
    link = re.compile(r'<a href="/mind/chapter/([^"#]+)(#[^"]*)?" class="idx-link">([^<]+)</a>(\s*(?:<span class="ix-ed2"|\(Ed\. 2\)))?')

    def fix_li(li):
        ref = re.sub(r'<[^>]+>', '', li[1]).split(' - ')[0].strip()

        def fix(m):
            nonlocal moved, total
            total += 1
            page = pages.get(m[1]) or pages.setdefault(m[1], Page(m[1]))
            hits = page.hits(ref)
            best = min(hits, key=lambda x: (x[2], x[1] != bool(m[4]), x[0]), default=None)
            if not best:
                lost.append(f'{ref} in {m[3]}')
            sec = page.section(best[0]) if best else ''
            to = f'#{sec}' if sec else ''
            moved += to != (m[2] or '')
            return f'<a href="/mind/chapter/{m[1]}{to}" class="idx-link">{m[3]}</a>{m[4] or ""}'
        return '<li>' + link.sub(fix, li[1]) + '</li>'

    new = re.sub(r'<li>(.*?)</li>', fix_li, html, flags=re.S)
    if new != html:
        open(path, 'w', encoding='utf-8').write(new)
    print(f'  scripture index links: {total}, {moved} corrected, {len(lost)} not found' + (': ' + '; '.join(lost[:20]) if lost else ''))


if __name__ == '__main__':
    main()
