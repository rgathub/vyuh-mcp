# vyuh-mcp

MCP server that gives AI agents scoped access to Vyuh mail: **read the
inbox, move inbox mail to Trash, and send mail, nothing else**. Spam, OnHold, the allowlist, and
every web UI route are unreachable by design — the backing API token
only reaches `/api/v1/inbox*` (read, move to Trash) and `POST /api/v1/send`.

## Setup

Requires Python 3.10+.

```powershell
uv venv
uv pip install -r <(uv pip compile pyproject.toml)  # or: uv pip install mcp httpx
# Windows PowerShell equivalent:
uv pip install --python .venv\Scripts\python.exe "mcp>=2.0" "httpx>=0.28"
```

Create an API token on the **Settings** page of the Vyuh web app
(https://vyuh.us, while signed in). It is shown once; copy it into the
config below. Revoke it on the same page at any time. You must have
accepted the Terms of Service in the web app first; until then the API
answers 403.

## Configuration

Environment only:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VYUH_MAILER_BASE_URL` | no | `https://vyuh.us` | Vyuh app origin (set it only for a self-hosted or test stack) |
| `VYUH_MAILER_API_TOKEN` | yes | — | token from the Settings page |

## Run

Stdio transport (what MCP clients spawn):

```powershell
$env:VYUH_MAILER_API_TOKEN = "vyuh_…"
.venv\Scripts\python.exe -m vyuh_mcp
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "vyuh": {
      "command": "D:\\Code\\vyuh-mcp\\.venv\\Scripts\\python.exe",
      "args": ["-m", "vyuh_mcp"],
      "cwd": "D:\\Code\\vyuh-mcp",
      "env": {
        "VYUH_MAILER_API_TOKEN": "vyuh_…"
      }
    }
  }
}
```

## Tools

- `list_inbox(page, query)` — inbox headers only (no bodies), server-side search.
- `read_inbox_message(uid)` — one inbox message with its body; marks it read.
- `trash_inbox_message(uid)` — move an inbox message to Trash (the user
  can restore it in the web app).
- `send_email(to, subject, body, in_reply_to, include_signature)` — send
  as the mailbox owner. Pass the original's `message_id` as `in_reply_to`
  to thread a reply. The user's signature is added unless
  `include_signature` is false. The server enforces sending and size limits.

## Tests

```powershell
.venv\Scripts\python.exe -m unittest discover tests
```

`test_live.py` is opt-in: it spawns the real server over stdio against a
live stack. Needs `VYUH_MCP_LIVE_TEST=1` plus the two config vars above.

## License

MIT. See [LICENSE](LICENSE).
