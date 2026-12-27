---
name: pin-image-digest
description: Pin a container image to a digest (python:3.13@sha256:...) or refresh an existing pin to the tag's current digest. Use when writing or updating image refs in Dockerfiles, compose files, Kubernetes manifests or CI configs, or when asked to "pin", "update the digest" or "bump the base image" without changing its tag.
version: 2.0.0
author: sigurs
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [containers, docker, oci, registry, digest, pinning, kubernetes, gitops]
---

# Pin Image Digest

A tag like `python:3.13` moves to new builds over time; `@sha256:...` freezes one. The script never changes the tag. Python standard library only.

`SKILL_DIR` is a placeholder: replace it with the directory this file is in.

## Pin for the first time

```bash
python3 SKILL_DIR/scripts/refresh.py python:3.13-slim --index
```

Prints `python:3.13-slim@sha256:...`. Put that in the file in place of the old ref.

`--index` gives the multi-arch digest, which works on every architecture: use it unless the user asks for one architecture. Then use `--arch amd64` (or `arm64`, `arm/v7`, ...) instead.

## Refresh an existing pin

Pass the ref exactly as it is in the file, digest included:

```bash
python3 SKILL_DIR/scripts/refresh.py "python:3.13-slim@sha256:3c7e..."
```

It returns the same kind of pin (multi-arch or single-arch) with the current digest. Replace the old ref with it. Same digest means already up to date.

## Output

- For tags that aren't versions (`latest`, `stable`), the matching version may follow in parentheses:
  `ghcr.io/astral-sh/uv:latest@sha256:63f0...  (ghcr.io/astral-sh/uv:0.14.0)`
  Copy only the part before the two spaces into the file; tell the user the version.
- With no flag and no digest it lists `index: REF`, then one `ARCH/OS: REF` line per architecture. Copy only the REF.

## Errors

- `401`: private image, not supported.
- `429`: Docker Hub rate limit. Tell the user; don't retry in a loop.
- `5xx`: usually temporary, retry once.
- `ref has no tag`: the ref needs a tag (`python:3.13@sha256:...`, not `python@sha256:...`).
- `ambiguous arch 'arm'`: use `arm/v6` or `arm/v7`.
