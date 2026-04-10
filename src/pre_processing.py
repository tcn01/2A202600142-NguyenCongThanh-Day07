import re
import os
from docx import Document
import win32com.client

def clean_legal_text(raw_text):
    text = re.sub(r'\n\s*\n', '\n\n', raw_text)
    text = re.sub(r'[\t]+', ' ', text)

    patterns_to_remove = [
        r"CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM",
        r"Độc lập - Tự do - Hạnh phúc",
        r"BỘ TÀI CHÍNH",
        r"-+"
    ]

    for pattern in patterns_to_remove:
        text = re.sub(pattern, "", text)

    text = re.sub(r'(Điều \d+[:.])', r'\n### \1', text)
    text = re.sub(r'(Chương [IVXLCDM]+[:.])', r'\n## \1', text)

    return text.strip()


def convert_doc_to_docx(input_path):
    import os
    import win32com.client

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False

    input_path = os.path.abspath(input_path)  
    new_path = os.path.splitext(input_path)[0] + ".docx"

    doc = word.Documents.Open(input_path)
    doc.SaveAs(new_path, FileFormat=16)
    doc.Close()
    word.Quit()

    return new_path


def read_docx(file_path):
    doc = Document(file_path)
    return "\n".join([p.text for p in doc.paragraphs])


def read_txt(file_path):
    for enc in ["utf-8", "cp1258", "latin-1"]:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except:
            continue
    return None


def process_files(input_dir, output_dir):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    for filename in os.listdir(input_dir):
        file_path = os.path.join(input_dir, filename)

        # ====== CONVERT DOC ======
        if filename.endswith(".doc"):
            print(f"Converting: {filename}")
            try:
                file_path = convert_doc_to_docx(file_path)
                filename = filename + "x"  
            except Exception as e:
                print(f"Lỗi convert {filename}: {e}")
                continue

        if filename.endswith(".docx"):
            content = read_docx(file_path)

        elif filename.endswith(".txt"):
            content = read_txt(file_path)

        else:
            continue

        if not content:
            print(f"Không đọc được: {filename}")
            continue

        cleaned_content = clean_legal_text(content)
 
        new_filename = filename.replace(".txt", ".md").replace(".docx", ".md")
        output_path = os.path.join(output_dir, new_filename)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(cleaned_content)

        print(f"Đã xử lý: {new_filename}")


process_files("law_data", "processed/md")