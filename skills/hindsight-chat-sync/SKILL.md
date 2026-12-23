---
name: hindsight-chat-sync
description: Periodically summarize and sync AI chat histories (Antigravity, Claude Code, Codex CLI, Gemini CLI) into Hindsight long-term memory via MCP or HTTP API without duplicating records. Use when setting up daily/scheduled chat-to-Hindsight sync or manually archiving recent conversations.
---

# Hindsight Chat Sync

Sync recent AI conversations into [Hindsight](https://github.com/vectorize-io/hindsight) long-term memory on a daily schedule or on demand, across multiple AI coding platforms.

## MCP Setup (Cross-Platform)

Before using this skill on another AI client, make sure both Hindsight banks (`personal-memory` and `research-memory`) are connected as HTTP MCP servers:

- **Antigravity / Cursor / Gemini CLI (`mcp_config.json` / `mcp.json`)**:
  ```json
  {
    "mcpServers": {
      "hindsight": {
        "type": "http",
        "url": "https://<YOUR_HINDSIGHT_HOST>/mcp/personal-memory/",
        "headers": { "Authorization": "Bearer <YOUR_TOKEN>" }
      },
      "hindsight-research": {
        "type": "http",
        "url": "https://<YOUR_HINDSIGHT_HOST>/mcp/research-memory/",
        "headers": { "Authorization": "Bearer <YOUR_TOKEN>" }
      }
    }
  }
  ```
- **Claude Code CLI**:
  ```bash
  claude mcp add --transport http hindsight https://<YOUR_HINDSIGHT_HOST>/mcp/personal-memory/ --header "Authorization: Bearer <YOUR_TOKEN>"
  claude mcp add --transport http hindsight-research https://<YOUR_HINDSIGHT_HOST>/mcp/research-memory/ --header "Authorization: Bearer <YOUR_TOKEN>"
  ```
- **Codex CLI (`~/.codex/config.toml`)**:
  ```toml
  [mcp_servers.hindsight]
  url = "https://<YOUR_HINDSIGHT_HOST>/mcp/personal-memory/"
  http_headers = { Authorization = "Bearer <YOUR_TOKEN>" }

  [mcp_servers.hindsight-research]
  url = "https://<YOUR_HINDSIGHT_HOST>/mcp/research-memory/"
  http_headers = { Authorization = "Bearer <YOUR_TOKEN>" }
  ```

## Supported Platforms & Log Locations

| Platform | Default Transcript Location |
| --- | --- |
| Antigravity | `~/.gemini/antigravity/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` |
| Claude Code | `~/.claude/projects/<project>/<session-id>.jsonl` |
| Codex CLI | `~/.codex/sessions/**/rollout-*.jsonl` |
| Gemini CLI | `~/.gemini/tmp/<hash>/chats/session-*.json` |

## Quick Collect (Last 24h)

Use the bundled zero-dependency helper script to extract a compact, token-efficient digest of conversations modified in the last 24 hours:

```bash
python3 scripts/collect_recent_chats.py --hours 24 --max-chars 6000
```

## Sync Workflow

1. **Collect**: Run `scripts/collect_recent_chats.py --hours 24` (or locate recent session logs directly).
2. **Distill**: For each active session, extract only durable knowledge:
   - User preferences, habits, and workflows
   - Infrastructure, server, domain, port, and deployment changes (explicitly note replacements, e.g. *"migrated from X to Y; X stopped"*)
   - Key technical decisions, root causes, and verified fixes
   - Skip transient tool outputs, raw logs, and small talk
3. **Retain (Idempotent)**: Call Hindsight `retain` (via MCP `hindsight/retain` or HTTP API) per session:
   - `document_id`: `<platform>-<session_id>-<YYYY-MM-DD>` (prevents duplicate entries if re-run the same day)
   - `timestamp`: Latest message ISO-8601 timestamp from that session
   - `context`: Short topic category (e.g., `infrastructure-and-vps`, `coding`, `general`)
   - `tags`: `[<platform>, "daily-sync"]`

## Scheduling Examples

- **Antigravity Automations**: Set cron to `CRON_TZ=Asia/Shanghai 0 1 * * *` (daily at 01:00 AM) with `mcp(hindsight/retain)` granted.
- **Claude Code / Codex / System Cron**: Run a daily `cron` or `launchd` job at `0 1 * * *` invoking your agent CLI (or a script posting the distilled summary to Hindsight's HTTP endpoint).

## Always-On Memory Rule (Optional)

Skills are loaded on demand. To make an agent proactively route and retain key facts during *any* conversation, add this short rule to your platform's global instructions (`~/.gemini/GEMINI.md`, `~/.claude/CLAUDE.md`, or `~/.codex/AGENTS.md`):

```markdown
- **Bank Routing**:
  - `personal-memory` (`hindsight` MCP): Durable personal preferences, infrastructure/server/domain/port changes, home lab/NAS/router setups, and daily workflows.
  - `research-memory` (`hindsight-research` MCP): Research ideas, experiment designs, simulation/model/code findings, and literature synthesis.
  - `papers` (document library): When PDFs or other research-related documents come up in conversation, proactively ask the user whether to upload them to `papers`.
- **Confirmation Required**: Before calling `retain` on either `personal-memory` or `research-memory`, summarize what is worth saving and which bank it targets, and ask the user for confirmation (unless the user already asked to save it). Include an ISO-8601 `timestamp` and clear replacement notes. Skip small talk and transient logs.
- **Recall First**: Check `recall` on the matching bank first when prior server, deployment, preference, or research context may apply.
```
