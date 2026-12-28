import docx
import zipfile
import os

doc = docx.Document(r'C:\Users\nehac\Downloads\STQA_Report.docx')

print("=== TOTAL PARAGRAPHS:", len(doc.paragraphs))
print("=== TOTAL TABLES:", len(doc.tables))

with open("doc_full_text.txt", "w", encoding="utf-8") as out:
    for i, p in enumerate(doc.paragraphs):
        out.write(f"[{i}] {p.text}\n")

print("Saved full text to doc_full_text.txt")
