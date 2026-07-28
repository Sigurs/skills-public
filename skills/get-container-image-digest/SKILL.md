---
name: get-container-image-digest
description: Get or refresh the latest digest for a specific container image by tag (e.g. python:3.13).
version: 1.0.0
author: sigurs
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [containers, docker, oci, registry, digest, pinning, kubernetes, gitops]
---

# Get Container Image Digest

For images pinned like `python:3.13@sha256:...` where the tag stays fixed but the registry moves the digest underneath it periodically (security patches, base image rebuilds). Refreshes the digest for the *same* tag by default — no version hunting, no surprises. Never returns an index (manifest-list) digest — always a concrete per-arch manifest digest.

- Ref has a **manifest digest** -> detects its arch, re-fetches that same arch's current digest (or `--arch`'s, if given).
- Ref has **no digest** (or an index digest) and `--arch` is given -> fetches that arch's digest.
- Ref has **no digest** (or an index digest) and no `--arch` -> prints every arch's digest.
- `--arch all` forces the "print every arch" behavior even when a digest is given (otherwise that would just refresh the detected arch).

That last case also makes this useful for the first pin, not just refreshes: `python3 scripts/refresh.py python:3.13` lists every architecture's digest for the tag.

## Usage

```bash
python3 ~/.agents/skills/get-container-image-digest/scripts/refresh.py "python:3.13@sha256:62ce035b689c9ca811b8c06d1268330ead68fdd922b2fe021aac3812d6a7475e"
```

Prints the new fully-pinned ref to stdout (one line per arch when listing all); detection details go to stderr. Stdlib only, no install needed.

When the tag (e.g. `latest`, `stable`, `main`) isn't itself a version, the tool looks for another tag in the repo pointing at the same digest that looks like a version (`v1.2.3`, `1.2.3`, ...) and appends it, e.g. `myimage:stable@sha256:...  (myimage:v1.2.3)` — useful since `stable` alone doesn't tell you which version you're pinned to.

| Flag | Description |
|------|-------------|
| `--arch` | Architecture to fetch/refresh, e.g. `amd64`, `arm64`, or `all` to list every arch. For 32-bit arm's multiple variants, use `arch/variant` (e.g. `arm/v7`) — bare `arm` errors as ambiguous. |
| `--os` | Override OS, default `linux` |

## Pitfalls

- Anonymous pulls only — private repos needing real credentials aren't supported.
- Windows platform entries that differ only by OS version print identically in the "list all" output — not disambiguated.
