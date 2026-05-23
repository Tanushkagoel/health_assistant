# Healthcare AI Appointment Assistant

An AI-powered healthcare front desk assistant with **LangGraph multi-agent routing**, **RAG retrieval**, **appointment booking tools**, and a **React chat UI** that visualizes tool execution.

## Features

- Multi-agent workflow: Router → Appointment / RAG / Document / Summary → Final response
- Tool calling: fetch slots, book/cancel/reschedule appointments, retrieve history, retrieve documents, summarize
- RAG pipeline with **ChromaDB** and open-source **`sentence-transformers/all-MiniLM-L6-v2`** embeddings
- FastAPI backend with Swagger docs at `/docs`
- Vite + React + Tailwind frontend with live tool execution cards
- Document/image upload analysis (prescription & lab report samples included)
- Multilingual responses when using an OpenAI-compatible LLM
- Docker Compose deployment

## Architecture

```mermaid
flowchart TD
    UI[Frontend Chat UI] --> API[FastAPI Backend]
    API --> Graph[LangGraph Workflow]
    Graph --> Router[Router Agent]
    Router --> Appt[Appointment Agent]
    Router --> RAG[RAG Agent]
    Router --> Doc[Document Agent]
    Router --> Sum[Summary Agent]
    Appt --> Tools[Appointment Tools]
    RAG --> Chroma[ChromaDB + MiniLM-L6-v2]
    Doc --> Uploads[PDF/Image Parser]
    Appt --> Final[Final Response]
    RAG --> Final
    Doc --> Final
    Sum --> Final
    Tools --> DB[(PostgreSQL/SQLite)]
```

## Project Structure

```
health_assistant_heatlh/
├── backend/          # FastAPI + LangGraph + RAG
├── frontend/         # Vite React UI
├── knowledge_base/   # FAQ, insurance policy, sample reports
├── docker-compose.yml
└── README.md
```

## Quick Start (Local)

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env   # optional: add OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: [http://localhost:5173](http://localhost:5173)

## Docker

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: [http://localhost:3000](http://localhost:3000)
- Backend: [http://localhost:8000/docs](http://localhost:8000/docs)

## Demo Flow

1. Ask: `What are diabetes symptoms?` → RAG agent retrieves FAQ context
2. Ask: `Book dermatologist appointment tomorrow` → fetch slots tool runs
3. Provide details: `Book for Emily Carter, phone 9876543210, slot 10:30 AM on 2026-05-24`
4. Upload `knowledge_base/sample_reports/sample_prescription.png` → document agent extracts medicines
5. Ask: `Summarize our conversation` → summary agent runs

## API Examples

### Chat

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What are flu symptoms?","phone":"9876543210","name":"Emily"}'
```

### Book Appointment

```bash
curl -X POST http://localhost:8000/appointments/book \
  -H "Content-Type: application/json" \
  -d '{
    "patient_name":"Emily Carter",
    "phone":"9876543210",
    "department":"dermatology",
    "appointment_date":"2026-05-24",
    "slot":"10:30 AM"
  }'
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | Optional LLM key (fallback mode works without it) |
| `OPENAI_MODEL` | Default `gpt-4o-mini` |
| `EMBEDDING_MODEL` | Default `sentence-transformers/all-MiniLM-L6-v2` |
| `DATABASE_URL` | SQLite by default, Postgres in Docker |
| `KNOWLEDGE_BASE_DIR` | Path to FAQ/documents |

## Sample Knowledge Base

- `knowledge_base/healthcare_faq.txt`
- `knowledge_base/insurance_policy.txt`
- `knowledge_base/sample_reports/sample_lab_report.txt`
- `knowledge_base/sample_reports/sample_prescription.png`

## Tech Stack

| Layer | Choice |
|-------|--------|
| Backend | FastAPI |
| Agents | LangGraph |
| RAG | LangChain + ChromaDB |
| Embeddings | all-MiniLM-L6-v2 (open source) |
| DB | SQLite (local) / PostgreSQL (Docker) |
| Frontend | Vite + React + Tailwind |

## Notes

- Without `OPENAI_API_KEY`, the assistant uses deterministic fallback responses while still executing tools and RAG retrieval.
- Add your OpenAI key in `.env` for natural multilingual answers and richer document analysis.
