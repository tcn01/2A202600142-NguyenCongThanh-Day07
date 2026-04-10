from __future__ import annotations

from typing import Any, Callable
import math
from .chunking import _dot, compute_similarity
from .embeddings import _mock_embed
from .models import Document


class EmbeddingStore:
    """
    A vector store for text chunks.

    Tries to use ChromaDB if available; falls back to an in-memory store.
    The embedding_fn parameter allows injection of mock embeddings for tests.
    """

    def __init__(
        self,
        collection_name: str = "documents",
        embedding_fn: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._embedding_fn = embedding_fn or _mock_embed
        self._collection_name = collection_name
        self._use_chroma = False
        self._store: list[dict[str, Any]] = []
        self._collection = None
        self._next_index = 0

        try:
            import chromadb  # noqa: F401

            client = chromadb.Client()
            self._collection = client.get_or_create_collection(name=collection_name)
            self._use_chroma = True
        except Exception:
            self._use_chroma = False
            self._collection = None

    def _make_record(self, doc: Document) -> dict[str, Any]:
        return {
            "id": doc.id or f"chunk_{self._next_index}",
            "content": doc.content,
            "embedding": self._embedding_fn(doc.content),
            "metadata": {
                **(doc.metadata or {}),
                "doc_id": doc.id # BẮT BUỘC: Lưu lại ID gốc vào metadata để xóa sau này
            }
        }
        
    def _search_records(self, query: str, records: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        scored_records = []
        for rec in records:
            score = compute_similarity(query, rec["embedding"])
            scored_records.append({**rec, "score": score})
        
        scored_records.sort(key=lambda x: x["score"], reverse=True)
        return scored_records[:top_k]
    
    def add_documents(self, docs: list[Document]) -> None:
        """
        Embed each document's content and store it.

        For ChromaDB: use collection.add(ids=[...], documents=[...], embeddings=[...])
        For in-memory: append dicts to self._store
        """
        if self._use_chroma:
            ids = []
            documents = []
            embeddings = []
            metadatas = []
            
            for doc in docs:
                rec = self._make_record(doc)
                ids.append(rec["id"])
                documents.append(rec["content"])
                embeddings.append(rec["embedding"])
                metadatas.append(rec["metadata"])
                self._next_index += 1
            
            self._collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
        else:
            for doc in docs:
                self._store.append(self._make_record(doc))
                self._next_index += 1
                
    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Find the top_k most similar documents to query.

        For in-memory: compute dot product of query embedding vs all stored embeddings.
        """
        query_embedding = self._embedding_fn(query)
        
        if self._use_chroma:
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            # Format lại kết quả của Chroma cho giống cấu trúc in-memory
            formatted = []
            for i in range(len(results['ids'][0])):
                formatted.append({
                    "id": results['ids'][0][i],
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "score": results['distances'][0][i] # Lưu ý: Chroma thường trả về distance
                })
            return formatted
        
        return self._search_records(query_embedding, self._store, top_k)
    def get_collection_size(self) -> int:
        """Return the total number of stored chunks."""
        if self._use_chroma:
            return self._collection.count()
        return len(self._store)
    
    def search_with_filter(self, query: str, top_k: int = 3, metadata_filter: dict = None) -> list[dict]:
        """
        Search with optional metadata pre-filtering.

        First filter stored chunks by metadata_filter, then run similarity search.
        """
        query_embedding = self._embedding_fn(query)
        
        if self._use_chroma:
            # ChromaDB hỗ trợ tham số 'where' để lọc metadata
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=metadata_filter
            )
            # (Phần format kết quả tương tự hàm search bên trên...)
            return results # Rút gọn minh họa
            
        # Lọc thủ công cho In-memory
        filtered_records = self._store
        if metadata_filter:
            filtered_records = [
                rec for rec in self._store 
                if all(rec["metadata"].get(k) == v for k, v in metadata_filter.items())
            ]
            
        return self._search_records(query_embedding, filtered_records, top_k)
    
    def delete_document(self, doc_id: str) -> bool:
        """
        Remove all chunks belonging to a document.

        Returns True if any chunks were removed, False otherwise.
        """
        if self._use_chroma:
            try:
                # Kiểm tra số lượng trước khi xóa
                count_before = self._collection.count()
                
                # Xóa dựa trên metadata filter
                self._collection.delete(where={"doc_id": doc_id})
                
                # Kiểm tra xem có sự thay đổi số lượng không
                return self._collection.count() < count_before
            except Exception:
                return False
        else:
            initial_len = len(self._store)
            
            # Lọc lại store, chỉ giữ lại những bản ghi KHÔNG khớp doc_id
            self._store = [
                rec for rec in self._store 
                if rec.get("metadata", {}).get("doc_id") != doc_id
            ]
            
            return len(self._store) < initial_len