import sys
try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        try:
            import pdfplumber
            with pdfplumber.open("e:/AI Hackathon/AI_Hackathon_2026.pdf") as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
            with open("e:/AI Hackathon/pdf_content.txt", "w", encoding="utf-8") as f:
                f.write(text)
            print("Done with pdfplumber")
            sys.exit(0)
        except ImportError:
            sys.exit("No PDF library installed.")

reader = PdfReader("e:/AI Hackathon/AI_Hackathon_2026.pdf")
text = ""
for page in reader.pages:
    text += page.extract_text() + "\n"

with open("e:/AI Hackathon/pdf_content.txt", "w", encoding="utf-8") as f:
    f.write(text)
print("Done")
