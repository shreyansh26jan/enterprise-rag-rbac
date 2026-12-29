import requests
import time

class APIError(Exception):
    """Raised when the backend API returns an error."""



def login(base_url: str, username: str, password: str) -> dict:
    url = f"{base_url.rstrip('/')}/api/v1/auth/login"
    payload = {"username": username, "password": password}

    max_attempts = 4

    for attempt in range(max_attempts):
        try:
            response = requests.post(
                url,
                json=payload,
                timeout=30,
            )

            if response.status_code == 401:
                raise APIError("Invalid username or password.")

            if response.status_code in (502, 503, 504):
                if attempt < max_attempts - 1:
                    time.sleep(5 * (attempt + 1))
                    continue

                raise APIError(
                    "The demo backend is still waking up or temporarily "
                    "unavailable. Please wait 60–90 seconds and try logging "
                    "in again. Your credentials have not been rejected."
                )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.Timeout as exc:
            if attempt < max_attempts - 1:
                time.sleep(5 * (attempt + 1))
                continue

            raise APIError(
                "The backend is taking longer than expected to respond. "
                "Please wait a minute and try again."
            ) from exc

        except requests.exceptions.ConnectionError as exc:
            if attempt < max_attempts - 1:
                time.sleep(5 * (attempt + 1))
                continue

            raise APIError(
                "Unable to connect to the demo backend. "
                "Please wait a minute and try again."
            ) from exc

        except requests.exceptions.HTTPError as exc:
            raise APIError(
                f"Backend returned HTTP {response.status_code}. "
                "Please try again later."
            ) from exc


def query_rag(
    base_url: str,
    access_token: str,
    question: str,
    top_k: int = 3,
) -> dict:
    """Send an authenticated question to the RAG API."""

    url = f"{base_url.rstrip('/')}/api/v1/rag/query"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "query": question,
        "top_k": top_k,
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=150,
        )

        if response.status_code == 401:
            raise APIError("Session expired. Please log in again.")

        if response.status_code == 403:
            raise APIError("You do not have permission to perform this action.")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        raise APIError("The AI request timed out. Please try again.") from exc

    except requests.exceptions.ConnectionError as exc:
        raise APIError("Unable to connect to the backend.") from exc

    except requests.exceptions.HTTPError as exc:
        raise APIError(
            f"Backend returned HTTP {response.status_code}."
        ) from exc


def list_documents(base_url: str, access_token: str) -> dict:
    """Fetch the complete document inventory (admin only)."""

    url = f"{base_url.rstrip('/')}/api/v1/documents"

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code == 401:
            raise APIError("Admin session expired. Please log in again.")

        if response.status_code == 403:
            raise APIError("You are not authorized to view the document inventory.")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        raise APIError("The inventory request timed out. Please try again.") from exc

    except requests.exceptions.ConnectionError as exc:
        raise APIError("Unable to connect to the backend.") from exc

    except requests.exceptions.HTTPError as exc:
        raise APIError(
            f"Backend returned HTTP {response.status_code}."
        ) from exc


def assign_document_role(
    base_url: str,
    access_token: str,
    document_id: int,
    role_name: str,
) -> dict:
    """Grant a role access to a document."""

    url = f"{base_url.rstrip('/')}/api/v1/documents/{document_id}/roles"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json={"role_name": role_name},
            timeout=30,
        )

        if response.status_code == 401:
            raise APIError("Admin session expired. Please log in again.")

        if response.status_code == 403:
            raise APIError("You are not authorized to modify document access.")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        raise APIError("The access update timed out.") from exc

    except requests.exceptions.ConnectionError as exc:
        raise APIError("Unable to connect to the backend.") from exc

    except requests.exceptions.HTTPError as exc:
        raise APIError(
            f"Backend returned HTTP {response.status_code}: {response.text}"
        ) from exc


def revoke_document_role(
    base_url: str,
    access_token: str,
    document_id: int,
    role_name: str,
) -> dict:
    """Revoke a role's access to a document."""

    url = (
        f"{base_url.rstrip('/')}/api/v1/documents/"
        f"{document_id}/roles/{role_name}"
    )

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    try:
        response = requests.delete(url, headers=headers, timeout=30)

        if response.status_code == 401:
            raise APIError("Admin session expired. Please log in again.")

        if response.status_code == 403:
            raise APIError("You are not authorized to modify document access.")

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        raise APIError("The access update timed out.") from exc

    except requests.exceptions.ConnectionError as exc:
        raise APIError("Unable to connect to the backend.") from exc

    except requests.exceptions.HTTPError as exc:
        raise APIError(
            f"Backend returned HTTP {response.status_code}: {response.text}"
        ) from exc


def list_access_audit(
    base_url: str,
    access_token: str,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """Fetch document access audit history (admin only)."""

    url = f"{base_url.rstrip('/')}/api/v1/documents/access-audit"

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    params = {
        "limit": limit,
        "offset": offset,
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30,
        )

        if response.status_code == 401:
            raise APIError("Admin session expired. Please log in again.")

        if response.status_code == 403:
            raise APIError(
                "You are not authorized to view document access audit logs."
            )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as exc:
        raise APIError("The audit history request timed out.") from exc

    except requests.exceptions.ConnectionError as exc:
        raise APIError("Unable to connect to the backend.") from exc

    except requests.exceptions.HTTPError as exc:
        raise APIError(
            f"Backend returned HTTP {response.status_code}: {response.text}"
        ) from exc
