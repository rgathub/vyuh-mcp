"""Vyuh MCP server: AI agents get inbox read plus send, nothing else.

Spam, OnHold, the allowlist, and every UI route are unreachable by design:
the backing API token only authorises /api/v1/inbox* and /api/v1/send.
"""

from mcp.server.mcpserver import MCPServer

from .config import load_config
from .mailer import MailerClient, MailerError

mcp = MCPServer("vyuh")

_client: MailerClient | None = None


def get_client() -> MailerClient:
    global _client
    if _client is None:
        cfg = load_config()
        _client = MailerClient(cfg.base_url, cfg.api_token)
    return _client


@mcp.tool()
def list_inbox(page: int = 1, query: str = "") -> dict:
    """List the mailbox INBOX (newest first is server order). Only the
    inbox is visible to agents; spam and OnHold are never returned."""
    try:
        result = get_client().list_inbox(page=page, query=query)
    except MailerError as exc:
        raise RuntimeError(str(exc)) from exc
    return {"ok": True, **result}


@mcp.tool()
def read_inbox_message(uid: str) -> dict:
    """Read one INBOX message, including its body."""
    try:
        result = get_client().get_message(uid)
    except MailerError as exc:
        raise RuntimeError(str(exc)) from exc
    return {"ok": True, **result}


@mcp.tool()
def send_email(to: str, subject: str = "", body: str = "") -> dict:
    """Send an email as the mailbox owner. `to` accepts one address or
    comma-separated addresses. Hourly and size limits are enforced
    server-side."""
    try:
        result = get_client().send(to=to, subject=subject, body=body)
    except MailerError as exc:
        raise RuntimeError(str(exc)) from exc
    return {"ok": True, **result}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
