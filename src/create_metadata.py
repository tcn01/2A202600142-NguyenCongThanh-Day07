import re
import json
import os


def extract_metadata_from_text(text, filename):
    metadata = {
        "filename": filename,
        "doc_id": "Unknown",
        "authority": "Unknown",
        "date": "Unknown",
        "title": "Unknown",
        "topic": "Legal"
    }

    # ===== Normalize text =====
    clean_text = text.strip()
    lower_text = clean_text.lower()

    # 1. Số hiệu (robust hơn)
    doc_id_match = re.search(r"Số:\s*([\d]+\/[\dA-Z-]+)", clean_text, re.IGNORECASE)
    if doc_id_match:
        metadata["doc_id"] = doc_id_match.group(1)

    # 2. Cơ quan (linh hoạt hơn)
    head = clean_text[:500].upper()

    authorities = [
        "CHÍNH PHỦ",
        "BỘ TÀI CHÍNH",
        "BỘ CÔNG AN",
        "BỘ TƯ PHÁP",
        "QUỐC HỘI"
    ]

    for auth in authorities:
        if auth in head:
            metadata["authority"] = auth.title()
            break

    # 3. Ngày (hỗ trợ nhiều format hơn)
    date_patterns = [
        r"ngày\s*(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})",
        r"(\d{1,2})/(\d{1,2})/(\d{4})"
    ]

    for pattern in date_patterns:
        match = re.search(pattern, clean_text, re.IGNORECASE)
        if match:
            d, m, y = match.groups()
            metadata["date"] = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
            break

    # 4. Tiêu đề (fix lỗi xuống dòng)
    title_match = re.search(
        r"(THÔNG TƯ|NGHỊ ĐỊNH|LUẬT)\s*\n*\s*([^\n]+)",
        clean_text,
        re.IGNORECASE
    )
    if title_match:
        metadata["title"] = title_match.group(2).strip()

    # 5. Topic (mở rộng keyword)
    if "tài sản mã hóa" in lower_text or "crypto" in lower_text:
        metadata["topic"] = "Tài sản mã hóa"
    elif "thuế" in lower_text:
        metadata["topic"] = "Thuế"
    elif "ngân hàng" in lower_text:
        metadata["topic"] = "Ngân hàng"

    return metadata


def process_md_files(input_folder, output_folder):
    os.makedirs(output_folder, exist_ok=True)

    for filename in os.listdir(input_folder):
        if not filename.endswith(".md"):
            continue

        file_path = os.path.join(input_folder, filename)

        # đọc file
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            print(f"Lỗi đọc {filename}: {e}")
            continue

        # extract metadata
        metadata = extract_metadata_from_text(content, filename)

        # lưu JSON sang folder khác
        json_filename = filename.replace(".md", ".json")
        json_path = os.path.join(output_folder, json_filename)

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)

        print(f"Done: {json_filename}")


# ================= RUN =================
process_md_files(
    input_folder="processed/md",
    output_folder="processed/metadata"
)