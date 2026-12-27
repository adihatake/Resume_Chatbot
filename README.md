# Resume Chatbot

A personal website backend with an AI chat feature that answers questions about your professional background, experience, projects, and interests. Built with Google ADK, FastAPI, Firestore, and Vertex AI — deployed on GCP Cloud Run.

## How It Works

Documents about you (CV, bio, projects, interests) are chunked, embedded, and stored in Firestore. When a visitor asks a question, the ADK agent uses a Firestore MCP server to search those documents by meaning and returns a grounded answer using Gemini.

```
documents/
    ↓  scripts/ingest.py
Firestore (chunks + 768-dim vectors)
    ↑  search by cosine similarity
mcp_server/  ←→  resume_chatbot/agent.py (Gemini via ADK)
                        ↑
                 app/main.py (FastAPI)
                        ↑
                    Browser /chat
```

## Stack

| Layer | Technology |
|---|---|
| AI agent | Google ADK + Gemini 2.0 Flash |
| Tool protocol | MCP (stdio transport) |
| Vector store | Firestore (native KNN search) |
| Embeddings | Vertex AI `text-embedding-004` |
| API | FastAPI on Cloud Run |

## Project Structure

```
resume_chatbot/
├── resume_chatbot/         # ADK agent
│   ├── agent.py            # Agent definition + MCP tool connection
│   └── __init__.py
├── mcp_server/             # MCP server (Firestore tools)
│   ├── server.py           # FastMCP server, exposes search_documents tool
│   ├── firestore_client.py # Firestore read/write + vector search
│   ├── embeddings.py       # Vertex AI text-embedding-004 wrapper
│   └── __init__.py
├── app/
│   └── main.py             # FastAPI /chat endpoint
├── scripts/
│   └── ingest.py           # One-time document ingestion into Firestore
├── documents/              # Your personal documents (PDF, MD, TXT)
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Prerequisites

- GCP project with billing enabled
- APIs enabled: **Vertex AI**, **Firestore**, **Cloud Run**
- Firestore database created in **Native mode**

## Setup

### 1. Configure environment

```bash
cp .env.example .env
```

Fill in `.env`:

```
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_GENAI_USE_VERTEXAI=TRUE
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Authenticate (local only — skip in Cloud Shell)

```bash
gcloud auth application-default login
```

### 4. Create the Firestore vector index (one-time)

```bash
gcloud alpha firestore indexes composite create \
  --project=YOUR_PROJECT \
  --collection-group=knowledge_base \
  --query-scope=COLLECTION \
  --field-config=vector-config='{"dimension":"768","flat":{}}',field-path=embedding
```

This takes 1–2 minutes to provision.

### 5. Add your documents

Fill in the placeholder files in `documents/`:

| File | Contents |
|---|---|
| `documents/bio.md` | Personal background, education, contact |
| `documents/projects.md` | Project descriptions with tech stack and outcomes |
| `documents/interests.md` | Hobbies, what you're learning, books |

Any PDF, Markdown, or plain text file added to `documents/` will be picked up automatically.

### 6. Ingest documents into Firestore

```bash
python -m scripts.ingest
```

Re-run this any time you update or add documents. Existing chunks for a file are cleared and replaced.

## Running Locally

**With the ADK dev UI** (recommended for testing):

```bash
adk web
# opens at localhost:8000 — includes a full chat interface
```

**As a standalone API:**

```bash
uvicorn app.main:app --reload
# POST http://localhost:8000/chat  {"message": "What are your skills?"}
```

**Test the MCP server in isolation:**

```bash
mcp dev mcp_server/server.py
# opens MCP inspector at localhost:5173 — test search_documents directly
```

## API

### `POST /chat`

```json
// Request
{ "message": "What technologies do you work with?" }

// Response
{ "reply": "He has experience with Python, GCP, and..." }
```

Each request is stateless — no conversation history is stored.

### `GET /health`

```json
{ "status": "ok" }
```

## Deploying to Cloud Run

```bash
gcloud run deploy resume-chatbot \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=your-project,GOOGLE_CLOUD_LOCATION=us-central1,GOOGLE_GENAI_USE_VERTEXAI=TRUE
```

## How the MCP Connection Works

The agent communicates with the MCP server over **stdin/stdout** — no HTTP endpoint. On the first tool call, ADK spawns `mcp_server/server.py` as a subprocess and runs a handshake to discover available tools. On each chat request, Gemini calls `search_documents` by passing a JSON message into the subprocess's stdin and reading the Firestore results from stdout.

## Updating Documents

1. Edit or add files in `documents/`
2. Re-run `python -m scripts.ingest`
3. No redeployment needed — the Cloud Run service reads from Firestore at query time
