#!/usr/bin/env bash
# Only for the PR migrating the old site. Never deploy a locally constructed manifest.
set -euo pipefail
test "$GITHUB_EVENT_NAME" = pull_request
sha=dc4a668ce667b6469c7e35956bd40e696534126c
tools=0bdbfb6f111937cfa273ef74d223b16192500b45
repo=repos/DBRepo-Project/dbrepo
test "$(gh api "$repo/commits/v1.15.0" --jq .sha)" = "$sha"
work=$(mktemp -d)
mkdir "$work/src"
gh api "$repo/tarball/$sha" | tar -xz --strip-components=1 -C "$work/src"
gh api "$repo/tarball/$tools" | tar -xz --wildcards --strip-components=1 -C "$work/src" '*/.scripts/release-docs/*'
(
  cd "$work/src"
  python -m pip install -r .scripts/release-docs/requirements.txt ./lib/python
  bash .scripts/release-docs/build.sh v1.15.0 "$work/assets"
  cd "$work/assets"
  sha256sum rest.md guides.tar.gz python-sphinx.tar.gz openapi.yaml | jq -Rn --arg sha "$sha" --arg docs "$GITHUB_SHA" '{tag:"v1.15.0",source:$sha,templates:$docs,files:([inputs|split("  ")|{(.[1]):.[0]}]|add)}' > docs-manifest.tmp
  mv docs-manifest.tmp docs-manifest.json
)
python scripts/render.py . "$work/assets" v1.15.0 "$sha" site/1.15.0
