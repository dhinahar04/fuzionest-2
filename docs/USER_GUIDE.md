# VeriClause AI — User Guide (macOS)

## Prerequisites
- macOS with Python 3.11+ and Node.js 18+
- A free Groq API key from https://console.groq.com

## Step-by-Step Setup
1. **Backend:**
   ```bash
   cd backend
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
   Open `backend/.env` and set `GROQ_API_KEY=your_key_here`.
   Start the server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend:**
   ```bash
   cd frontend
   cp .env.example .env
   npm install
   npm run dev
   ```
3. **Using the App:**
   - Open `http://localhost:5173`.
   - Click **Document Library** (or **Upload Policy PDF**) and upload a 3–5 page text-based HR/leave policy PDF.
   - Ask a question in the chat bar.
   - Click any **Page X** citation badge to open the PDF at that exact page alongside the supporting chunk.
   - Use the right-hand **Evidence & Verification** panel to inspect the top 3 chunks, the Answerer–Checker conversation, and claim-by-claim checks.
