#!/usr/bin/env python3
"""Web build only: a link to a heading in another chapter.

The PDF and EPUB are one document, so [Glossary](#glossary-of-terms) works there. On the web each chapter is its own page,
and the same link points at nothing (How This Book Talks, found by Brandan 2026-12-26). Every href="#id" whose id is not on
its page, and is on exactly one other page, is pointed at that page: /mind/chapter/<slug>, plus #id unless the id is the
page's own title. And a link out of the book (the film in Appendix T, 2026-12-26) opens in a new tab, so nobody loses their place.
Idempotent. Prints what it changed, and warns about an id no page has.

    python3 transform_page_links.py <dir of web html>
"""
import os
import re
import sys

D = sys.argv[1]
pages = {f: open(os.path.join(D, f), encoding='utf-8').read() for f in sorted(os.listdir(D)) if f.endswith('.html')}
home, titles = {}, set()
for f, t in pages.items():
    for i in re.findall(r'\bid="([^"]+)"', t):
        home.setdefault(i, set()).add(f)
    m = re.search(r'<h1\b[^>]*\bid="([^"]+)"', t)
    if m:
        titles.add((f, m[1]))


def slug(f):
    m = re.match(r'chapter-(\d+)\.html$', f)
    return str(int(m[1])) if m else f[:-5]


for f, t in pages.items():
    def fix(m):
        i = m[1]
        if f in home.get(i, ()):
            return m[0]
        at = home.get(i, set())
        if len(at) != 1:
            print(f'  !! page links: {f} links to #{i}, which is on {len(at)} pages')
            return m[0]
        to = next(iter(at))
        url = f'/mind/chapter/{slug(to)}' + ('' if (to, i) in titles else f'#{i}')
        print(f'  page links: {f}: #{i} -> {url}')
        return f'href="{url}"'
    new = re.sub(r'(?<![\w-])href="#([^"]+)"', fix, t)

    def out(m):
        if 'target=' in m[0]:
            return m[0]
        print(f'  page links: {f}: {m[1]} opens in a new tab')
        return m[0][:-1] + ' target="_blank" rel="noopener">'
    new = re.sub(r'<a\b[^>]*\bhref="(https?://(?!(?:www\.)?inthemindofgod\.com)[^"]+)"[^>]*>', out, new)
    if new != t:
        open(os.path.join(D, f), 'w', encoding='utf-8').write(new)
