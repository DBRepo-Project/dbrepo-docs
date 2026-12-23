"""Render one exact release in a disposable directory, without stale source fallbacks."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

import yaml

FILES = {"openapi.yaml", "rest.md", "python-sphinx.tar.gz", "guides.tar.gz"}
ROOT = "https://dbrepo-project.github.io/dbrepo-docs/"


def verify(assets, tag, sha):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Expected a stable release tag")
    manifest = json.loads((assets / "docs-manifest.json").read_text())
    if manifest["tag"] != tag or manifest["source"] != sha or set(manifest["files"]) != FILES:
        raise ValueError(f"Wrong or incomplete documentation for {tag}")
    for name, digest in manifest["files"].items():
        data = (assets / name).read_bytes()
        if not data or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {name}")
    spec = yaml.safe_load((assets / "openapi.yaml").read_text())
    if spec["info"]["version"] != tag[1:] or not spec["paths"]:
        raise ValueError("Wrong version or empty OpenAPI document")
    rest = (assets / "rest.md").read_text()
    if f"DBRepo {tag[1:]}\n" not in rest or any(
        f"| {method.upper()} | `{path}` |" not in rest
        for path, operations in spec["paths"].items() for method in operations
    ):
        raise ValueError("REST reference does not match OpenAPI")
    return manifest


def unpack(archive, target):
    with tarfile.open(archive) as bundle:
        for member in bundle:
            if not (member.isfile() or member.isdir()):
                raise ValueError(f"Unexpected archive entry {member.name}")
            bundle.extract(member, target, filter="data")


def render(source, assets, tag, sha, output):
    verify(assets, tag, sha)
    version = tag[1:]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        docs = work / "docs"
        shutil.copytree(source / "docs", docs)
        unpack(assets / "guides.tar.gz", docs)
        unpack(assets / "python-sphinx.tar.gz", docs / "python")
        if f"## [{tag}]" not in (docs / "dev/changelog.md").read_text():
            raise ValueError("Release missing from changelog")
        if f"DBRepo Python client {version}" not in (docs / "python/index.html").read_text():
            raise ValueError("Sphinx version mismatch")
        shutil.copytree(docs / ".openapi", docs / "openapi", ignore=shutil.ignore_patterns(".*", "*.md"))
        shutil.copy(assets / "openapi.yaml", docs / "openapi/api.yaml")
        shutil.copy(assets / "rest.md", docs / "api/rest.md")
        config = (source / "zensical.toml").read_text().replace("@DBREPO_VERSION@", version)
        config = config.replace(f'site_url = "{ROOT}"', f'site_url = "{ROOT}{version}/"')
        (work / "zensical.toml").write_text(config)
        for file in docs.rglob("*.md"):
            text = file.read_text()
            if re.search(r"\]\(\s*\)", text):
                raise ValueError(f"Empty link in {file}")
            text = text.replace("](../../.scripts/", f"](https://github.com/DBRepo-Project/dbrepo/blob/{tag}/.scripts/")
            file.write_text(text.replace("@DBREPO_VERSION@", version))
        subprocess.run(["zensical", "build", "--strict"], cwd=work, check=True)
        site = work / "site"
        # Sphinx static assets include underscore-prefixed directories.
        shutil.copytree(docs / "python", site / "python", dirs_exist_ok=True)
        for html in site.rglob("*.html"):
            text = html.read_text()
            updated = re.sub(r'src="/(videos|images)/', rf'src="/dbrepo-docs/{version}/\1/', text)
            if updated != text:
                html.write_text(updated)
        expected = {
            "index.html": f"DBRepo {version}",
            "api/python/index.html": f"dbrepo=={version}",
            "api/rest/index.html": "/api/v1/database/{databaseId}/replicas",
            "python/guide/rest-client.html": "add_database_replica",
            "dev/changelog/index.html": tag,
            "maintainer-guide/install-kubernetes/index.html": version,
            "dev/replication-existing-databases/index.html": "REPLICATION_PEER_CREDENTIALS",
            "openapi/swagger-ui.html": "api.yaml",
        }
        for file, marker in expected.items():
            text = (site / file).read_text()
            if marker not in text or "@DBREPO_VERSION@" in text:
                raise ValueError(f"Missing {marker} in {file}")
        if (site / "openapi/api.yaml").read_bytes() != (assets / "openapi.yaml").read_bytes():
            raise ValueError("Swagger uses the wrong document")
        shutil.copytree(site, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("tag")
    parser.add_argument("sha")
    parser.add_argument("output", type=Path)
    render(**vars(parser.parse_args()))
