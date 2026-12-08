#!/usr/bin/env python3
"""Post-process the Hindi-answers docx for WPS compatibility (per toc.md):
1. footer PAGE fields -> explicit `PAGE \\* arabic \\* MERGEFORMAT`
2. remove empty <w:pgNumType/> emitted for the cover section
Usage: python3 patch_docx_footers.py <file.docx>
"""
import re
import shutil
import sys
import zipfile
import os

def main(path):
    tmp = path + ".tmp"
    changed = {"footer": 0, "pgnum": 0}
    with zipfile.ZipFile(path, "r") as zin, \
         zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.match(r"word/footer\d*\.xml$", item.filename):
                xml = data.decode("utf-8")
                xml, n = re.subn(
                    r"(<w:instrText[^>]*>)\s*PAGE\s*(</w:instrText>)",
                    r"\1 PAGE \\* arabic \\* MERGEFORMAT \2", xml)
                changed["footer"] += n
                data = xml.encode("utf-8")
            elif item.filename == "word/document.xml":
                xml = data.decode("utf-8")
                xml, n = re.subn(r"<w:pgNumType/>", "", xml)
                changed["pgnum"] += n
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, path)
    print(f"patched {path}: footer fields={changed['footer']}, empty pgNumType removed={changed['pgnum']}")

if __name__ == "__main__":
    main(sys.argv[1])
