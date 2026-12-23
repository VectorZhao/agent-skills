#!/usr/bin/env python3
"""Collect compact user/assistant digests from recent AI chat transcripts."""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path


def extract_antigravity(path: Path, max_chars: int) -> dict | None:
    session_id = path.parts[-4] if len(path.parts) >= 4 else path.stem
    lines = []
    latest_ts = None
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError:
                continue
            src = obj.get("source", "")
            msg_type = obj.get("type", "")
            ts = obj.get("created_at")
            if ts:
                latest_ts = ts
            content = obj.get("content") or ""
            if not isinstance(content, str) or not content.strip():
                continue
            if src in ("USER", "USER_EXPLICIT"):
                lines.append(f"USER: {content.strip()[:800]}")
            elif src == "MODEL" and msg_type in ("PLANNER_RESPONSE", "FINAL", "RESPONSE", "TEXT", ""):
                lines.append(f"ASSISTANT: {content.strip()[:800]}")
    if not lines:
        return None
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[-max_chars:]
    return {
        "platform": "antigravity",
        "session_id": session_id,
        "timestamp": latest_ts or datetime.now(timezone.utc).isoformat(),
        "path": str(path),
        "digest": text,
    }


def extract_jsonl_generic(path: Path, platform: str, max_chars: int) -> dict | None:
    session_id = path.stem
    lines = []
    latest_ts = None
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError:
                continue
            ts = obj.get("timestamp") or obj.get("created_at")
            if ts:
                latest_ts = ts
            role = obj.get("role") or obj.get("type") or ""
            msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
            content = msg.get("content") if isinstance(msg, dict) else ""
            if isinstance(content, list):
                content = " ".join(
                    p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"
                )
            if isinstance(content, str) and content.strip() and role in ("user", "assistant", "human", "model"):
                lines.append(f"{role.upper()}: {content.strip()[:800]}")
    if not lines:
        return None
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[-max_chars:]
    return {
        "platform": platform,
        "session_id": session_id,
        "timestamp": latest_ts or datetime.now(timezone.utc).isoformat(),
        "path": str(path),
        "digest": text,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect recent AI chat digests for Hindsight sync.")
    parser.add_argument("--hours", type=float, default=24.0, help="Lookback window in hours (default: 24)")
    parser.add_argument("--max-chars", type=int, default=6000, help="Max digest chars per session")
    args = parser.parse_args()

    cutoff = time.time() - args.hours * 3600
    home = Path.home()
    results = []

    ag_root = home / ".gemini" / "antigravity" / "brain"
    if ag_root.exists():
        for p in ag_root.glob("*/.system_generated/logs/transcript.jsonl"):
            if p.stat().st_mtime >= cutoff:
                item = extract_antigravity(p, args.max_chars)
                if item:
                    results.append(item)

    claude_root = home / ".claude" / "projects"
    if claude_root.exists():
        for p in claude_root.glob("*/*.jsonl"):
            if p.stat().st_mtime >= cutoff:
                item = extract_jsonl_generic(p, "claude-code", args.max_chars)
                if item:
                    results.append(item)

    codex_root = home / ".codex" / "sessions"
    if codex_root.exists():
        for p in codex_root.rglob("*.jsonl"):
            if p.stat().st_mtime >= cutoff:
                item = extract_jsonl_generic(p, "codex", args.max_chars)
                if item:
                    results.append(item)

    print(json.dumps({"count": len(results), "sessions": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
