"""Thin sync client for the localmailer agent API (/api/v1)."""

import httpx


class MailerError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"localmailer error {status}: {detail}")
        self.status = status
        self.detail = detail


class MailerClient:
    """Bearer-authenticated client. Only inbox, trash and send exist."""

    def __init__(self, base_url: str, api_token: str, timeout: float = 30.0,
                 transport=None):
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"Authorization": f"Bearer {api_token}"},
            timeout=timeout,
            transport=transport,
        )

    def close(self):
        self._client.close()

    def _check(self, response: httpx.Response):
        if response.status_code < 400:
            return response.json()
        try:
            detail = response.json().get("detail", response.text)
        except Exception:
            detail = response.text
        raise MailerError(response.status_code, str(detail))

    def list_inbox(self, page: int = 1, query: str = "") -> dict:
        resp = self._client.get("/api/v1/inbox",
                                params={"page": page, "q": query})
        return self._check(resp)

    def get_message(self, uid: str) -> dict:
        resp = self._client.get(f"/api/v1/inbox/{uid}")
        return self._check(resp)

    def trash_message(self, uid: str) -> dict:
        resp = self._client.delete(f"/api/v1/inbox/{uid}")
        return self._check(resp)

    def send(self, to: str, subject: str = "", body: str = "",
             in_reply_to: str = "", include_signature: bool = True) -> dict:
        payload = {"to": to, "subject": subject, "body": body,
                   "include_signature": include_signature}
        if in_reply_to:
            payload["in_reply_to"] = in_reply_to
        resp = self._client.post("/api/v1/send", json=payload)
        return self._check(resp)
