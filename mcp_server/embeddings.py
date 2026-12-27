import os
import vertexai
from vertexai.language_models import TextEmbeddingModel

vertexai.init(
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
)

_model = TextEmbeddingModel.from_pretrained("text-embedding-004")
EMBEDDING_DIMENSION = 768


def embed(text: str) -> list[float]:
    return _model.get_embeddings([text])[0].values
