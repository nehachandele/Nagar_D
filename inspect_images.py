import docx

doc = docx.Document(r'C:\Users\nehac\Downloads\STQA_Report.docx')

print("Searching for images in paragraphs:")
img_idx = 0
for i, p in enumerate(doc.paragraphs):
    for r in p.runs:
        if 'graphic' in r._element.xml:
            img_idx += 1
            prev_t = doc.paragraphs[i-1].text.strip() if i > 0 else ""
            curr_t = p.text.strip()
            next_t = doc.paragraphs[i+1].text.strip() if i+1 < len(doc.paragraphs) else ""
            print(f"Image {img_idx} at P[{i}]:")
            print(f"  Prev: {prev_t[:80]}")
            print(f"  Curr: {curr_t[:80]}")
            print(f"  Next: {next_t[:80]}")
