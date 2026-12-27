import os
from google.cloud import firestore
from google.cloud.firestore_v1.vector import Vector
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure

_db = firestore.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"])

COLLECTION = "knowledge_base"


def store_chunk(text: str, source: str, chunk_index: int, embedding: list[float]) -> str:
    _, ref = _db.collection(COLLECTION).add({
        "text": text,
        "source": source,
        "chunk_index": chunk_index,
        "embedding": Vector(embedding),
        "ingested_at": firestore.SERVER_TIMESTAMP,
    })
    return ref.id


def clear_source(source: str) -> int:
    docs = _db.collection(COLLECTION).where("source", "==", source).stream()
    count = 0
    for doc in docs:
        doc.reference.delete()
        count += 1
    return count


def search_knowledge_base(embedding: list[float], top_k: int = 5) -> list[dict]:
    results = _db.collection(COLLECTION).find_nearest(
        vector_field="embedding",
        query_vector=Vector(embedding),
        distance_measure=DistanceMeasure.COSINE,
        limit=top_k,
    ).get()
    return [{"text": doc.get("text"), "source": doc.get("source")} for doc in results]
