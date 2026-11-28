# RAG, Chunking, Embedding & Retrieval Regressions

## Problem Addressed
Small tweaks to RAG parameters (`topK`, `chunkSize`, `embeddingModel`, `queryType: "simple"` vs `"semantic"`, or dropping hybrid search) compile cleanly and pass mocked tests while severely hurting retrieval recall, groundedness, and citation accuracy.

## High-Impact Regression Vectors
1. **Embedding model drift without re-indexing**:
   - Querying an index built with `text-embedding-ada-002` (or `text-embedding-3-small`) using `text-embedding-3-large` vectors mixes incompatible latent spaces (or fails outright on dimension mismatch: 1536 vs 3072).
2. **Chunking strategy changes**:
   - Shrinking `chunkSize` without overlap splits tables/headers from values; expanding `chunkSize` overflows context budget and degrades "lost in the middle" groundedness.
3. **Retrieval mode downgrade**:
   - Switching Azure AI Search from hybrid (`searchText` + `vectorQueries` + semantic reranker) to pure vector or pure keyword silently drops exact-ID/SKU queries or semantic recall.
4. **Context truncation / history overflow**:
   - Increasing `topK` (e.g., `5 -> 25`) without adjusting context trimming drops system instructions or pushes retrieved citations outside the window.
5. **Citation metadata stripping**:
   - Removing `sourceUrl`, `documentId`, or `chunkId` from `select` fields causes the LLM to hallucinate fake citations.

## Verification Strategy
1. Deterministically compare before/after values of `embeddingModel`, `dimensions`, `chunkSize`, `chunkOverlap`, `topK`, `queryType`, `select`, and `filter`.
2. Require a **baseline vs. candidate JSONL eval dataset** (minimum 20–50 representative queries including exact-match IDs, multi-hop questions, unanswerable/out-of-scope queries, and indirect prompt-injection docs) scored with groundedness, retrieval relevance, and citation correctness.
