# import os
# from dotenv import load_dotenv
# from langchain_ollama import ChatOllama

# load_dotenv()

# def get_llm() -> ChatOllama:
#     """
#     Create the local Ollama chat model.

#     OLLAMA_MODEL can be configured through the environment.
#     """

#     model_name = os.getenv("LLM_MODEL")

#     if not model_name:
#         raise ValueError(
#             "OLLAMA_MODEL is not configured."
#         )

#     return ChatOllama(
#         model=model_name,
#         temperature=0,
#     )


# def generate_answer(prompt: str) -> str:
#     """
#     Generate an answer using the configured Ollama model.
#     """

#     if not prompt or not prompt.strip():
#         raise ValueError("Prompt cannot be empty.")

#     llm = get_llm()
#     response = llm.invoke(prompt)

#     return response.content

import os

import requests
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

REQUEST_TIMEOUT = int(os.getenv("INFERENCE_TIMEOUT_SECONDS", "120"))


def get_llm() -> ChatOllama:
    """
    Return the local Ollama chat model.

    This function is retained for local Ollama usage.
    Cloudflare generation is handled by generate_answer().
    """

    model_name = os.getenv("LLM_MODEL")

    if not model_name:
        raise ValueError("LLM_MODEL is not configured.")

    return ChatOllama(
        model=model_name,
        temperature=0,
    )


def _generate_cloudflare_answer(prompt: str) -> str:
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    model_name = os.getenv("CLOUDFLARE_LLM_MODEL")

    if not account_id or not api_token:
        raise ValueError(
            "CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN "
            "are required for Cloudflare generation."
        )

    if not model_name:
        raise ValueError("CLOUDFLARE_LLM_MODEL is not configured.")

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/v1/chat/completions"
    )

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
        json={
            "model": model_name,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "temperature": 0,
        },
        timeout=REQUEST_TIMEOUT,
    )

    if not response.ok:
        raise RuntimeError(
            "Cloudflare chat request failed: "
            f"HTTP {response.status_code}: {response.text[:500]}"
        )

    payload = response.json()

    try:
        answer = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "Unexpected response format from Cloudflare chat API."
        ) from exc

    if not isinstance(answer, str):
        raise RuntimeError(
            "Cloudflare returned a non-text response."
        )

    return answer


def generate_answer(prompt: str) -> str:
    """Generate an answer using the configured LLM provider."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    provider = os.getenv(
        "LLM_PROVIDER",
        "ollama",
    ).strip().lower()

    if provider == "ollama":
        llm = get_llm()
        response = llm.invoke(prompt)
        return response.content

    if provider == "cloudflare":
        return _generate_cloudflare_answer(prompt)

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
