# vyuh-mcp

<!-- mcp-name: io.github.rgathub/vyuh-mcp -->

[![Open Source Helpers](https://codetriage.com/rgathub/vyuh-mcp/badges/users.svg)](https://codetriage.com/rgathub/vyuh-mcp)
[![rgathub/vyuh-mcp MCP server](https://glama.ai/mcp/servers/rgathub/vyuh-mcp/badges/score.svg)](https://glama.ai/mcp/servers/rgathub/vyuh-mcp)

[![Vyuh Mail MCP server](https://mcprush.com/badge/vyuh-mail-mcp/card.svg)](https://mcprush.com/to/vyuh-mail-mcp?ref=badge)

MCP server that gives AI agents scoped access to Vyuh mail: **read the
inbox, move inbox mail to Trash, and send mail, nothing else**. Spam, OnHold, the allowlist, and
every web UI route are unreachable by design — the backing API token
only reaches `/api/v1/inbox*` (read, move to Trash) and `POST /api/v1/send`.

> **Testers wanted:** with different MCP clients, systems and kinds of email. See [issue #10](https://github.com/rgathub/vyuh-mcp/issues/10) for what to test and how to report.

## Setup

1. Create an API token on the **Settings** page of the Vyuh web app
   (https://vyuh.us, while signed in). It is shown once. Revoke it on the
   same page at any time. You must have accepted the Terms of Service in
   the web app first; until then the API answers 403.
2. Install [uv](https://docs.astral.sh/uv/) (needs Python 3.10+, which
   uv can fetch for you). `uvx` runs vyuh-mcp from PyPI without a
   separate install step.
3. Add the server to your MCP client.

Claude Desktop (`claude_desktop_config.json`), and most other clients:

```json
{
  "mcpServers": {
    "vyuh": {
      "command": "uvx",
      "args": ["vyuh-mcp"],
      "env": {
        "VYUH_MAILER_API_TOKEN": "vyuh_…"
      }
    }
  }
}
```

Claude Code:

```sh
claude mcp add vyuh --env VYUH_MAILER_API_TOKEN=vyuh_… -- uvx vyuh-mcp
```

Prefer pip? `pip install vyuh-mcp`, then use `vyuh-mcp` as the command.

## Try it on Glama

The [Glama listing](https://glama.ai/mcp/servers/rgathub/vyuh-mcp) lets you
browse the server's tools, check its quality score, and test it online with
the [MCP Inspector](https://glama.ai/mcp/inspector) before installing.

## Configuration

Environment only:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VYUH_MAILER_API_TOKEN` | yes | — | token from the Settings page |
| `VYUH_MAILER_BASE_URL` | no | `https://vyuh.us` | Vyuh app origin (set it only for a self-hosted or test stack) |

## Tools

- `list_inbox(page, query)` — inbox headers only (no bodies), server-side search.
- `read_inbox_message(uid)` — one inbox message with its body; marks it read.
  `body_source` tells a plain-text body (`plain`) from one converted because
  some or all of its text is only in HTML (`html`) and mail whose text could not be read or is missing (`none`), and
  `body_truncated` says when some text is missing: long text was cut, or part could not be read. A server that predates
  these fields leaves them out.
- `trash_inbox_message(uid)` — move an inbox message to Trash (the user
  can restore it in the web app).
- `send_email(to, subject, body, in_reply_to, include_signature)` — send
  as the mailbox owner. Pass the original's `message_id` as `in_reply_to`
  to thread a reply; an inbox `uid` there is refused. The user's signature is added unless
  `include_signature` is false. The server enforces sending and size limits.

## Development

```sh
uv venv && uv pip install -e .
```

## Releasing

Bump `version` in `pyproject.toml` and both `version` fields in
`server.json`, merge, then push a matching tag
(`git tag v0.1.3 && git push origin v0.1.3`). The publish workflow tests,
builds and uploads to PyPI with Trusted Publishing, then publishes
`server.json` to the [MCP Registry](https://registry.modelcontextprotocol.io)
as `io.github.rgathub/vyuh-mcp` (GitHub OIDC, no stored secret).

## Tests

```powershell
.venv\Scripts\python.exe -m unittest discover tests
```

`test_live.py` is opt-in: it spawns the real server over stdio against a
live stack. Needs `VYUH_MCP_LIVE_TEST=1` plus the two config vars above.

## License

MIT. See [LICENSE](LICENSE).
