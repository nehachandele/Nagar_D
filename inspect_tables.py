import docx

doc = docx.Document(r'C:\Users\nehac\Downloads\STQA_Report.docx')

print("=== ALL 9 TABLES ===")
for t_idx, table in enumerate(doc.tables):
    print(f"\n--- TABLE {t_idx}: {len(table.rows)} rows x {len(table.columns)} cols ---")
    for r_idx in range(min(4, len(table.rows))):
        row = table.rows[r_idx]
        vals = [c.text.strip().replace('\n', ' ') for c in row.cells]
        print(f"  Row {r_idx}: " + " | ".join(vals[:6]))

print("\n=== CHAPTER 7 PARAGRAPHS ===")
in_ch7 = False
for i, p in enumerate(doc.paragraphs):
    if "CHAPTER 7" in p.text.upper():
        in_ch7 = True
    if "CHAPTER 8" in p.text.upper():
        in_ch7 = False
    if in_ch7 and p.text.strip():
        print(f"[{i}] {p.text.strip()[:100]}")
