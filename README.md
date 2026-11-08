# vyuh-mcp

MCP server that gives AI agents scoped access to Vyuh mail: **read the
inbox and send mail, nothing else**. Spam, OnHold, the allowlist, and
every web UI route are unreachable by design — the backing API token
only authorises `GET /api/v1/inbox*` and `POST /api/v1/send` on the
localmailer stack.

## Setup

Requires Python 3.10+.

```powershell
uv venv
uv pip install -r <(uv pip compile pyproject.toml)  # or: uv pip install mcp httpx
# Windows PowerShell equivalent:
uv pip install --python .venv\Scripts\python.exe "mcp>=2.0" "httpx>=0.28"
```

Mint an API token on the localmailer stack (run once per agent identity):

```powershell
docker compose exec app python -m app.tokens mint agent@example.com --name mcp-agent
```

The plaintext token is printed once. Revoke any time with
`python -m app.tokens revoke agent@example.com <id>`.

## Configuration

Environment only:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VYUH_MAILER_BASE_URL` | no | `http://127.0.0.1:8080` | localmailer app origin |
| `VYUH_MAILER_API_TOKEN` | yes | — | bearer token from `app.tokens mint` |

## Run

Stdio transport (what MCP clients spawn):

```powershell
$env:VYUH_MAILER_BASE_URL = "http://127.0.0.1:8080"
$env:VYUH_MAILER_API_TOKEN = "<minted token>"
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
        "VYUH_MAILER_BASE_URL": "http://127.0.0.1:8080",
        "VYUH_MAILER_API_TOKEN": "<minted token>"
      }
    }
  }
}
```

## Tools

- `list_inbox(page, query)` — inbox headers only (no bodies), server-side search.
- `read_inbox_message(uid)` — one inbox message with its body.
- `send_email(to, subject, body)` — send as the mailbox owner; the
  server enforces the hourly and size limits.

## Tests

```powershell
.venv\Scripts\python.exe -m unittest discover tests
```

`test_live.py` is opt-in: it spawns the real server over stdio against a
live stack. Needs `VYUH_MCP_LIVE_TEST=1` plus the two config vars above.
