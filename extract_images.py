import zipfile
import os

docx_path = r'C:\Users\nehac\Downloads\STQA_Report.docx'
extract_dir = r'c:\Users\nehac\OneDrive\Desktop\Nagar_D\extracted_docx_images'
os.makedirs(extract_dir, exist_ok=True)

with zipfile.ZipFile(docx_path) as z:
    for name in z.namelist():
        if name.startswith('word/media/'):
            filename = os.path.basename(name)
            target = os.path.join(extract_dir, filename)
            with open(target, 'wb') as f:
                f.write(z.read(name))
            print(f"Extracted {filename} ({os.path.getsize(target)} bytes)")
