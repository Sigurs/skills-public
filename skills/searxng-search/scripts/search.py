#!/usr/bin/env python3
"""Query a SearXNG instance. Requires SEARXNG_URL."""
import argparse, json, os, sys, urllib.parse, urllib.request

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("query")
p.add_argument("-n", "--limit", type=int, default=10)
p.add_argument("-e", "--engines", help="comma-separated, e.g. google,bing")
p.add_argument("-c", "--categories", help="general, news, science, ...")
p.add_argument("-t", "--time-range", choices=["day", "week", "month", "year"])
p.add_argument("-s", "--safesearch", type=int, choices=[0, 1, 2])
p.add_argument("--json", action="store_true", help="raw JSON instead of text")
args = p.parse_args()

base = os.environ.get("SEARXNG_URL", "").rstrip("/")
if not base:
    sys.exit("SEARXNG_URL is not set")

params = {"q": args.query, "format": "json", "limit": args.limit}
for key in ("engines", "categories", "time_range", "safesearch"):
    if (value := getattr(args, key)) is not None:
        params[key] = value

url = f"{base}/search?{urllib.parse.urlencode(params)}"
try:
    with urllib.request.urlopen(url, timeout=15) as r:
        data = json.load(r)
except Exception as e:
    sys.exit(f"search failed: {e}")

results = data.get("results", [])[: args.limit]
if args.json:
    print(json.dumps(results, indent=2))
else:
    for r in results:
        print(r.get("title", ""))
        print(r.get("url", ""))
        if snippet := r.get("content"):
            print(snippet[:300])
        print()
    if not results:
        print("no results", file=sys.stderr)
