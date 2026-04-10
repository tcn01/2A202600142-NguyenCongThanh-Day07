# ingest.py
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.chunking import RecursiveChunker
from src.embeddings import (
    EMBEDDING_PROVIDER_ENV,
    LOCAL_EMBEDDING_MODEL,
    OPENAI_EMBEDDING_MODEL,
    LocalEmbedder,
    OpenAIEmbedder,
    _mock_embed,
)
from src.models import Document
from src.store import EmbeddingStore


def _configure_stdout_utf8() -> None:
    """
    Ensure Vietnamese text prints correctly on Windows terminals.
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        # Ignore if runtime does not support reconfigure.
        pass


def _load_metadata(metadata_path: Path) -> dict:
    if not metadata_path.exists():
        return {}

    try:
        with open(metadata_path, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_and_embed_all(
    store: EmbeddingStore,
    md_folder_path: str = "processed/md",
    metadata_folder_path: str = "processed/metadata",
    chunk_size: int = 500,
) -> None:
    md_dir = Path(md_folder_path)
    metadata_dir = Path(metadata_folder_path)
    chunker = RecursiveChunker(chunk_size=chunk_size)

    if not md_dir.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục markdown: {md_dir}")

    md_files = sorted([path for path in md_dir.iterdir() if path.suffix == ".md"])
    for md_file in md_files:
        with open(md_file, "r", encoding="utf-8") as file:
            content = file.read()

        if not content.strip():
            continue

        base_name = md_file.stem
        metadata_path = metadata_dir / f"{base_name}.json"
        metadata = _load_metadata(metadata_path)

        metadata.setdefault("filename", md_file.name)
        metadata.setdefault("source_doc_id", base_name)

        chunks = chunker.chunk(content)
        docs_to_add = [
            Document(
                id=f"{base_name}_p{i}",
                content=chunk,
                metadata={**metadata, "chunk_index": i},
            )
            for i, chunk in enumerate(chunks)
            if chunk.strip()
        ]

        if docs_to_add:
            store.add_documents(docs_to_add)

    print(
        f"Da nap xong du lieu tu {md_folder_path}. "
        f"So chunk trong store: {store.get_collection_size()}"
    )


if __name__ == "__main__":
    _configure_stdout_utf8()
    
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
    
    my_store = EmbeddingStore(embedding_fn=embedder)
    load_and_embed_all(my_store)

    demo_query = "Thông tin trên Cơ sở dữ liệu quốc gia về dân cư thay thế giấy tờ nào?"
    results = my_store.search(demo_query, top_k=3)
    print("\nTop-3 kết quả retrieval:")
    for idx, item in enumerate(results, start=1):
        preview = item["content"][:180].replace("\n", " ")
        print(f"{idx}. score={item['score']:.4f} | {preview}...")