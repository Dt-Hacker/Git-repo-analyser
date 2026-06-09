# Repository Structure Analysis and Visualisation System

A full-stack developer tool that scans a local repository, extracts file/folder structure, detects simple dependencies, calculates code metrics, and renders the result as an interactive React Flow graph. Clicking a file node asks the backend for a short AI explanation and shows it in the side panel.

## Project Structure

```text
backend/   FastAPI scanner, dependency parser, AI summary middleware
frontend/  React + Vite + React Flow visualisation app
```

## Where To Put API Keys

Create this file:

```text
backend/.env
```

Then add one of these keys:

```env
# For OpenAI summaries
OPENAI_API_KEY=put_your_openai_key_here

# Optional: choose a model
OPENAI_MODEL=gpt-4o-mini

# Or for Google Gemini summaries
GEMINI_API_KEY=put_your_gemini_key_here
GEMINI_MODEL=gemini-1.5-flash
```

If both OpenAI and Gemini keys are present, the backend uses OpenAI first.

## Run Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal, usually `http://localhost:5173`.

## Build Frontend

```powershell
cd frontend
npm run build
```

## API

- `POST /api/analyze`
  - Body: `{ "path": "C:/path/to/repo" }`
  - Returns graph nodes, edges, and metrics.
- `POST /api/summarize`
  - Body: `{ "path": "C:/path/to/file" }`
  - Returns a cached AI summary for the selected file.
- `GET /api/health`
  - Backend health check.
