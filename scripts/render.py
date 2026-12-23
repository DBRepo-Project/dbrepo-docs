"""Render one exact release in a disposable directory, without stale source fallbacks."""
import argparse
import hashlib
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlparse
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
    if not re.fullmatch(r"[0-9a-f]{40}", manifest.get("templates", "")):
        raise ValueError("Missing or invalid documentation revision")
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


class LocalLinks(HTMLParser):
    def __init__(self, root, version):
        super().__init__()
        self.root = root
        self.base = f"{ROOT}{version}/"

    def check(self, page):
        self.page = page.relative_to(self.root)
        self.reset()
        self.feed(page.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        for attr, value in attrs:
            if attr not in {"href", "src", "poster"} or not value:
                continue
            url = urljoin(self.base + self.page.as_posix(), value)
            if url.startswith(self.base):
                path = unquote(urlparse(url[len(self.base):]).path)
                dest = self.root / path
                if dest.is_dir():
                    dest = dest / "index.html"
                if not dest.is_file():
                    raise ValueError(f"Broken link in {self.page}: {value}")


def component_versions(docs, version):
    versions = json.loads((docs / "python/release-versions.json").read_text())
    if versions["app"] != version or not all(
        re.fullmatch(r"\d+\.\d+\.\d+", versions[name]) for name in ("python", "chart")
    ):
        raise ValueError("Invalid release component versions")
    if f"DBRepo Python client {versions['python']}" not in (docs / "python/index.html").read_text():
        raise ValueError("Sphinx version mismatch")
    return versions["python"], versions["chart"]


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
        client, chart = component_versions(docs, version)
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
            text = text.replace("](/infrastructures/dbrepo/1.13/api/dashboard-service/)",
                                f"]({ROOT}1.13/dev/services/dashboard-service/)")
            text = text.replace("](/infrastructures/dbrepo/1.13/", f"]({ROOT}1.13/")
            text = text.replace("https://github.com/DBRepo-Project/dbrepo/blob/main/",
                                f"https://github.com/DBRepo-Project/dbrepo/blob/{tag}/")
            text = text.replace("@PYTHON_VERSION@", client).replace("@CHART_VERSION@", chart)
            file.write_text(text.replace("@DBREPO_VERSION@", version))
        subprocess.run(["zensical", "build", "--strict"], cwd=work, check=True)
        site = work / "site"
        # Sphinx static assets include underscore-prefixed directories.
        shutil.copytree(docs / "python", site / "python", dirs_exist_ok=True)
        # Template fragments are inputs to the theme, not standalone HTML pages.
        if (site / "overrides").exists():
            shutil.rmtree(site / "overrides")
        links = LocalLinks(site, version)
        for html in site.rglob("*.html"):
            text = html.read_text()
            updated = re.sub(r'src="/(videos|images)/', rf'src="/dbrepo-docs/{version}/\1/', text)
            if updated != text:
                html.write_text(updated)
            links.check(html)
        expected = {
            "index.html": f"DBRepo {version}",
            "api/python/index.html": f"dbrepo=={client}",
            "api/rest/index.html": "/api/v1/database/{databaseId}/replicas",
            "python/guide/rest-client.html": "add_database_replica",
            "dev/changelog/index.html": tag,
            "maintainer-guide/install-kubernetes/index.html": chart,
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
