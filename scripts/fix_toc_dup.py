#!/usr/bin/env python3
"""Remove the duplicated first TOC entry (the placeholder script injects the first
entry's hyperlink into the field-begin paragraph, which then renders twice).
Keeps the field structure (begin/instrText/separate) intact.
Usage: python3 fix_toc_dup.py <file.docx>
"""
import re
import shutil
import sys
import zipfile


def main(path):
    with zipfile.ZipFile(path, "r") as zin:
        xml = zin.read("word/document.xml").decode("utf-8")
        others = [(i, zin.read(i.filename)) for i in zin.infolist()
                  if i.filename != "word/document.xml"]

    paras = list(re.finditer(r"<w:p\b[^>]*>.*?</w:p>", xml, re.S))
    fixed = 0
    for m in paras:
        p = m.group(0)
        if 'w:fldCharType="begin"' in p and "<w:hyperlink" in p and "PAGEREF" in p:
            new_p = re.sub(r"<w:hyperlink[^>]*>.*?</w:hyperlink>", "", p, flags=re.S)
            if new_p != p:
                xml = xml[: m.start()] + new_p + xml[m.end():]
                fixed += 1
                break

    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, data in others:
            zout.writestr(info, data)
        zout.writestr("word/document.xml", xml.encode("utf-8"))
    shutil.move(tmp, path)
    print(f"fixed paragraphs: {fixed} -> {path}")


if __name__ == "__main__":
    main(sys.argv[1])
