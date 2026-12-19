# VeriClause AI — 4–5 Minute Demonstration Script

**1. Introduction (30s)**
"Hello, I am presenting **VeriClause AI**, an intelligent HR policy assistant built with a two-agent Retrieval-Augmented Generation architecture. Unlike standard chatbots that can hallucinate company rules, VeriClause AI answers strictly from an uploaded 3–5 page policy PDF and independently verifies every claim before showing it to the user."

**2. Architecture & Ingestion (60s)**
"When a policy PDF is uploaded, PyMuPDF validates the file and extracts text page-by-page. We chunk the text into 180-token segments with 30-token overlap using the `all-MiniLM-L6-v2` tokenizer, generate embeddings locally on CPU, and persist them in ChromaDB."

**3. Live Demo — Supported Questions (90s)**
- *Question 1 (Direct):* Ask about annual leave entitlement. Point out the **Verified by Checker** badge, inline page citation, and click the citation to open the PDF modal at that exact page.
- *Question 2 (Conditional):* Ask about sick leave eligibility and approval requirements. Open the **Agents** tab in the right-hand inspector to show the Answerer's draft and Checker's verification.

**4. Live Demo — Unsupported Question (45s)**
- *Question 3 (Absent):* Ask *"Does this policy provide cryptocurrency salary bonuses?"* Show that the system safely abstains with `"This information is not available in the provided policy document."` instead of guessing.

**5. Conclusion (15s)**
"VeriClause AI demonstrates how combining semantic retrieval with an independent Checker agent makes enterprise AI transparent, auditable, and reliable. Thank you."
