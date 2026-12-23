import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from releases import MANIFEST, assemble, plan, share_media
from render import FILES, LocalLinks, component_versions, unpack, verify
import tarfile


def release(version):
    return {"tag_name": "v" + version, "draft": False, "prerelease": False,
            "assets": [{"name": f, "id": i, "state": "uploaded"}
                       for i, f in enumerate(sorted(FILES | {MANIFEST}))]}


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.assets = {
            "openapi.yaml": b"info: {version: 1.15.0}\npaths: {/x: {get: {}}}",
            "rest.md": b"DBRepo 1.15.0\n| GET | `/x` | ok |",
            "python-sphinx.tar.gz": b"client", "guides.tar.gz": b"guides"
        }

    def bundle(self):
        sums = {}
        for name, data in self.assets.items():
            (self.base / name).write_bytes(data)
            sums[name] = hashlib.sha256(data).hexdigest()
        (self.base / MANIFEST).write_text(json.dumps(
            {"tag": "v1.15.0", "source": "sha", "templates": "a" * 40, "files": sums}))

    def test_independent_component_versions(self):
        folder = self.base / "python"
        folder.mkdir()
        (folder / "release-versions.json").write_text(json.dumps(
            {"app": "1.15.1", "python": "1.15.0", "chart": "1.15.2"}))
        (folder / "index.html").write_text("DBRepo Python client 1.15.0")
        self.assertEqual(component_versions(self.base, "1.15.1"), ("1.15.0", "1.15.2"))
        with self.assertRaises(ValueError):
            component_versions(self.base, "1.15.0")
        (folder / "index.html").write_text("DBRepo Python client 1.13.3")
        with self.assertRaises(ValueError):
            component_versions(self.base, "1.15.1")

    def test_template_revision(self):
        self.bundle()
        file = self.base / MANIFEST
        manifest = json.loads(file.read_text())
        manifest["templates"] = "../another-version"
        file.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "revision"):
            verify(self.base, "v1.15.0", "sha")

    def test_release_order(self):
        rows = [release(v) for v in ("1.15.1", "1.15.10", "1.15.2", "1.14.1", "2.0.0-rc1")]
        rows += [dict(release("2.0.0"), draft=True), dict(release("1.16.0"), prerelease=True)]
        self.assertEqual(list(plan(rows)), ["v1.15.10", "v1.15.2", "v1.15.1"])

    def test_missing_assets_block_deploy(self):
        for asset in FILES | {MANIFEST}:
            row = release("1.15.0")
            row["assets"] = [a for a in row["assets"] if a["name"] != asset]
            with self.assertRaises(ValueError):
                plan([row])

    def test_revision_and_digest(self):
        self.bundle()
        verify(self.base, "v1.15.0", "sha")
        for tag, sha in [("v1.15.1", "sha"), ("v1.15.0", "old")]:
            with self.assertRaises(ValueError):
                verify(self.base, tag, sha)
        (self.base / "guides.tar.gz").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            verify(self.base, "v1.15.0", "sha")

    def test_stale_reference_fails_even_with_matching_checksums(self):
        for filename in ["openapi.yaml", "rest.md"]:
            with self.subTest(filename=filename):
                old = self.assets[filename]
                self.assets[filename] = old.replace(b"1.15.0", b"1.13.3")
                self.bundle()
                with self.assertRaises(ValueError):
                    verify(self.base, "v1.15.0", "sha")
                self.assets[filename] = old

    def test_incomplete_reference(self):
        self.assets["rest.md"] = b"DBRepo 1.15.0\n"
        self.bundle()
        with self.assertRaises(ValueError):
            verify(self.base, "v1.15.0", "sha")

    def test_archive_cannot_escape(self):
        path = self.base / "bad.tar"
        with tarfile.open(path, "w") as archive:
            archive.addfile(tarfile.TarInfo("../escaped"))
        with self.assertRaises(tarfile.FilterError):
            unpack(path, self.base / "output")

    def test_local_links(self):
        page = self.base / "index.html"
        page.write_text('<a href="./#heading">Read</a><img src="/dbrepo-docs/1.15.0/logo.png">')
        links = LocalLinks(self.base, "1.15.0")
        with self.assertRaisesRegex(ValueError, "logo.png"):
            links.check(page)
        (self.base / "logo.png").touch()
        links.check(page)

    def test_shared_media(self):
        versions = ["1.15.1", "1.15.0"]
        for version in versions:
            folder = self.base / version
            (folder / "videos").mkdir(parents=True)
            (folder / "videos/demo.mp4").write_bytes(b"a" * 70000)
            (folder / "videos/new.mp4").write_bytes(version.encode() * 70000)
            (folder / "index.html").write_text(
                f'<source src="/dbrepo-docs/{version}/videos/demo.mp4">'
                '<a href="./videos/demo.mp4#start">Play</a><a href="videos/new.mp4">New</a>')
        share_media(self.base, versions)
        self.assertTrue((self.base / "1.15.0/videos/demo.mp4").is_file())
        self.assertFalse((self.base / "1.15.1/videos/demo.mp4").exists())
        self.assertTrue((self.base / "1.15.1/videos/new.mp4").is_file())
        html = (self.base / "1.15.1/index.html").read_text()
        self.assertEqual(html.count("/dbrepo-docs/1.15.0/videos/demo.mp4"), 2)
        self.assertIn("#start", html)

    def test_old_versions_and_deep_links(self):
        old = self.base / "old"
        out = self.base / "site"
        (old / "1.14").mkdir(parents=True)
        (old / "1.14/index.html").write_text("old version")
        (old / "versions.json").write_text('[{"version":"1.14","aliases":["latest"]}]')
        (out / "1.15.0/api").mkdir(parents=True)
        (out / "1.15.0/api/index.html").write_text("new reference")
        (out / "1.15.0/llms.txt").write_text("links")
        (out / "1.15.0/openapi").mkdir()
        (out / "1.15.0/openapi/api.yaml").write_text("schema")
        assemble(out, old, ["1.15.0"])
        self.assertEqual((out / "latest/openapi/api.yaml").read_text(), "schema")
        self.assertEqual((out / "1.14/index.html").read_text(), "old version")
        self.assertIn("../../1.15.0/api/", (out / "latest/api/index.html").read_text())
        self.assertIn("1.15.0/", (out / "index.html").read_text())
        versions = json.loads((out / "versions.json").read_text())
        self.assertEqual([v["aliases"] for v in versions], [["latest"], []])
