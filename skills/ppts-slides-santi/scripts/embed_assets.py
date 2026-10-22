#!/usr/bin/env python3
"""Inline local images into a deck so it stays ONE portable HTML file.

Replaces <img src="images/x.jpg">, src="./x.svg" and CSS url(images/x.png) (in style attributes and <style>
blocks) with base64 data URIs. Remote URLs and existing data URIs are left untouched. Compress images first:
    sips -Z 1600 -s format jpeg -s formatOptions 80 in.png --out out.jpg          (macOS)
    ffmpeg -i in.png -vf scale='min(1600,iw)':-2 -q:v 3 out.jpg                   (anywhere)

Usage: python3 embed_assets.py deck.html [out.html]     (default: overwrite deck.html after a .bak copy)
"""
import base64
import mimetypes
import re
import shutil
import sys
from pathlib import Path

WARN_KB = 800


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    src = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else src
    html = src.read_text(encoding="utf-8")
    base = src.parent
    done, missing = {}, []

    def data_uri(ref):
        if ref in done:
            return done[ref]
        p = (base / ref).resolve()
        if not p.is_file():
            missing.append(ref)
            return None
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        raw = p.read_bytes()
        kb = len(raw) / 1024
        if kb > WARN_KB:
            print(f"[WARN] {ref}: {kb:,.0f} KB, compress it before embedding")
        done[ref] = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
        return done[ref]

    def keep(ref):
        # remote, inline or JavaScript-built references stay as they are
        return ref.startswith(("data:", "http:", "https:", "//", "#")) or any(c in ref for c in "'+ ")

    def sub_attr(m):
        ref = m.group(2)
        if keep(ref):
            return m.group(0)
        uri = data_uri(ref)
        return m.group(0) if uri is None else f'{m.group(1)}"{uri}"'

    def sub_url(m):
        ref = m.group(2)
        if keep(ref):
            return m.group(0)
        uri = data_uri(ref)
        return m.group(0) if uri is None else f"url({m.group(1)}{uri}{m.group(1)})"

    html = re.sub(r'(<(?:img|source)\b[^>]*?\bsrc=)"([^"]+)"', sub_attr, html)
    html = re.sub(r"""url\((['"]?)([^)'"]+)\1\)""", sub_url, html)
    if out == src:
        shutil.copy2(src, src.with_suffix(src.suffix + ".bak"))
    out.write_text(html, encoding="utf-8")
    size = out.stat().st_size / 1024 / 1024
    print(f"embedded {len(done)} file(s) into {out} ({size:.2f} MB)")
    for m in missing:
        print(f"[WARN] not found, left as is: {m}")


if __name__ == "__main__":
    main()
