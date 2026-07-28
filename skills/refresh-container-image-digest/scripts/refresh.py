#!/usr/bin/env python3
"""Refresh a container image ref's digest for its current tag, always
resolved to a per-arch manifest digest (never an index digest).

- Ref has a manifest digest -> detect its arch, re-fetch that same arch's
  current digest (or --arch's, if given).
- Ref has no digest (or an index digest) and --arch is given -> fetch that
  arch's digest.
- Ref has no digest (or an index digest) and no --arch -> print every
  arch's digest.

Stdlib only. Works against any registry that speaks the Docker Registry
HTTP API v2 (Docker Hub, ghcr.io, quay.io, gcr.io, private registries).
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

INDEX_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
MANIFEST_TYPES = {
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
}
ACCEPT = ", ".join(INDEX_TYPES | MANIFEST_TYPES)


def parse_ref(ref):
    digest = None
    if "@" in ref:
        ref, digest = ref.split("@", 1)
    name, tag = ref, None
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        name, tag = ref.rsplit(":", 1)
    parts = name.split("/", 1)
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"):
        registry, repo = parts[0], parts[1]
    else:
        registry, repo = "registry-1.docker.io", name
        if "/" not in repo:
            repo = "library/" + repo
    return registry, repo, tag, digest


class Registry:
    def __init__(self, host, repo):
        self.host = host
        self.repo = repo
        self.token = None

    def _url(self, path):
        return f"https://{self.host}/v2/{self.repo}/{path}"

    def _open(self, url, accept=None):
        headers = {}
        if accept:
            headers["Accept"] = accept
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(url, headers=headers)
        try:
            return urllib.request.urlopen(req, timeout=15)
        except urllib.error.HTTPError as e:
            if e.code == 401 and not self.token:
                self._authenticate(e.headers.get("WWW-Authenticate", ""))
                if self.token:
                    return self._open(url, accept)
            raise

    def _authenticate(self, www_auth):
        m = re.match(r'Bearer (.+)', www_auth)
        if not m:
            return
        params = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        realm = params.pop("realm", None)
        if not realm:
            return
        url = realm + "?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=15) as r:
            self.token = json.load(r).get("token")

    def get_manifest(self, ref):
        with self._open(self._url(f"manifests/{ref}"), ACCEPT) as r:
            media_type = r.headers.get("Content-Type", "").split(";")[0].strip()
            body = json.load(r)
            digest = r.headers.get("Docker-Content-Digest")
        return media_type, digest, body

    def get_blob_json(self, digest):
        with self._open(self._url(f"blobs/{digest}")) as r:
            return json.load(r)


def platforms(index_body):
    # attestation/signature entries use architecture "unknown" -- not a real platform
    for m in index_body.get("manifests", []):
        p = m.get("platform", {})
        arch = p.get("architecture")
        if arch not in (None, "unknown"):
            label = arch + (f"/{v}" if (v := p.get("variant")) else "")
            yield arch, label, p.get("os", "linux"), m["digest"]


def image_version(reg, manifest_body):
    # e.g. "3.13.14-trixie" for python:3.13 -- not every image sets this
    ann = manifest_body.get("annotations") or {}
    v = ann.get("org.opencontainers.image.version")
    if v:
        return v
    config = reg.get_blob_json(manifest_body["config"]["digest"])
    labels = (config.get("config") or {}).get("Labels") or {}
    return labels.get("org.opencontainers.image.version")


def pick_platform(index_body, arch, os_):
    # bare arch (e.g. "arm64") matches on base architecture; "arch/variant"
    # (e.g. "arm/v7") matches the full label -- needed since some arches
    # (32-bit arm) ship multiple variants under one index.
    want_label = "/" in arch
    matches = [
        (label, d)
        for base, label, o, d in platforms(index_body)
        if o == os_ and (label == arch if want_label else base == arch)
    ]
    if len(matches) > 1:
        sys.exit(f"ambiguous arch '{arch}': matches {', '.join(l for l, _ in matches)} -- specify arch/variant")
    return matches[0][1] if matches else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ref", help="image ref, e.g. python:3.13@sha256:...")
    p.add_argument("--arch", help="architecture to fetch/refresh, e.g. amd64, arm64, or 'all' to list every arch")
    p.add_argument("--os", default="linux")
    args = p.parse_args()

    registry, repo, tag, digest = parse_ref(args.ref)
    if not tag:
        sys.exit("ref has no tag to refresh, e.g. python:3.13")
    reg = Registry(registry, repo)

    arch = None if args.arch == "all" else args.arch
    if digest and not arch and args.arch != "all":
        media_type, _, body = reg.get_manifest(digest)
        if media_type in MANIFEST_TYPES:
            config = reg.get_blob_json(body["config"]["digest"])
            arch = config.get("architecture")
            print(f"detected per-arch pin: {arch}/{args.os}", file=sys.stderr)
        elif media_type in INDEX_TYPES:
            print("digest was an index pin, no single arch to preserve", file=sys.stderr)
        else:
            sys.exit(f"unrecognized manifest media type: {media_type}")

    repo_display = repo[len("library/"):] if repo.startswith("library/") and registry == "registry-1.docker.io" else repo
    prefix = "" if registry == "registry-1.docker.io" else f"{registry}/"

    def describe(digest_, manifest_body=None):
        if manifest_body is None:
            _, _, manifest_body = reg.get_manifest(digest_)
        version = image_version(reg, manifest_body)
        ref = f"{prefix}{repo_display}:{tag}@{digest_}"
        return f"{ref}  ({prefix}{repo_display}:{version})" if version else ref

    media_type, top_digest, body = reg.get_manifest(tag)
    if media_type in MANIFEST_TYPES:
        # single-arch repo, nothing to pick between
        print(describe(top_digest, body))
    elif media_type in INDEX_TYPES:
        if arch:
            new_digest = pick_platform(body, arch, args.os)
            if not new_digest:
                sys.exit(f"no manifest for {arch}/{args.os} in {tag}'s index")
            print(describe(new_digest))
        else:
            for _, label, o, d in platforms(body):
                print(f"{label}/{o}: {describe(d)}")
    else:
        sys.exit(f"unrecognized manifest media type: {media_type}")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit(f"{e.code} {e.reason} fetching {e.url}")
