"""Synchronous server-side client for the BookTranslate.ai publisher API."""

from __future__ import annotations

import re
from typing import Any, Literal, overload
from urllib.parse import urlsplit

import httpx
from pydantic import TypeAdapter, ValidationError

from .models import (
    ActiveTerm, Analysis, AutoStart, Balance, Book, Error, Glossary, Quote as Price,
    RemovedTerms, SavedTerms, Upload,
)

__all__ = ["BookTranslate", "AutoStart", "ApiError", "Quote", "Book", "Balance", "Glossary", "Analysis", "ActiveTerm"]


class Quote(Price):
    """Save model_dump_json() securely to recover the exact purchase after a timeout."""

    manuscript: dict[str, Any]


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, request_id: str = "", retry_after_seconds: int | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.request_id = request_id
        self.retry_after_seconds = retry_after_seconds


def _url(url: str) -> str:
    parsed = urlsplit(url)
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if parsed.username or parsed.password or not (parsed.scheme == "https" or (local and parsed.scheme == "http")):
        raise ValueError("Use HTTPS or a loopback test server.")
    return url


def _book(project_id: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", project_id):
        raise ValueError("Invalid project ID")
    return "/projects/" + project_id


class BookTranslate:
    def __init__(self, api_key: str, *, base_url: str = "https://www.booktranslate.ai/api/v1", timeout: float = 120):
        if not api_key.strip():
            raise ValueError("An API key is required")
        self._key = api_key.strip()
        self._base = _url(base_url).rstrip("/")
        self._timeout = timeout

    def _request(self, path: str, body: dict[str, Any] | None = None, purchase_id: str | None = None) -> httpx.Response:
        headers = {"Authorization": "Bearer " + self._key}
        if purchase_id is not None:
            if not purchase_id.strip() or len(purchase_id) > 200:
                raise ValueError("Provide a unique purchase ID of up to 200 characters")
            headers["Idempotency-Key"] = purchase_id
        response = httpx.request("GET" if body is None else "POST", self._base + path,
                                 json=body, headers=headers, timeout=self._timeout, follow_redirects=False)
        if not response.is_success:
            try:
                error = Error.model_validate_json(response.content)
            except ValidationError:
                raise ApiError(response.status_code, "invalid_response", "Unexpected server response.",
                               response.headers.get("x-request-id", "")) from None
            retry = response.headers.get("retry-after", "")
            raise ApiError(response.status_code, error.code, error.message, error.request_id,
                           int(retry) if retry.isdecimal() else None)
        return response

    def balance(self) -> Balance:
        return Balance.model_validate_json(self._request("/balance").content)

    def upload(self, filename: str, data: bytes) -> str:
        """Upload DOCX or PDF bytes to private storage without creating a project."""
        ticket = Upload.model_validate_json(self._request("/uploads", {"filename": filename, "size_bytes": len(data)}).content)
        response = httpx.put(_url(ticket.put_url), content=data, headers=ticket.put_headers,
                             follow_redirects=False, timeout=self._timeout)
        if not response.is_success:
            raise ApiError(response.status_code, "upload_failed", "Storage rejected the file.")
        return ticket.upload_token

    def quote(self, manuscript: dict[str, Any]) -> Quote:
        price = Price.model_validate_json(self._request("/quotes", manuscript).content)
        return Quote(**price.model_dump(), manuscript=manuscript).model_copy(deep=True)

    def create_project(self, quote: Quote, *, idempotency_key: str) -> Book:
        """Purchase only the approved quote. Use the same ID when retrying."""
        body = quote.model_dump(include={"quote_token", "manuscript", "amount_cents"})
        return Book.model_validate_json(self._request("/projects", body, idempotency_key).content)

    def list_projects(self) -> list[Book]:
        return TypeAdapter(list[Book]).validate_json(self._request("/projects").content)

    def get_project(self, project_id: str) -> Book:
        return Book.model_validate_json(self._request(_book(project_id)).content)

    def get_analysis(self, project_id: str) -> Analysis | None:
        return TypeAdapter(Analysis | None).validate_json(self._request(_book(project_id) + "/analysis").content)

    def get_glossary(self, project_id: str) -> Glossary:
        return Glossary.model_validate_json(self._request(_book(project_id) + "/glossary").content)

    def set_glossary_terms(self, project_id: str, terms: list[dict[str, str]]) -> SavedTerms:
        return SavedTerms.model_validate_json(self._request(_book(project_id) + "/glossary", {"terms": terms}).content)

    def remove_glossary_terms(self, project_id: str, terms: list[dict[str, str] | ActiveTerm]) -> RemovedTerms:
        rows = [t.model_dump() if isinstance(t, ActiveTerm) else t for t in terms]
        return RemovedTerms.model_validate_json(self._request(_book(project_id) + "/glossary/remove", {"terms": rows}).content)

    def get_auto_start(self, project_id: str) -> AutoStart:
        return AutoStart.model_validate_json(self._request(_book(project_id) + "/auto-start").content)

    def set_auto_start(self, project_id: str, action: Literal["enable", "disable", "retry", "manual"]) -> AutoStart:
        return AutoStart.model_validate_json(self._request(_book(project_id) + "/auto-start", {"action": action}).content)

    def start(self, project_id: str, *, confirm_empty_glossary: bool = False) -> Book:
        return Book.model_validate_json(self._request(_book(project_id) + "/start",
                                       {"confirm_empty_glossary": confirm_empty_glossary}).content)

    def pause(self, project_id: str) -> Book:
        return Book.model_validate_json(self._request(_book(project_id) + "/pause", {}).content)

    @overload
    def download(self, project_id: str, format: Literal["txt"]) -> str: ...
    @overload
    def download(self, project_id: str, format: Literal["docx"]) -> bytes: ...
    def download(self, project_id: str, format: Literal["txt", "docx"]) -> str | bytes:
        if format not in ("txt", "docx"):
            raise ValueError("Choose txt or docx.")
        response = self._request(_book(project_id) + "/download?format=" + format)
        mime = "text/plain" if format == "txt" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        if response.headers.get("content-type", "").split(";")[0] != mime:
            raise ApiError(response.status_code, "invalid_response", "Unexpected download type.")
        return response.content.decode() if format == "txt" else response.content
