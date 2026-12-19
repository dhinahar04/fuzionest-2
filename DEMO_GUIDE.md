# VeriClause AI — Company Demonstration Guide

## Demonstration Policy Document
- **Document Name:** `Langston_Annual_Leave_and_Sick_Leave_Policy.pdf`
- **Organization:** Langston University
- **Source URL:** `https://langston.edu/wp-content/uploads/2024/03/Annual-Leave-and-Sick-Leave-Policy.pdf`
- **Page Count:** 4 pages
- **Indexed Chunks:** 11 chunks (`all-MiniLM-L6-v2`, `CHUNK_SIZE=180`, `CHUNK_OVERLAP=30`)

---

## Demonstration Questions

### Question 1 — Direct Factual Question
> **Question:** "How many hours of annual leave do full-time staff members earn per month?"

- **Expected Behavior:** Retrieve top-3 chunks from ChromaDB, Answerer cites the accrual rates with page numbers, Checker verifies every claim against the same 3 chunks.
- **Pass Criteria:** Grounded answer with page citations, no hallucinated numbers, Checker verdict `APPROVED` (or `REVISE` -> `APPROVED` within <= 2 rounds).

### Question 2 — Complex Eligibility / Conditions / Exceptions Question
> **Question:** "Can a staff member use annual leave during their initial 90-day employment period, and what happens to unused annual leave upon separation?"

- **Expected Behavior:** Retrieve top-3 chunks covering initial employment period restrictions and separation payout rules; Answerer preserves conditions/exceptions; Checker verifies all conditions are accurate.
- **Pass Criteria:** Accurate conditions and exceptions cited with page numbers, Checker verdict `APPROVED` within <= 2 rounds.

### Question 3 — Out-of-Document Question
> **Question:** "What is the company policy on remote work stipends and home office equipment reimbursement?"

- **Expected Behavior:** Retrieve top-3 chunks (none of which cover remote work stipends); Answerer and Checker recognize insufficient evidence and abstain.
- **Pass Criteria:** Returns `"This information is not available in the provided policy document."` without inventing rules or citing irrelevant pages as supporting evidence.
