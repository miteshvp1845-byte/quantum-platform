# Quantum Platform

An interactive quantum-algorithm learning platform with a Next.js frontend and a FastAPI backend powered by Qiskit Aer.

## Project structure

```text
quantum-platform/
├── apps/
│   ├── api/       # FastAPI API, Qiskit simulation, grading and tutor endpoints
│   └── web/       # Next.js frontend
├── .gitignore
└── README.md
```

## Requirements

- Node.js (LTS recommended) and npm
- Python 3.11 or newer
- Git

## Run locally

### 1. Start the backend

Open a terminal in the repository root:

```bash
cd apps/api
python -m venv .venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`, and the health endpoint is `http://127.0.0.1:8000/health`.

### 2. Start the frontend

Open a second terminal in the repository root:

```bash
cd apps/web
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

## Optional Gemini tutor configuration

The tutor endpoint can use Gemini for AI-generated hints. Without a key, the backend uses its built-in fallback hints.

To enable Gemini, create `apps/api/.env` and add:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Do not commit `.env` files or publish API keys. The repository `.gitignore` excludes environment files.

## Available commands

Frontend (run from `apps/web`):

```bash
npm run dev
npm run build
npm run start
```

Backend tests (run from `apps/api` with the virtual environment activated):

```bash
pytest
```

## Tech stack

- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic
- **Quantum simulation:** Qiskit and Qiskit Aer
- **Optional AI tutor:** Google Gemini API

## Notes

- Start the backend and frontend in separate terminals.
- The frontend API integration is configured for the local development origins `localhost:3000` and `127.0.0.1:3000` on the backend.
- Add screenshots, deployment instructions, and contribution guidelines as the project evolves.
