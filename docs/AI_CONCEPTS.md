# AI Concepts Explained — VeriClause AI

This guide explains the core AI and software concepts behind VeriClause AI in simple English for technical interviews.

1. **Generative AI & LLMs:** Generative AI creates new content (text, code, summaries). An LLM (Large Language Model) like Llama 3.3 70B on Groq predicts text based on patterns learned during training.
2. **RAG (Retrieval-Augmented Generation):** Instead of relying on an LLM's memory, RAG retrieves relevant passages from your own PDF document and passes them to the LLM as grounded context.
3. **Why RAG is Needed:** LLMs do not know private or company-specific HR policies and can hallucinate (make up) leave numbers. RAG grounds answers in your actual policy.
4. **Document Chunking & Overlap:** A 5-page PDF is split into small ~180-token chunks so semantic search can pinpoint exact clauses. A 30-token overlap ensures sentences near chunk boundaries are not cut off from their context.
5. **Embeddings & Vectors:** An embedding converts text into a list of numbers (a vector) representing its meaning. `all-MiniLM-L6-v2` runs locally on CPU and maps each chunk to a 384-dimensional vector.
6. **ChromaDB & Semantic Similarity:** ChromaDB stores these vectors on disk. When you ask a question, it is also embedded, and ChromaDB finds the top 3 closest chunks using cosine distance.
7. **Why Two Agents (Answerer + Checker):** Even with the same LLM, separating generation from verification forces an independent audit of every number, condition, and page citation against the exact same 3 chunks.
8. **Revision Loop (Max 2 Rounds):** If the Checker spots an unsupported claim or invalid page number, it sends feedback to the Answerer to revise. Capping at 2 rounds prevents infinite loops.
9. **Hallucination Prevention:** By requiring inline citations, deterministic chunk/page validation, and safe abstention (`"This information is not available in the provided policy document."`), VeriClause AI minimizes fabricated rules.
