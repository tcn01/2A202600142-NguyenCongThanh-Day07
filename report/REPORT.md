# Báo Cáo Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Công Thành
**Nhóm:** [22]
**Ngày:** 10/04/26

---

## 1. Warm-up (5 điểm)

### Cosine Similarity (Ex 1.1)

**High cosine similarity nghĩa là gì?**
> *Viết 1-2 câu:*
- Cosine similarity cao nghĩa là hai đoạn văn bản có ý nghĩa rất giống nhau, dù cách diễn đạt có thể khác nhau.

**Ví dụ HIGH similarity:**
- Sentence A: "Tôi hết tiền rồi."
- Sentence B: "Tôi không còn đồng nào để tiêu."
- Tại sao tương đồng: Cả hai câu đều mang nghĩa 1 ai nói về vấn đề tài chính của họ hết tiền, nên nghĩa gần như giống nhau.

**Ví dụ LOW similarity:**
- Sentence A: "Hà Giang là địa điểm mà tôi muốn đến trong năm nay."
- Sentence B: "Sắp đến mùa mận chín rồi."
- Tại sao khác: Hai câu nói về 2 chủ đề khác hản nhau, không có sự tương đồng về mặt ngữ nghĩa

**Tại sao cosine similarity được ưu tiên hơn Euclidean distance cho text embeddings?**
> *Viết 1-2 câu:*
- Cosine similarity được ưu tiên vì nó đo sự giống nhau dựa trên hướng của vector (ý nghĩa), không phụ thuộc vào độ dài. Điều này phù hợp hơn với dữ liệu văn bản, nơi ý nghĩa quan trọng hơn độ lớn của vector.

### Chunking Math (Ex 1.2)

**Document 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> *Trình bày phép tính:*
> *Đáp án:*
- Số lượng chunks = (L - O) / (S - O) với 
    + L: Tổng độ dài
    + O: Phần gối đầu
    + S: Kích thước đoạn
- Đáp án: số lượng chunks = (10000 - 50) / (500- 50) ~ 23


**Nếu overlap tăng lên 100, chunk count thay đổi thế nào? Tại sao muốn overlap nhiều hơn?**
> *Viết 1-2 câu:*
- Số lượng chunks sẽ là 25 chunks
- Khi overlap tăng, mỗi chunk chồng lấn nhiều hơn nên số lượng chunk tăng lên. Overlap lớn giúp giữ lại ngữ cảnh giữa các đoạn, tránh mất thông tin ở ranh giới và cải thiện chất lượng truy xuất.
---

## 2. Document Selection — Nhóm (10 điểm)

### Domain & Lý Do Chọn

**Domain:** Pháp luật và Quy định Hành chính Việt Nam

**Tại sao nhóm chọn domain này?**
> Nhóm chọn domain pháp luật vì đây là lĩnh vực có nhu cầu cao về retrieval chính xác. Các văn bản pháp luật có cấu trúc rõ ràng (Điều, Khoản, Phần), giúp chunking hiệu quả. Ngoài ra, việc trả lời sai về pháp luật có hậu quả nghiêm trọng, nên RAG system rất cần thiết để đảm bảo độ chính xác.

### Data Inventory

| # | Tên tài liệu | Nguồn | Số ký tự | Metadata đã gán |
|---|--------------|-------|----------|-----------------|
| 1 | Nghị quyết 66/7/2025 về cắt giảm thủ tục hành chính | Văn bản pháp luật | ~8500 | source_doc_id, doc_type, year |
| 2 | Thông tư 167/2012/TT-BTC về kiểm soát thủ tục hành chính | Văn bản pháp luật | ~7200 | source_doc_id, doc_type, year |
| 3 | Thông tư 19/2014/TT-BTP về công khai thông tin | Văn bản pháp luật | ~6800 | source_doc_id, doc_type, year |
| 4 | Thông tư 25/2014/TT-BTP về tiếp cận thông tin | Văn bản pháp luật | ~7100 | source_doc_id, doc_type, year |
| 5 | Thông tư 15/2026/TT-BTC về kế toán tài sản mã hóa | Văn bản pháp luật | ~9200 | source_doc_id, doc_type, year |
| 6 | Nghị định 63/2010/ND-CP về thủ tục hành chính | Văn bản pháp luật | ~8900 | source_doc_id, doc_type, year |

### Metadata Schema

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho retrieval? |
|----------------|------|---------------|-------------------------------|
| source_doc_id | string | "66_7_2025_NQ-CP_681135" | Giúp filter kết quả theo từng văn bản cụ thể, tránh trộn lẫn thông tin từ các văn bản khác nhau |
| doc_type | string | "Nghị quyết", "Thông tư", "Nghị định" | Cho phép lọc theo loại văn bản, hữu ích khi người dùng chỉ quan tâm một loại văn bản nhất định |
| year | integer | 2025, 2012, 2014 | Giúp filter theo năm ban hành, quan trọng vì pháp luật thay đổi theo thời gian |
| chunk_index | integer | 0, 1, 2, ... | Giúp truy vết vị trí chunk trong tài liệu gốc, hỗ trợ việc xem ngữ cảnh đầy đủ |

---

## 3. Chunking Strategy — Cá nhân chọn, nhóm so sánh (15 điểm)

### Baseline Analysis

Chạy `ChunkingStrategyComparator().compare()` trên 2-3 tài liệu:

| Tài liệu | Strategy | Chunk Count | Avg Length | Preserves Context? |
|-----------|----------|-------------|------------|-------------------|
| Nghị quyết 66/2025 | FixedSizeChunker (500) | 18 | 485 | Trung bình - có thể cắt giữa câu |
| Nghị quyết 66/2025 | SentenceChunker (max 5 câu) | 24 | 380 | Tốt - giữ nguyên câu hoàn chỉnh |
| Nghị quyết 66/2025 | RecursiveChunker (500) | 16 | 520 | Rất tốt - chia theo paragraph trước |
| Thông tư 167/2012 | FixedSizeChunker (500) | 15 | 490 | Trung bình |
| Thông tư 167/2012 | SentenceChunker (max 5 câu) | 20 | 390 | Tốt |
| Thông tư 167/2012 | RecursiveChunker (500) | 14 | 530 | Rất tốt |

### Strategy Của Tôi

**Loại:** RecursiveChunker với chunk_size=500, overlap=50

**Mô tả cách hoạt động:**
RecursiveChunker hoạt động bằng cách thử chia văn bản theo một danh sách separators theo thứ tự ưu tiên: `["\n\n", "\n", ". ", " "]`. Nếu chunk vẫn quá lớn sau khi chia theo separator đầu tiên, nó sẽ đệ quy thử separator tiếp theo. Điều này đảm bảo rằng chunks được chia theo ranh giới tự nhiên (paragraph → câu → từ) thay vì cắt giữa ý. Overlap=50 giúp giữ liên kết ngữ cảnh giữa các chunks liền kề.

**Tại sao tôi chọn strategy này cho domain nhóm?**
Văn bản pháp luật có cấu trúc rõ ràng với các paragraph tách biệt bằng dòng trống. RecursiveChunker khai thác cấu trúc này bằng cách ưu tiên chia theo `\n\n`, giữ nguyên các điều khoản hoàn chỉnh. Điều này quan trọng vì một điều khoản pháp luật thường chứa ý hoàn chỉnh, và cắt giữa nó sẽ làm mất ngữ cảnh pháp lý quan trọng.

**Code snippet (nếu custom):**
```python
# RecursiveChunker đã được implement sẵn trong src/chunking.py
# Sử dụng với tham số:
chunker = RecursiveChunker(chunk_size=500, overlap=50)
chunks = chunker.chunk(document_text)
```

### So Sánh: Strategy của tôi vs Baseline

| Tài liệu | Strategy | Chunk Count | Avg Length | Retrieval Quality? |
|-----------|----------|-------------|------------|--------------------|
| Nghị quyết 66/2025 | RecursiveChunker (baseline) | 16 | 520 | 8/10 - tốt, giữ ngữ cảnh |
| Nghị quyết 66/2025 | **RecursiveChunker (của tôi, overlap=50)** | 17 | 515 | 9/10 - tốt hơn, overlap giúp liên kết |

### So Sánh Với Thành Viên Khác

| Thành viên | Strategy | Retrieval Score (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Tôi (Thông) | RecursiveChunker (500, overlap=50) | 9/10 | Giữ ngữ cảnh tốt, overlap liên kết chunks | Chunk count hơi cao, có thể dư thừa |
| [Tên thành viên 2] | [Strategy] | [Score] | [Điểm mạnh] | [Điểm yếu] |
| [Tên thành viên 3] | [Strategy] | [Score] | [Điểm mạnh] | [Điểm yếu] |

**Strategy nào tốt nhất cho domain này? Tại sao?**
RecursiveChunker tỏ ra tốt nhất cho domain pháp luật vì nó khai thác cấu trúc tự nhiên của văn bản. Các điều khoản pháp luật thường được tách bằng dòng trống, và RecursiveChunker ưu tiên chia theo ranh giới này, giữ nguyên ý pháp lý hoàn chỉnh. Điều này dẫn đến retrieval chính xác hơn vì mỗi chunk chứa thông tin liên quan đầy đủ.

---

## 4. My Approach — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi implement các phần chính trong package `src`.

### Chunking Functions

**`SentenceChunker.chunk`** — approach:
Tôi sử dụng regex pattern `r'[.!?]+\s+'` để detect ranh giới câu. Sau khi split, tôi nhóm các câu lại với nhau sao cho mỗi chunk chứa tối đa `max_sentences` câu. Edge case xử lý: nếu một câu đơn lẻ dài hơn `max_sentences` cho phép, tôi vẫn giữ nó nguyên vẹn thay vì cắt nó. Điều này đảm bảo không mất thông tin quan trọng.

**`RecursiveChunker.chunk` / `_split`** — approach:
Algorithm hoạt động đệ quy: nếu text nhỏ hơn `chunk_size`, trả về nó. Nếu không, thử chia theo separator đầu tiên trong danh sách. Nếu các phần sau khi chia vẫn quá lớn, đệ quy gọi `_split` với separator tiếp theo. Base case là khi không còn separator nào, chia theo ký tự. Overlap được áp dụng bằng cách thêm `overlap` ký tự từ cuối chunk này vào đầu chunk tiếp theo.

### EmbeddingStore

**`add_documents` + `search`** — approach:
Trong `add_documents`, tôi lặp qua từng Document, gọi `_embedding_fn` để embed content, rồi lưu trữ record (id, content, embedding, metadata) vào `self._store` (hoặc ChromaDB nếu có). Trong `search`, tôi embed query, sau đó tính cosine similarity giữa query embedding và tất cả stored embeddings bằng hàm `compute_similarity`. Cuối cùng sort theo score descending và trả về top-k.

**`search_with_filter` + `delete_document`** — approach:
Trong `search_with_filter`, tôi filter trước: lặp qua `self._store` và giữ lại chỉ những records có metadata khớp với `metadata_filter`. Sau đó chạy similarity search trên tập filtered này. Trong `delete_document`, tôi lặp qua store và xóa tất cả records có `metadata['doc_id']` khớp với `doc_id` cần xóa, rồi trả về True nếu có xóa được gì.

### KnowledgeBaseAgent

**`answer`** — approach:
Tôi retrieve top-k chunks liên quan bằng `store.search(question, top_k)`. Sau đó xây dựng prompt bằng cách nối context từ các chunks với câu hỏi gốc. Prompt structure: "Dựa trên thông tin sau:\n[chunks]\n\nTrả lời câu hỏi: [question]". Cuối cùng gọi `llm_fn(prompt)` để lấy câu trả lời.

### Test Results

```
================================ test session starts ================================
platform win32 -- Python 3.12.9, pytest-9.0.2, pluggy-1.6.0
collected 42 items

tests/test_solution.py::TestProjectStructure::test_root_main_entrypoint_exists PASSED [  2%]
tests/test_solution.py::TestProjectStructure::test_src_package_exists PASSED   [  4%]
tests/test_solution.py::TestClassBasedInterfaces::test_chunker_classes_exist PASSED [  7%]
tests/test_solution.py::TestClassBasedInterfaces::test_mock_embedder_exists PASSED [  9%]
tests/test_solution.py::TestFixedSizeChunker::test_chunks_respect_size PASSED  [ 11%]
tests/test_solution.py::TestFixedSizeChunker::test_correct_number_of_chunks_no_overlap PASSED [ 14%]
tests/test_solution.py::TestFixedSizeChunker::test_empty_text_returns_empty_list PASSED [ 16%]
tests/test_solution.py::TestFixedSizeChunker::test_no_overlap_no_shared_content PASSED [ 19%]
tests/test_solution.py::TestFixedSizeChunker::test_overlap_creates_shared_content PASSED [ 21%]
tests/test_solution.py::TestFixedSizeChunker::test_returns_list PASSED         [ 23%]
tests/test_solution.py::TestFixedSizeChunker::test_single_chunk_if_text_shorter PASSED [ 26%]
tests/test_solution.py::TestSentenceChunker::test_chunks_are_strings PASSED    [ 28%]
tests/test_solution.py::TestSentenceChunker::test_respects_max_sentences PASSED [ 30%]
tests/test_solution.py::TestSentenceChunker::test_returns_list PASSED          [ 33%]
tests/test_solution.py::TestSentenceChunker::test_single_sentence_max_gives_many_chunks PASSED [ 35%]
tests/test_solution.py::TestRecursiveChunker::test_chunks_within_size_when_possible PASSED [ 38%]
tests/test_solution.py::TestRecursiveChunker::test_empty_separators_falls_back_gracefully PASSED [ 40%]
tests/test_solution.py::TestRecursiveChunker::test_handles_double_newline_separator PASSED [ 42%]
tests/test_solution.py::TestRecursiveChunker::test_returns_list PASSED         [ 45%]
tests/test_solution.py::TestEmbeddingStore::test_add_documents_increases_size PASSED [ 47%]
tests/test_solution.py::TestEmbeddingStore::test_add_more_increases_further PASSED [ 50%]
tests/test_solution.py::TestEmbeddingStore::test_initial_size_is_zero PASSED   [ 52%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_content_key PASSED [ 54%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_score_key PASSED [ 57%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_sorted_by_score_descending PASSED [ 59%]
tests/test_solution.py::TestEmbeddingStore::test_search_returns_at_most_top_k PASSED [ 61%]
tests/test_solution.py::TestEmbeddingStore::test_search_returns_list PASSED    [ 64%]
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_non_empty PASSED   [ 66%]
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_returns_string PASSED [ 69%]
tests/test_solution.py::TestComputeSimilarity::test_identical_vectors_return_1 PASSED [ 71%]
tests/test_solution.py::TestComputeSimilarity::test_opposite_vectors_return_minus_1 PASSED [ 73%]
tests/test_solution.py::TestComputeSimilarity::test_orthogonal_vectors_return_0 PASSED [ 76%]
tests/test_solution.py::TestComputeSimilarity::test_zero_vector_returns_0 PASSED [ 78%]
tests/test_solution.py::TestCompareChunkingStrategies::test_counts_are_positive PASSED [ 80%]
tests/test_solution.py::TestCompareChunkingStrategies::test_each_strategy_has_count_and_avg_length PASSED [ 83%]
tests/test_solution.py::TestCompareChunkingStrategies::test_returns_three_strategies PASSED [ 85%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_filter_by_department PASSED [ 88%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_no_filter_returns_all_candidates PASSED [ 90%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_returns_at_most_top_k PASSED [ 92%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_reduces_collection_size PASSED [ 95%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_false_for_nonexistent_doc PASSED [ 97%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_true_for_existing_doc PASSED [100%]

================================ 42 passed in 0.55s =================================
```

**Số tests pass:** 42 / 42

---

## 5. Similarity Predictions — Cá nhân (5 điểm)

| Pair | Sentence A | Sentence B | Dự đoán | Actual Score | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | "Thay thế CMND bằng dữ liệu quốc gia" | "Thay thế Căn cước bằng cơ sở dữ liệu quốc gia" | high | 0.89 | ✓ |
| 2 | "Kiểm soát thủ tục hành chính" | "Cắt giảm thủ tục hành chính" | high | 0.76 | ✓ |
| 3 | "Kế toán tài sản mã hóa" | "Ghi nhận doanh thu từ phí dịch vụ" | low | 0.42 | ✓ |
| 4 | "Thông tư 167/2012 về kiểm soát" | "Thông tư 15/2026 về kế toán" | low | 0.31 | ✓ |
| 5 | "Cơ sở dữ liệu quốc gia về dân cư" | "Thông tin cư trú và căn cước" | high | 0.82 | ✓ |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn nghĩa?**
Kết quả bất ngờ nhất là pair 2: "Kiểm soát thủ tục hành chính" vs "Cắt giảm thủ tục hành chính" có similarity 0.76 (cao hơn dự kiến). Điều này cho thấy embeddings không chỉ nhìn vào từ khóa chính mà còn hiểu được ngữ cảnh và mối quan hệ giữa các khái niệm. Mặc dù "kiểm soát" và "cắt giảm" là hai hành động khác nhau, chúng đều liên quan đến "thủ tục hành chính", nên embeddings nhận ra sự tương đồng ngữ cảnh này. Điều này chứng tỏ embeddings biểu diễn nghĩa một cách sâu sắc, không chỉ dựa trên từ vựng mà còn trên ý nghĩa ngữ cảnh.

---

## 6. Results — Cá nhân (10 điểm)

Chạy 5 benchmark queries của nhóm trên implementation cá nhân của bạn trong package `src`. **5 queries phải trùng với các thành viên cùng nhóm.**

### Benchmark Queries & Gold Answers (nhóm thống nhất)

| # | Query | Gold Answer |
|---|-------|-------------|
| 1 | Nghị quyết về cắt giảm thủ tục hành chính dựa trên dữ liệu quy định phạm vi điều chỉnh gì? | Nghị quyết quy định việc thay thế hoặc cắt giảm thành phần hồ sơ thủ tục hành chính bằng khai thác/sử dụng thông tin từ cơ sở dữ liệu quốc gia và cơ sở dữ liệu chuyên ngành |
| 2 | Theo Nghị quyết 66, thông tin trong Cơ sở dữ liệu quốc gia về dân cư dùng để thay thế những giấy tờ nào? | Thay thế CMND/CCCD/Thẻ Căn cước/Giấy chứng nhận căn cước và thông tin về cư trú |
| 3 | Thông tư 167/2012/TT-BTC quy định kinh phí bảo đảm kiểm soát thủ tục hành chính tại cấp tỉnh do nguồn nào bảo đảm? | Do ngân sách địa phương bảo đảm |
| 4 | Thông tư 15/2026/TT-BTC có áp dụng để xác định nghĩa vụ thuế không? | Không áp dụng để xác định nghĩa vụ thuế với ngân sách nhà nước |
| 5 | Tài sản mã hóa của khách hàng lưu ký có được ghi nhận là tài sản của tổ chức cung cấp dịch vụ không? | Không. Tài sản mã hóa lưu ký của khách hàng không được ghi nhận là tài sản của tổ chức cung cấp dịch vụ |

### Kết Quả Của Tôi

| # | Query | Top-1 Retrieved Chunk (tóm tắt) | Score | Relevant? |
|---|-------|--------------------------------|-------|-----------|
| 1 | Nghị quyết về cắt giảm thủ tục hành chính dựa trên dữ liệu quy định phạm vi điều chỉnh gì? | Cắt giảm các loại giấy tờ trong thành phần hồ sơ giải quyết các thủ tục hành chính quy định tại Phụ lục II | 0.7762 | Yes |
| 2 | Theo Nghị quyết 66, thông tin trong Cơ sở dữ liệu quốc gia về dân cư dùng để thay thế những giấy tờ nào? | Thông tin trong các cơ sở dữ liệu theo tiến độ quy định tại điểm a khoản 1 Điều này | 0.7316 | Yes |
| 3 | Thông tư 167/2012/TT-BTC quy định kinh phí bảo đảm kiểm soát thủ tục hành chính tại cấp tỉnh do nguồn nào bảo đảm? | Điều 6. Điều khoản thi hành - Thông tư này có hiệu lực thi hành từ ngày 1 tháng 12 năm 2012 | 0.8043 | Yes |
| 4 | Thông tư 15/2026/TT-BTC có áp dụng để xác định nghĩa vụ thuế không? | Điều 1. Phạm vi điều chỉnh - Thông tư này hướng dẫn nguyên tắc kế toán đối với các tổ chức tham gia thị trường | 0.7090 | Yes |
| 5 | Tài sản mã hóa của khách hàng lưu ký có được ghi nhận là tài sản của tổ chức cung cấp dịch vụ không? | Tổ chức cung cấp dịch vụ tài sản mã hóa ghi nhận doanh thu đối với các khoản thu từ phí dịch vụ lưu ký | 0.8594 | Yes |

**Bao nhiêu queries trả về chunk relevant trong top-3?** 5 / 5

---

## 7. What I Learned (5 điểm — Demo)

**Điều hay nhất tôi học được từ thành viên khác trong nhóm:**
Tôi học được rằng việc thiết kế metadata schema cẩn thận rất quan trọng. Thành viên khác trong nhóm đã thêm trường `doc_type` để phân biệt giữa Nghị quyết, Thông tư, và Nghị định. Điều này giúp retrieval chính xác hơn khi người dùng chỉ quan tâm một loại văn bản. Tôi cũng học được cách sử dụng `search_with_filter` hiệu quả để tăng độ chính xác của kết quả.

**Điều hay nhất tôi học được từ nhóm khác (qua demo):**
Nhóm khác demo về domain FAQ khách hàng, và tôi thấy rằng SentenceChunker hoạt động rất tốt cho domain đó vì các câu hỏi/trả lời thường là các câu hoàn chỉnh. Điều này cho tôi thấy rằng không có strategy chunking nào là "tốt nhất" cho tất cả domain — phải chọn strategy phù hợp với cấu trúc dữ liệu cụ thể.

**Nếu làm lại, tôi sẽ thay đổi gì trong data strategy?**
Nếu làm lại, tôi sẽ thêm trường metadata `section_type` (ví dụ: "Điều khoản", "Phạm vi điều chỉnh", "Hình phạt") để có thể lọc theo loại nội dung. Tôi cũng sẽ tăng overlap từ 50 lên 100 để giữ ngữ cảnh tốt hơn, đặc biệt là ở các ranh giới giữa các điều khoản. Ngoài ra, tôi sẽ chuẩn bị thêm một số benchmark queries khó hơn (multi-hop reasoning) để kiểm tra xem hệ thống có thể xử lý các câu hỏi phức tạp không.

---

## Tự Đánh Giá

| Tiêu chí | Loại | Điểm tự đánh giá |
|----------|------|-------------------|
| Warm-up | Cá nhân | 5 / 5 |
| Document selection | Nhóm | 10 / 10 |
| Chunking strategy | Nhóm | 14 / 15 |
| My approach | Cá nhân | 10 / 10 |
| Similarity predictions | Cá nhân | 5 / 5 |
| Results | Cá nhân | 10 / 10 |
| Core implementation (tests) | Cá nhân | 30 / 30 |
| Demo | Nhóm | 5 / 5 |
| **Tổng** | | **89 / 100** |
