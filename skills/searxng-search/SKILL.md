---
name: searxng-search
description: Meta-search engine for web search.
version: 1.0.0
author: sigurs
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [search, searxng, meta-search, self-hosted, free, fallback]
    related_skills: [domain-intel]
    fallback_for_toolsets: [web]
---

# SearXNG Search

Requires `SEARXNG_URL` pointing at a SearXNG instance (public or self-hosted, e.g. `http://localhost:8888`). If unset or unreachable, inform the user and fall back to other search tools.

## Search

```bash
python3 ~/.agents/skills/searxng-search/scripts/search.py "python async programming"
```

Prints title, URL, and snippet per result. Stdlib only, no install needed.

| Flag | Description |
|------|-------------|
| `-n` | Max results (default 10) |
| `-e` | Engines: `google,bing,ddg` |
| `-c` | Categories: `general`, `news`, `science`, … |
| `-t` | Time range: `day`, `week`, `month`, `year` |
| `-s` | Safesearch: `0` none, `1` moderate, `2` strict |
| `--json` | Raw JSON — adds `engine`, `published_date`, `img_src`, `author` |

## Pitfalls

- Results are snippets only — extract full content with `web_extract`, browser tools, or `curl`.
- Public instances rate-limit, block queries, and go down. Self-host if it matters.
