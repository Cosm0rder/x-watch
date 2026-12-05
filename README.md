# x-watch

Fetch a public X (Twitter) account's recent posts or replies as JSON Lines,
using a logged-in Chrome session driven by an
[agent-browser](https://github.com/vercel-labs/agent-browser)-compatible CLI.

Scraping X through the web UI with your own logged-in browser profile avoids
API keys entirely. Timestamps are derived from the snowflake status ID and
reported in JST.

## Requirements

- Python 3.10+
- An `agent-browser`-compatible browser CLI on `PATH` (or pointed to by
  `X_WATCH_BROWSER_BIN`)
- A persistent browser session that is already logged in to x.com

## Usage

```sh
python3 fetch_timeline.py <screen_name> [posts|replies] [scrolls]
```

Output (JSON Lines, newest first):

```json
{"id": "199...", "dt_jst": "2026-12-05T16:40:00+09:00", "url": "https://x.com/<user>/status/199...", "text": "..."}
```

## Configuration

| Environment variable | Default | Purpose |
|---|---|---|
| `X_WATCH_BROWSER_BIN` | `agent-browser` from `PATH` | Browser CLI executable |
| `X_WATCH_SESSION` | `default` | Browser session/profile name to use |

## Notes

- Respect X's terms of service and rate limits; a 403 response is reported as
  a JSON error object so callers can back off.
- This tool only reads public timelines through your own session. It does not
  post, like, or follow.

## License

MIT — see [LICENSE](LICENSE).
