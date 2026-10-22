#!/usr/bin/env python3
"""Static QA for a single-file HTML deck built on the ppts-slides-santi engine.

Errors (exit 1): engine elements missing (#stage, DECK config), no slides, external scripts or images
(the deck must work offline as one file; Google Fonts are the only allowed external resource), em dashes or
spaced double hyphens in visible text, duplicated element ids.
Warnings: slides without data-title, duplicated titles, too many words on a slide, slides without any
entrance animation, images without alt text, very large embedded images, total size above the budget.

Usage: python3 deck_qa.py deck.html [--max-words 110] [--max-mb 15]
"""
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ALLOWED_HOSTS = ("fonts.googleapis.com", "fonts.gstatic.com")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Deck(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.slides, self.stack, self.ids, self.externals, self.dup_ids = [], [], set(), [], set()
        self.has_stage = False
        self.no_alt = 0
        self.skip_depth = 0  # inside script / style / aside.notes / svg text we do not count as prose
        self.cur = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if a.get("id"):
            if a["id"] in self.ids:
                self.dup_ids.add(a["id"])
            self.ids.add(a["id"])
            if a["id"] == "stage":
                self.has_stage = True
        for attr in ("src", "href"):
            v = a.get(attr) or ""
            if re.match(r"^(https?:)?//", v) and not any(h in v for h in ALLOWED_HOSTS):
                self.externals.append(f"<{tag} {attr}={v[:80]}>")
            elif tag == "img" and v and not v.startswith(("data:", "#")):
                self.externals.append(f"<img src={v[:80]}> (relative file: embed it with embed_assets.py)")
        for m in re.finditer(r"url\(\s*['\"]?([^)'\"]+)", a.get("style") or ""):
            u = m.group(1)
            if not u.startswith(("data:", "#")):
                self.externals.append(f"style url({u[:80]})")
        if tag == "img" and not a.get("alt") and a.get("alt") != "":
            self.no_alt += 1
        if tag == "section" and "slide" in cls:
            self.cur = {"title": a.get("data-title"), "classes": cls, "words": 0, "anims": 0, "notes": False,
                        "text": [], "depth": len(self.stack)}
            self.slides.append(self.cur)
        if self.cur is not None:
            if "data-a" in a:
                self.cur["anims"] += 1
            if tag == "aside" and "notes" in cls:
                self.cur["notes"] = True
        # prose only: code, terminals, scripts, styles and speaker notes do not count as slide words
        hidden = tag in ("script", "style", "pre", "code") or (tag == "aside" and "notes" in cls) or "term" in cls
        if tag not in VOID:
            self.stack.append((tag, hidden))
            if hidden:
                self.skip_depth += 1

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.stack:
            t, hidden = self.stack.pop()
            if hidden:
                self.skip_depth -= 1
            if t == "section" and self.cur is not None and len(self.stack) == self.cur["depth"]:
                self.cur = None
            if t == tag:
                break

    def handle_data(self, data):
        if self.cur is not None and self.skip_depth == 0 and data.strip():
            self.cur["text"].append(data)
            self.cur["words"] += len(re.findall(r"[\w$%¢€£]+", data))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--max-words", type=int, default=110, help="warn above this many visible prose words per slide")
    ap.add_argument("--max-mb", type=float, default=15.0, help="warn above this total size")
    args = ap.parse_args()
    path = Path(args.deck)
    html = path.read_text(encoding="utf-8")
    d = Deck()
    d.feed(html)
    errors, warnings = [], []

    if not d.has_stage:
        errors.append("no #stage element: the deck must use the template engine (assets/deck-template.html)")
    if "const DECK" not in html:
        errors.append("no DECK config object in the <script>")
    if not d.slides:
        errors.append('no <section class="slide"> found')
    for e in sorted(set(d.externals)):
        errors.append(f"external resource: {e}")
    for i in sorted(d.dup_ids):
        errors.append(f"duplicated id: {i}")
    titles = {}
    for n, s in enumerate(d.slides, 1):
        text = " ".join(s["text"])
        if "\u2014" in text or re.search(r"\w -- \w", text):
            errors.append(f"slide {n}: em dash or spaced double hyphen in visible text (rewrite with a comma, colon or period)")
        if not s["title"]:
            warnings.append(f"slide {n}: no data-title (the index overlay shows 'Slide')")
        else:
            titles.setdefault(s["title"], []).append(n)
        if s["words"] > args.max_words:
            warnings.append(f"slide {n}: {s['words']} visible words (> {args.max_words}): split it or move detail to speaker notes")
        if s["anims"] == 0:
            warnings.append(f"slide {n}: no data-a entrance animation")
    for t, ns in titles.items():
        if len(ns) > 1:
            warnings.append(f"duplicated title {t!r} on slides {ns}")
    if d.no_alt:
        warnings.append(f"{d.no_alt} <img> without alt text")
    for m in re.finditer(r"data:image/[a-z+]+;base64,([A-Za-z0-9+/=]+)", html):
        kb = len(m.group(1)) * 3 / 4 / 1024
        if kb > 1500:
            warnings.append(f"embedded image of {kb:,.0f} KB: compress it (JPEG q75-82, max 1600 px wide)")
    mb = path.stat().st_size / 1024 / 1024
    if mb > args.max_mb:
        warnings.append(f"deck is {mb:.1f} MB (> {args.max_mb} MB): compress or drop images")

    print(f"{path}: {len(d.slides)} slides, {mb:.2f} MB")
    print(f"{'#':>3}  {'words':>5}  {'anims':>5}  notes  title")
    for n, s in enumerate(d.slides, 1):
        print(f"{n:>3}  {s['words']:>5}  {s['anims']:>5}  {'yes' if s['notes'] else ' - ':>5}  {s['title'] or '(none)'}")
    for w in warnings:
        print(f"[WARN]  {w}")
    for e in errors:
        print(f"[ERROR] {e}")
    print(f"-> {len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
