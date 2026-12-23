"""Assemble versioned Pages output. Access public release data through gh."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urljoin, urlsplit

from render import FILES, ROOT, render, verify

APP = "DBRepo-Project/dbrepo"
DOCS = "DBRepo-Project/dbrepo-docs"
LEGACY = "6d425beac95278b4d87f10c77f3cf501fbd4dbb8"
MANIFEST = "docs-manifest.json"
BASE = Path(__file__).resolve().parents[1]


def api(path, *args):
    return json.loads(subprocess.check_output(["gh", "api", path, *args]))


def plan(releases):
    result = {}
    for release in releases:
        tag = release["tag_name"]
        if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
            continue
        if tuple(map(int, tag[1:].split("."))) < (1, 15, 0):
            continue
        assets = {a["name"]: a["id"] for a in release["assets"]
                  if a["state"] == "uploaded" and a["name"] in FILES | {MANIFEST}}
        if set(assets) != FILES | {MANIFEST}:
            raise ValueError(f"Documentation not ready for {tag}. Check the Release documentation workflow.")
        result[tag] = assets
    if not result:
        raise ValueError("No stable documentation releases")
    return dict(sorted(result.items(), key=lambda item: tuple(map(int, item[0][1:].split("."))), reverse=True))


def archive(repo, commit, dest):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Invalid archive revision")
    dest.mkdir()
    with tempfile.TemporaryFile() as f:
        subprocess.run(["gh", "api", f"repos/{repo}/tarball/{commit}"], stdout=f, check=True)
        f.seek(0)
        subprocess.run(["tar", "-xz", "--strip-components=1", "-C", dest], stdin=f, check=True)


def share_media(output, versions):
    """Keep the first copy of an unchanged image, video or slide deck."""
    if len(versions) < 2:
        return
    seen = {}
    for version in reversed(versions):
        folder = output / version
        duplicates = {}
        for group in ("images", "videos", "presentations"):
            for file in (folder / group).rglob("*"):
                if not file.is_file() or file.stat().st_size < 65536:
                    continue
                path = file.relative_to(folder).as_posix()
                key = (path, hashlib.sha256(file.read_bytes()).digest())
                original = seen.setdefault(key, version)
                if original != version:
                    duplicates[path] = original
        if not duplicates:
            continue

        def link(match):
            url = urljoin(page_url, match[1])
            if not url.startswith(base):
                return match[0]
            parts = urlsplit(url[len(base):])
            original = duplicates.get(unquote(parts.path))
            if original is None:
                return match[0]
            return match[0].replace(match[1], f"{urlsplit(ROOT).path}{original}/{url[len(base):]}")

        base = f"{ROOT}{version}/"
        for page in folder.rglob("*.html"):
            page_url = base + page.relative_to(folder).as_posix()
            html = page.read_text()
            updated = re.sub(r'(?:src|href|poster)="([^"]+)"', link, html)
            if updated != html:
                page.write_text(updated)
        for path in duplicates:
            (folder / path).unlink()


def assemble(output, legacy, versions):
    share_media(output, versions)
    # Copy the old releases exactly. Replace their stale latest symlink with portable redirects.
    old = json.loads((legacy / "versions.json").read_text())
    for record in old:
        record["aliases"] = []
        version = record["version"]
        shutil.copytree(legacy / version, output / version)
    latest = versions[0]
    records = [{"version": v, "title": v, "aliases": ["latest"] if v == latest else []}
               for v in versions]
    (output / "versions.json").write_text(json.dumps(records + old, indent=2) + "\n")
    shutil.copy(output / latest / "llms.txt", output / "llms.txt")
    for path in ("llms.txt", "openapi/api.yaml"):
        alias = output / "latest" / path
        alias.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(output / latest / path, alias)
    # Preserve nested links, searches and anchors as well as the site root.
    for page in [Path("index.html")] + [Path("latest") / p.relative_to(output / latest)
                                      for p in (output / latest).rglob("*.html")]:
        dest = output / page
        dest.parent.mkdir(parents=True, exist_ok=True)
        target = output / latest / Path(*page.parts[1:]) if len(page.parts) > 1 else output / latest
        url = os.path.relpath(target, dest.parent).removesuffix("index.html")
        if page == Path("index.html"):
            url += "/"
        dest.write_text(f'<!doctype html><meta charset="utf-8"><title>DBRepo {latest}</title>'
                        f'<script>location.replace({json.dumps(url)}+location.search+location.hash)</script>'
                        f'<meta http-equiv="refresh" content="0;url={url}"><a href="{url}">DBRepo {latest}</a>')


def build(releases, output, preview):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for tag in releases:
            assets = work / tag
            assets.mkdir()
            sha = api(f"repos/{APP}/commits/{tag}")["sha"]
            patterns = [arg for name in sorted(FILES | {MANIFEST}) for arg in ("--pattern", name)]
            subprocess.run(["gh", "release", "download", tag, "--repo", APP, "--dir", assets, *patterns],
                           check=True)
            manifest = verify(assets, tag, sha)
            source = BASE
            if tag != next(iter(releases)):
                source = work / manifest["templates"]
                if not source.exists():
                    archive(DOCS, manifest["templates"], source)
            render(source, assets, tag, sha, output / tag[1:])
            if preview:
                return
        archive(DOCS, LEGACY, work / "legacy")
        assemble(output, work / "legacy", [tag[1:] for tag in releases])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("plan", "build", "preview"))
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "plan":
        pages = api(f"repos/{APP}/releases?per_page=100", "--paginate", "--slurp")
        releases = plan([release for page in pages for release in page])
        args.plan.write_text(json.dumps(releases, sort_keys=False))
        print("latest=" + next(iter(releases))[1:])
        print("digest=" + hashlib.sha256(args.plan.read_bytes()).hexdigest())
    else:
        build(json.loads(args.plan.read_text()), args.output, args.command == "preview")
