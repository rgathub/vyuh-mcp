# Vyuh Mail for OpenClaw

Give your OpenClaw agent its own email inbox. [Vyuh](https://vyuh.us) delivers
only mail from senders you allow; the agent can read, reply, send and trash.
It cannot open spam, on-hold mail, your allowlist or your settings.

## Set up

1. Sign in at https://vyuh.us and accept the Terms of Service.
2. Go to **Settings > API tokens** and mint a token. It is shown once.
3. Install the plugin:

   ```sh
   openclaw plugins install @rgathub/vyuh
   ```

4. Open the Vyuh Mail plugin's settings in OpenClaw and paste the token, or
   keep it in the `VYUH_API_TOKEN` variable of the Gateway's environment and
   point the setting at it:

   ```sh
   openclaw config set plugins.entries.vyuh.config.apiToken --ref-provider default --ref-source env --ref-id VYUH_API_TOKEN
   ```

Then start a new session and ask: "Check my Vyuh inbox."

### "OpenClaw can't verify where this plugin came from"

OpenClaw 2026.12.15 shows this warning (`provenance-invalid`) for community
plugins installed from ClawHub, not just this one. The plugin still loads and
all its tools work. To check that you have the right package, run
`openclaw plugins inspect vyuh` and look for
`ClawHub package: @rgathub/vyuh`.

## Tools

| Tool | What it does |
|---|---|
| `vyuh_list_inbox` | List inbox messages, with optional search |
| `vyuh_read_message` | Read one message and mark it read; HTML-only mail is converted to text, and long text is marked as cut |
| `vyuh_trash_message` | Move one message to Trash (you can restore it in Vyuh) |
| `vyuh_send_email` | Send or reply as you |

## Staying in control

Email is written by other people and can try to steer an agent. For a
read-only agent, deny the other two tools in your OpenClaw config:

```json
{ "tools": { "deny": ["vyuh_send_email", "vyuh_trash_message"] } }
```

Revoke the token at any time on the Vyuh Settings page.

## What it connects to

Only the Vyuh API at `https://vyuh.us` (or the address you set for a
self-hosted Vyuh). No telemetry, and no other service.

## License

MIT
