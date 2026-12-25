
# from langchain_ollama import OllamaEmbeddings


# embeddings_model = OllamaEmbeddings(
#     model="mxbai-embed-large",
# )


# def generate_embedding(text: str) -> list[float]:
#     """Generate a vector embedding for the supplied text."""
#     if not text or not text.strip():
#         raise ValueError("Cannot generate an embedding for empty text.")

#     return embeddings_model.embed_query(text)

import os
from functools import lru_cache

import requests
from dotenv import load_dotenv
from langchain_ollama import OllamaEmbeddings

load_dotenv()

EXPECTED_EMBEDDING_DIMENSIONS = 1024
REQUEST_TIMEOUT = int(os.getenv("INFERENCE_TIMEOUT_SECONDS", "60"))


@lru_cache(maxsize=1)
def _get_ollama_embeddings() -> OllamaEmbeddings:
    model_name = os.getenv(
        "EMBEDDING_MODEL",
        "mxbai-embed-large",
    )

    return OllamaEmbeddings(model=model_name)


def _get_cloudflare_config() -> tuple[str, str]:
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise ValueError(
            "CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN "
            "are required for Cloudflare embeddings."
        )

    return account_id, api_token


def _generate_cloudflare_embedding(text: str) -> list[float]:
    account_id, api_token = _get_cloudflare_config()

    model_name = os.getenv(
        "CLOUDFLARE_EMBEDDING_MODEL",
        "@cf/baai/bge-large-en-v1.5",
    )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/v1/embeddings"
    )

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
        json={
            "model": model_name,
            "input": text,
        },
        timeout=REQUEST_TIMEOUT,
    )

    if not response.ok:
        raise RuntimeError(
            "Cloudflare embedding request failed: "
            f"HTTP {response.status_code}: {response.text[:500]}"
        )

    payload = response.json()

    try:
        embedding = payload["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "Unexpected response format from Cloudflare embeddings API."
        ) from exc

    return embedding


def generate_embedding(text: str) -> list[float]:
    """Generate a validated embedding using the configured provider."""

    if not text or not text.strip():
        raise ValueError("Cannot generate an embedding for empty text.")

    provider = os.getenv(
        "EMBEDDING_PROVIDER",
        "ollama",
    ).strip().lower()

    if provider == "ollama":
        embedding = _get_ollama_embeddings().embed_query(text)

    elif provider == "cloudflare":
        embedding = _generate_cloudflare_embedding(text)

    else:
        raise ValueError(
            f"Unsupported EMBEDDING_PROVIDER: {provider}"
        )

    if len(embedding) != EXPECTED_EMBEDDING_DIMENSIONS:
        raise ValueError(
            "Embedding dimension mismatch: expected "
            f"{EXPECTED_EMBEDDING_DIMENSIONS}, got {len(embedding)}. "
            "Check the configured embedding model."
        )

    return embedding
