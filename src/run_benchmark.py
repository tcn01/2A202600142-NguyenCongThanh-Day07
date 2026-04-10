import os
import sys

from dotenv import load_dotenv

from src.embeddings import (
    EMBEDDING_PROVIDER_ENV,
    LOCAL_EMBEDDING_MODEL,
    OPENAI_EMBEDDING_MODEL,
    LocalEmbedder,
    OpenAIEmbedder,
    _mock_embed,
)
from src.ingest import load_and_embed_all
from src.store import EmbeddingStore


BENCHMARK_CASES = [
    {
        "query": "Nghị quyết về cắt giảm thủ tục hành chính dựa trên dữ liệu quy định phạm vi điều chỉnh gì?",
        "gold_answer": (
            "Nghị quyết quy định việc thay thế hoặc cắt giảm thành phần hồ sơ thủ tục hành chính "
            "bằng khai thác/sử dụng thông tin từ cơ sở dữ liệu quốc gia và cơ sở dữ liệu chuyên ngành."
        ),
        "expected_source_doc_id": "66_7_2025_NQ-CP_681135",
        "metadata_filter": None,
    },
    {
        "query": "Theo Nghị quyết 66, thông tin trong Cơ sở dữ liệu quốc gia về dân cư dùng để thay thế những giấy tờ nào?",
        "gold_answer": (
            "Thay thế CMND/CCCD/Thẻ Căn cước/Giấy chứng nhận căn cước và thông tin về cư trú."
        ),
        "expected_source_doc_id": "66_7_2025_NQ-CP_681135",
        "metadata_filter": {"source_doc_id": "66_7_2025_NQ-CP_681135"},
    },
    {
        "query": "Thông tư 167/2012/TT-BTC quy định kinh phí bảo đảm kiểm soát thủ tục hành chính tại cấp tỉnh do nguồn nào bảo đảm?",
        "gold_answer": "Do ngân sách địa phương bảo đảm.",
        "expected_source_doc_id": "167_2012_TT-BTC_149305",
        "metadata_filter": {"source_doc_id": "167_2012_TT-BTC_149305"},
    },
    {
        "query": "Thông tư 15/2026/TT-BTC có áp dụng để xác định nghĩa vụ thuế không?",
        "gold_answer": "Không áp dụng để xác định nghĩa vụ thuế với ngân sách nhà nước.",
        "expected_source_doc_id": "15_2026_TT-BTC_696722",
        "metadata_filter": {"source_doc_id": "15_2026_TT-BTC_696722"},
    },
    {
        "query": "Tài sản mã hóa của khách hàng lưu ký có được ghi nhận là tài sản của tổ chức cung cấp dịch vụ không?",
        "gold_answer": (
            "Không. Tài sản mã hóa lưu ký của khách hàng không được ghi nhận là tài sản của tổ chức cung cấp dịch vụ."
        ),
        "expected_source_doc_id": "15_2026_TT-BTC_696722",
        "metadata_filter": {"source_doc_id": "15_2026_TT-BTC_696722"},
    },
]


def _configure_stdout_utf8() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _shorten(text: str, length: int = 120) -> str:
    compact = " ".join(text.split())
    if len(compact) <= length:
        return compact
    return compact[: length - 3] + "..."


def run_benchmark(top_k: int = 3) -> None:
    load_dotenv(override=False)
    provider = os.getenv(EMBEDDING_PROVIDER_ENV, "mock").strip().lower()
    if provider == "local":
        try:
            embedder = LocalEmbedder(model_name=os.getenv("LOCAL_EMBEDDING_MODEL", LOCAL_EMBEDDING_MODEL))
        except Exception:
            embedder = _mock_embed
    elif provider == "openai":
        try:
            embedder = OpenAIEmbedder(model_name=os.getenv("OPENAI_EMBEDDING_MODEL", OPENAI_EMBEDDING_MODEL))
        except Exception:
            embedder = _mock_embed
    else:
        embedder = _mock_embed
    
    print(f"Embedding backend: {getattr(embedder, '_backend_name', embedder.__class__.__name__)}")
    
    store = EmbeddingStore(embedding_fn=embedder)
    load_and_embed_all(store)

    print("\n## Benchmark Results")
    print("| # | Query | Top-1 Retrieved Chunk (tóm tắt) | Score | Relevant? |")
    print("|---|-------|----------------------------------|-------|-----------|")

    top3_hits = 0
    for index, case in enumerate(BENCHMARK_CASES, start=1):
        metadata_filter = case["metadata_filter"]

        if metadata_filter:
            results = store.search_with_filter(
                case["query"],
                top_k=top_k,
                metadata_filter=metadata_filter,
            )
        else:
            results = store.search(case["query"], top_k=top_k)

        if not results:
            print(f"| {index} | {case['query']} | (không có kết quả) | 0.0000 | No |")
            continue

        expected_source = case["expected_source_doc_id"]
        got_top3_relevant = any(
            (res.get("metadata") or {}).get("source_doc_id") == expected_source for res in results
        )
        if got_top3_relevant:
            top3_hits += 1

        top1 = results[0]
        top1_source = (top1.get("metadata") or {}).get("source_doc_id")
        relevant = "Yes" if top1_source == expected_source else "No"
        summary = _shorten(top1.get("content", ""))
        score = float(top1.get("score", 0.0))
        print(f"| {index} | {case['query']} | {summary} | {score:.4f} | {relevant} |")

    print(f"\nTop-3 recall: {top3_hits}/{len(BENCHMARK_CASES)}")


if __name__ == "__main__":
    _configure_stdout_utf8()
    run_benchmark()
