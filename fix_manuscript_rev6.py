"""
Fix Rev5.docx → Rev6.docx
Applies 2 remaining manuscript corrections:
  1. Abstract para[137]: OOF → Held-Out Test for Stacking AUC comparison
  2. Table 4.7 (table[13]) row[1] cell[7]: ₱472,500/hr → ₱236,250/hr
"""
import shutil
from docx import Document

SRC = "/Users/jaacabrera/Documents/Projects/Final Capstone/paper/COMPLETE_CAPSTONE_MANUSCRIPT_REVISED_FINAL_Rev5.docx"
DST = "/Users/jaacabrera/Documents/Projects/Final Capstone/paper/COMPLETE_CAPSTONE_MANUSCRIPT_REVISED_FINAL_Rev6.docx"

# Safety: backup (Rev5 backup already exists, but let's keep the source untouched)
doc = Document(SRC)

FIXES = [
    # (description, old_text, new_text)
    (
        "Abstract: Stacking OOF → Held-Out Test AUC label",
        "Stacking Ensemble OOF ROC-AUC of 0.9914",
        "Stacking Ensemble Held-Out Test ROC-AUC of 0.9914",
    ),
    (
        "Table 4.7 W=20 composition: value density ₱472,500/hr → ₱236,250/hr",
        "₱472,500/hr",
        "₱236,250/hr",
    ),
]


def replace_in_runs(para, old_text, new_text):
    """Replace old_text with new_text within a paragraph, handling multi-run spans."""
    # Try simple per-run replacement first
    for run in para.runs:
        if old_text in run.text:
            run.text = run.text.replace(old_text, new_text)
            return True

    # Cross-run case: reconstruct full text, do replacement, put in first run
    full = "".join(r.text for r in para.runs)
    if old_text not in full:
        return False
    new_full = full.replace(old_text, new_text)
    if para.runs:
        para.runs[0].text = new_full
        for run in para.runs[1:]:
            run.text = ""
    return True


def apply_fix(doc, old_text, new_text):
    total = 0
    # Paragraphs
    for para in doc.paragraphs:
        if old_text in para.text:
            if replace_in_runs(para, old_text, new_text):
                total += 1
    # Tables (including nested)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if old_text in para.text:
                        if replace_in_runs(para, old_text, new_text):
                            total += 1
    return total


print("Applying manuscript fixes to Rev6.docx...\n")
for desc, old, new in FIXES:
    count = apply_fix(doc, old, new)
    status = f"  {count} replacement(s)" if count else "  NOT FOUND — check text"
    print(f"[{desc}]")
    print(f"  OLD: {old!r}")
    print(f"  NEW: {new!r}")
    print(status)
    print()

doc.save(DST)
print(f"Saved: {DST}")

# Verify
verify = Document(DST)

print("\nVERIFICATION:")
# Check abstract
para137 = verify.paragraphs[137].text
if "Stacking Ensemble Held-Out Test ROC-AUC of 0.9914" in para137:
    print("  ✓ Abstract: Stacking Held-Out Test AUC label CORRECT")
elif "Stacking Ensemble OOF ROC-AUC of 0.9914" in para137:
    print("  ✗ Abstract: Stacking OOF AUC label still present — FIX FAILED")
else:
    print("  ? Abstract: could not find the stacking AUC snippet — check manually")

# Check table 13 row 1 cell 7
tbl13 = verify.tables[13]
cell_text = tbl13.rows[1].cells[7].text
if "₱236,250/hr" in cell_text:
    print("  ✓ Table 4.7 W=20 composition: ₱236,250/hr CORRECT")
elif "₱472,500/hr" in cell_text:
    print("  ✗ Table 4.7 W=20 composition: ₱472,500/hr still present — FIX FAILED")
else:
    print(f"  ? Table 4.7 W=20 cell text: {cell_text!r}")
