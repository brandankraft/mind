#!/usr/bin/env python3
"""
Web-only: a standalone single Bible verse -- an italic scripture quote followed
by its (Book c:v) citation, alone in a <p> -- becomes a style-D verse card
(.verse-callout > p.vc-line > span.vc-ref), the same treatment the PDF gives
these lines. Consecutive standalone verses group into ONE card. A single verse
that is the entire body of a <blockquote> is unwrapped so it becomes JUST the
card, not a card nested inside the quote frame.

Runs AFTER transform_anchor_verses: the four SENTENCE anchor verses already
carry a class (.anchor-verse-callout) and keep their special "N of 4" callout;
_VERSE_P_RE only matches a classless <p>, so they are skipped here. Short
scripture blockquotes that transform_pullquotes already tagged .pullquote get
promoted to verse cards too (a lone verse belongs in a verse card, not a generic
pull-quote); non-scripture quotes (Plato, Clark: no c:v citation) never match, so
their frames are left intact. Idempotent: a file already holding verse cards is
skipped, and the classless-<p> match can't re-fire on a <p class="vc-line">.

Usage: python3 transform_verse_cards.py <chapters_dir>
"""
import os
import re
import sys
import glob


# The whole paragraph is: an italic "curly or straight quoted" run, then its
# (Book c:v) citation in parens. Nothing else in the <p>. Classless only.
_VERSE_P_RE = re.compile(
    r'<p>(<em>[“"][^<]*[”"]</em>)\s*(\([^)]*\d+:\d+[^)]*\))</p>')
# A run of one or more consecutive verse lines (optionally whitespace between).
_VC_RUN_RE = re.compile(r'(?:<p class="vc-line">.*?</p>\s*)+', re.S)
# A blockquote whose entire body is verse lines -> unwrap to just the lines.
_BQ_VERSE_RE = re.compile(
    r'<blockquote[^>]*>\s*((?:<p class="vc-line">.*?</p>\s*)+)</blockquote>', re.S)


def transform(html: str):
    if 'class="verse-callout"' in html:
        return html, 0  # already processed (idempotent for manual re-runs)

    count = 0

    def to_line(m):
        nonlocal count
        count += 1
        return ('<p class="vc-line">' + m.group(1) +
                '<span class="vc-ref">' + m.group(2) + '</span></p>')

    html = _VERSE_P_RE.sub(to_line, html)
    if not count:
        return html, 0

    # A single-verse (or all-verse) blockquote becomes just the card.
    html = _BQ_VERSE_RE.sub(r'\1', html)
    # Each run of consecutive verse lines -> one card.
    html = _VC_RUN_RE.sub(
        lambda m: '<div class="verse-callout">' + m.group(0).strip() + '</div>', html)
    return html, count


def inject(chapters_dir: str):
    total = touched = 0
    for path in sorted(glob.glob(os.path.join(chapters_dir, '*.html'))):
        with open(path, 'r', encoding='utf-8') as f:
            html = f.read()
        new_html, n = transform(html)
        if n and new_html != html:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(new_html)
            total += n
            touched += 1
    print(f' done ({total} verse line{"s" if total != 1 else ""} carded across '
          f'{touched} file{"s" if touched != 1 else ""})')


if __name__ == '__main__':
    inject(sys.argv[1])
