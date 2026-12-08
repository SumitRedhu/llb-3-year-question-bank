#!/usr/bin/env python3
"""Split the two scanned question-paper PDFs into 3-Year LLB only PDFs.

Every included paper is a question paper that 3-Year LL.B. (Hons.) students sat:
either explicitly 'Common with LL.B. (Hons.) 3 Year Course' or (none needed here)
an explicit 3-Year-only header. Papers headed 5-Year without a Common note are dropped.
Duplicate scans of the same paper are included once.
"""
import csv
import os

from pypdf import PdfReader, PdfWriter

UPLOAD = "/home/z/my-project/upload"
DL = "/home/z/my-project/download"

SOURCES = {
    "May 2025": "LLB 5 Year _ 3 Year May 2025.pdf",
    "Nov 2025": "LLB 5 Year _ 3 Year Nov 2025.pdf",
}

OUT = {
    "May 2025": "LLB 3 Year May 2025.pdf",
    "Nov 2025": "LLB 3 Year Nov 2025.pdf",
}

# (serial, subject, paper code, 3Yr sem, 5Yr sem label, [source pages 1-indexed], remarks)
MAY_PAPERS = [
    ("9658", "Financial Market Regulations", "1005/1794/1594", "6th", "10th",
     [38, 39, 40], "duplicate copy at source pages 87-89 not repeated"),
    ("9633", "Information Technology (Cyber Law)", "606/1731/1531", "2nd", "6th",
     [51, 52], ""),
    ("9632", "Right to Information Law", "605", "2nd", "6th", [53, 54], ""),
    ("9631", "Public International Law", "604/1742/1542", "2nd", "6th", [55, 56], ""),
    ("9630", "Constitutional Law of India-II", "603/1735/1532", "2nd", "6th", [57, 58], ""),
    ("9629", "Family Law-II", "602", "2nd", "6th", [59, 60], ""),
    ("9628", "Special Contract", "601/1711/1511", "2nd", "6th", [61, 62], ""),
    ("9641", "Law of Evidence", "801/1771/1571", "4th", "8th", [63, 64, 65], ""),
    ("9643", "Labour and Industrial Law-II", "803/1773/1573", "4th", "8th",
     [66, 68], "duplicate scan of header page (source page 67) skipped"),
    ("9644", "Property Law", "804/1774/1574", "4th", "8th", [69, 70], ""),
    ("9646", "Penology and Victimology", "806/1782/1582", "4th", "8th", [71, 72], ""),
    ("9647", "Civil Procedure Code and Limitation", "901/1783/1583", "5th", "9th",
     [77, 78], ""),
    ("9648", "Drafting, Pleading and Conveyancing", "902/1784/1584", "5th", "9th",
     [79, 80], ""),
    ("9650-A", "Law of Corporate Finance", "904/1765", "5th", "9th", [81, 82], ""),
    ("9651", "Private International Law", "905", "5th", "9th", [83, 84], ""),
    ("9653", "Insurance Law", "907", "5th", "9th", [85, 86], ""),
    ("9656", "Interpretation of Statutes and Principles of Legislation", "1003/1793/1593",
     "6th", "10th", [90, 91], ""),
    ("9655", "Intellectual Property Law", "1002/1792/1592", "6th", "10th", [92, 93], ""),
    ("9654-A", "Land Laws, Tenancy and Panchayat Laws", "1001-A/1791", "6th", "10th",
     [94, 95], ""),
]

NOV_PAPERS = [
    ("9621", "Law of Contract", "501/1702/1502", "1st", "5th", [50, 51, 52], ""),
    ("9622", "Family Law-I", "502/1712/1512", "1st", "5th", [53, 54, 55, 56], ""),
    ("9623", "Law of Crimes", "503/1733/1533", "1st", "5th", [57, 58, 59], ""),
    ("9624", "Constitutional Law of India", "504/1722/1522", "1st", "5th", [60, 61, 62], ""),
    ("9625", "Law of Torts", "505/1701/1501", "1st", "5th", [63, 64, 65], ""),
    ("9626", "Professional Ethics and Professional Accounting System", "506", "1st", "5th",
     [66, 67, 68], ""),
    ("9627", "Company Law", "507/1741/1541", "1st", "5th", [69, 70, 71], ""),
    ("9636-A", "Administrative Law (w.e.f. Dec.-13)", "703/1753", "3rd", "7th",
     [78, 79, 80], ""),
    ("9637-A", "Competition Law (w.e.f. Dec.-13)", "704/1754", "3rd", "7th",
     [81, 82, 83], ""),
    ("9638-A", "Principles of Taxation Law (w.e.f. Dec.-2018)", "705-A/1761", "3rd", "7th",
     [84, 85, 86], ""),
    ("9639", "Labour and Industrial Law-I", "706/1762/1562", "3rd", "7th",
     [87, 88, 89], ""),
    ("9640", "Banking Law including Negotiable Instruments Act", "707/1764/1564", "3rd",
     "7th", [90, 91, 92], ""),
    ("9647", "Civil Procedure Code and Limitation", "901/1783/1583", "5th", "9th",
     [99, 100, 101], ""),
    ("9648", "Drafting, Pleadings and Conveyancing", "902/1784/1584", "5th", "9th",
     [102, 103, 104], ""),
    ("9649", "Alternate Dispute Resolution Systems (ADR)", "903/1785/1585", "5th", "9th",
     [105, 106, 107], ""),
    ("9653", "Insurance Law", "907/1743/1543", "5th", "9th", [108, 109], ""),
    ("9650-A", "Law of Corporate Finance (w.e.f. Dec.-2013)", "904/1765", "5th", "9th",
     [110, 111, 112, 113], ""),
    ("9651", "Private International Law", "905", "5th", "9th", [114, 115, 116], ""),
    ("9654-A", "Land Law, Tenancy and Panchayat Laws (w.e.f. May-2019)", "1001-A/1791",
     "6th", "10th", [117, 118, 119], ""),
    ("9655", "Intellectual Property Law", "1002/1792/1592", "6th", "10th",
     [120, 121, 122, 123], ""),
    ("9656", "Interpretation of Statutes and Principles of Legislation", "1003/1793/1593",
     "6th", "10th", [124, 125, 126], ""),
    ("9658-A", "Financial Market Regulations (w.e.f. Dec.-2013)", "1005/1794/1594", "6th",
     "10th", [127, 128, 129, 130], ""),
]

PAPERS = {"May 2025": MAY_PAPERS, "Nov 2025": NOV_PAPERS}


def main():
    os.makedirs(DL, exist_ok=True)
    index_rows = []

    for session, papers in PAPERS.items():
        src = os.path.join(UPLOAD, SOURCES[session])
        reader = PdfReader(src)
        n_src = len(reader.pages)
        writer = PdfWriter()

        out_page = 0
        for serial, subject, code, sem3, sem5, pages, remarks in papers:
            first_out = out_page + 1
            for p in pages:
                if not (1 <= p <= n_src):
                    raise ValueError(f"{session}: page {p} out of range")
                writer.add_page(reader.pages[p - 1])
                out_page += 1
            writer.add_outline_item(
                f"3Y-{sem3} Sem | {subject} (Paper {serial})", first_out - 1
            )
            src_pages = (
                f"{pages[0]}" if len(pages) == 1 else f"{pages[0]}-{pages[-1]}"
            )
            # compact display for non-contiguous page lists
            if pages != list(range(pages[0], pages[-1] + 1)):
                src_pages = ", ".join(str(p) for p in pages)
            index_rows.append({
                "Session": session,
                "3-Year Semester": sem3,
                "Question Paper No.": serial,
                "Subject": subject,
                "Paper Code": code,
                "5-Year Semester (as printed)": sem5,
                "Source pages (original file)": src_pages,
                "Pages in this PDF": f"{first_out}-{out_page}" if out_page > first_out else str(first_out),
                "Remarks": remarks,
            })

        writer.add_metadata({
            "/Title": f"LL.B. (Hons.) 3 Year Course Question Papers - {session}",
            "/Subject": "Separated 3-Year LLB question papers (papers common with the "
                        "5-Year course as marked on the question paper headers)",
            "/Creator": "page extraction from the combined scan",
        })
        out_path = os.path.join(DL, OUT[session])
        with open(out_path, "wb") as f:
            writer.write(f)
        print(f"{out_path}: {out_page} pages, {len(papers)} papers (source {n_src} pages)")

    csv_path = os.path.join(DL, "LLB 3 Year Papers Index.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(index_rows[0].keys()))
        w.writeheader()
        w.writerows(index_rows)
    print(f"{csv_path}: {len(index_rows)} rows")


if __name__ == "__main__":
    main()
