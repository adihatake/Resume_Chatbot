"""
Ingest documents into Firestore for RAG.

Run once, and re-run any time documents change:
    python -m scripts.ingest

What it does:
  1. Reads all supported files from documents/
  2. Extracts text (handles PDF and plain text/markdown)
  3. Splits into overlapping chunks
  4. Embeds each chunk with Vertex AI text-embedding-004
  5. Stores chunks + vectors in Firestore collection: knowledge_base

Supported file types: .pdf, .txt, .md, .html

Firestore vector index (create once before first search):
    gcloud alpha firestore indexes composite create \
      --project=YOUR_PROJECT \
      --collection-group=knowledge_base \
      --query-scope=COLLECTION \
      --field-config=vector-config='{"dimension":"768","flat":{}}',field-path=embedding
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from pypdf import PdfReader
from mcp_server.embeddings import embed
from mcp_server.firestore_client import store_chunk, clear_source

DOCS_DIR        = Path(__file__).parent.parent / "documents"
SUPPORTED       = {".pdf", ".txt", ".md", ".html"}
CHUNK_WORD_SIZE = 400
CHUNK_OVERLAP   = 60


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    return path.read_text(encoding="utf-8")


def chunk_text(text: str) -> list[str]:
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        chunk = " ".join(words[i : i + CHUNK_WORD_SIZE])
        if len(chunk.strip()) > 50:
            chunks.append(chunk)
        i += CHUNK_WORD_SIZE - CHUNK_OVERLAP
    return chunks


def ingest():
    files = [f for f in DOCS_DIR.iterdir() if f.suffix.lower() in SUPPORTED]
    if not files:
        print(f"No supported files found in {DOCS_DIR}")
        sys.exit(1)

    total = 0
    for file in files:
        print(f"\nProcessing: {file.name}")

        cleared = clear_source(file.name)
        if cleared:
            print(f"  cleared {cleared} existing chunks")

        text = extract_text(file)
        chunks = chunk_text(text)

        for i, chunk in enumerate(chunks):
            embedding = embed(chunk)
            store_chunk(
                text=chunk,
                source=file.name,
                chunk_index=i,
                embedding=embedding,
            )
            print(f"  chunk {i + 1}/{len(chunks)}", end="\r")

        print(f"  stored {len(chunks)} chunks          ")
        total += len(chunks)

    print(f"\nDone. {total} total chunks stored in Firestore.")
    print("\nReminder: vector search requires this index (create once if not done):")
    print(f"""
    gcloud alpha firestore indexes composite create \\
      --project={os.environ['GOOGLE_CLOUD_PROJECT']} \\
      --collection-group=knowledge_base \\
      --query-scope=COLLECTION \\
      --field-config=vector-config='{{"dimension":"768","flat":{{}}}}',field-path=embedding
""")


if __name__ == "__main__":
    ingest()
