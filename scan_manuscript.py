"""
Scan Rev5.docx for exact text of all errata items.
Prints paragraph number, full paragraph text, and matched snippet.
"""
from docx import Document

PAPER = "/Users/jaacabrera/Documents/Projects/Final Capstone/paper/COMPLETE_CAPSTONE_MANUSCRIPT_REVISED_FINAL_Rev5.docx"

SEARCH_TERMS = [
    "8.90",
    "1.80",
    "High-priority",
    "Low-priority",
    "Stacking Ensemble",
    "OOF ROC-AUC",
    "472,500",
    "472500",
    "330,000",
    "330000",
    "420%",
    "ranked second",
    "zero false negative",
    "commit record",
    "ten version",
    "five version",
    "one-tailed",
    "t-test",
    "4/50",
    "97.6%",
    ".995",
    "0.995",
    "49,241,250",
    "49241250",
    "Php 49",
    "47.5x",
    "forty-seven",
    "3 hidden",
    "hidden bug",
    "FH-847",
]

doc = Document(PAPER)

def get_all_paras(doc):
    """Yield (location, paragraph) for all paragraphs including table cells."""
    for i, para in enumerate(doc.paragraphs):
        yield f"para[{i}]", para
    for ti, table in enumerate(doc.tables):
        for ri, row in enumerate(table.rows):
            for ci, cell in enumerate(row.cells):
                for pi, para in enumerate(cell.paragraphs):
                    yield f"table[{ti}]row[{ri}]cell[{ci}]para[{pi}]", para

print("=" * 80)
print("MANUSCRIPT SCAN — Rev5.docx")
print("=" * 80)

found = {}
for loc, para in get_all_paras(doc):
    text = para.text
    if not text.strip():
        continue
    for term in SEARCH_TERMS:
        if term.lower() in text.lower():
            key = term
            if key not in found:
                found[key] = []
            found[key].append((loc, text.strip()[:300]))

for term in SEARCH_TERMS:
    hits = found.get(term, [])
    if hits:
        print(f"\n--- '{term}' ({len(hits)} hit(s)) ---")
        for loc, text in hits:
            print(f"  [{loc}]")
            print(f"  {repr(text)}")
    else:
        print(f"\n--- '{term}' — NOT FOUND ---")

print("\n" + "=" * 80)
print("SCAN COMPLETE")
print("=" * 80)
