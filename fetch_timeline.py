#!/usr/bin/env python3
"""fetch_timeline.py: read an X user's recent posts/replies via agent-browser.

Uses a dedicated persistent Chrome profile (logged-in session) through an
agent-browser-compatible browser CLI.

Usage:
  fetch_timeline.py <screen_name> [posts|replies] [scrolls]

Output: JSON lines, newest first:
  {"id": "...", "dt_jst": "2026-12-05T16:40:00+09:00",
   "url": "https://x.com/<user>/status/<id>", "text": "..."}
Timestamps are derived from the snowflake status id.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
TWITTER_EPOCH_MS = 1288834974657

EXTRACT_JS = r"""
JSON.stringify(Array.from(document.querySelectorAll('article')).map(a=>{
  const links=Array.from(a.querySelectorAll('a[href*="/status/"]'));
  let id=null;
  for(const l of links){const m=(l.getAttribute('href')||'').match(/\/status\/(\d+)/); if(m){id=m[1]; break;}}
  return {id:id, text:a.innerText.replace(/\s*\n\s*/g,' | ').slice(0,700)};
}).filter(x=>x.id))
"""


def mb(*args: str, timeout: int = 90) -> str:
    browser_bin = os.environ.get("X_WATCH_BROWSER_BIN") or shutil.which("agent-browser") or "agent-browser"
    session = os.environ.get("X_WATCH_SESSION", "default")
    out = subprocess.run(
        [browser_bin, "--session", session, *args],
        capture_output=True, text=True, timeout=timeout,
    )
    return out.stdout


def snowflake_jst(status_id: str) -> str:
    ms = (int(status_id) >> 22) + TWITTER_EPOCH_MS
    return datetime.fromtimestamp(ms / 1000, tz=JST).isoformat(timespec="seconds")


def main() -> None:
    user = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "posts"
    scrolls = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    url = f"https://x.com/{user}" + ("/with_replies" if mode == "replies" else "")
    mb("tab", "new", url)
    time.sleep(6)
    title = mb("eval", "document.title")
    if "403" in mb("eval", "document.body ? document.body.innerText.slice(0,200) : ''"):
        print(json.dumps({"error": "x.com returned 403 (rate limited?); retry later",
                          "user": user, "mode": mode}, ensure_ascii=False))
        return
    seen: dict[str, dict] = {}
    for i in range(scrolls + 1):
        raw = mb("eval", EXTRACT_JS)
        try:
            payload = json.loads(raw.strip())
            if isinstance(payload, str):
                payload = json.loads(payload)
        except Exception:
            payload = []
        if not isinstance(payload, list):
            payload = []
        for item in payload or []:
            sid = item.get("id")
            if sid and sid not in seen:
                seen[sid] = {
                    "id": sid,
                    "dt_jst": snowflake_jst(sid),
                    "url": f"https://x.com/{user}/status/{sid}",
                    "text": item.get("text", ""),
                }
        if i < scrolls:
            mb("eval", "window.scrollBy(0, 3000); 'scrolled'")
            time.sleep(2.5)
    try:
        mb("tab", "close")
    except Exception:
        pass
    for item in sorted(seen.values(), key=lambda x: x["dt_jst"], reverse=True):
        print(json.dumps(item, ensure_ascii=False))


if __name__ == "__main__":
    main()
