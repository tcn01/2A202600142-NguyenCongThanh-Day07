from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        relevant_results = self.store.search(question, top_k=top_k)
        relevant_chunks = [res["content"] for res in relevant_results]
        context = "\n--------\n".join(relevant_chunks)
        prompt = f"""
        Sử dụng thông tin dưới đây để trả lời câu hỏi của người dùng.
        Nếu thông tin không có trong ngữ cảnh, hãy nói rằng bạn không biết, đừng cố tự tạo ra câu trả lời.
        NGỮ CẢNH:
        {context}

        CÂU HỎI: 
        {question}

        TRẢ LỜI:
        """
        response = self.llm_fn(prompt)
        return response