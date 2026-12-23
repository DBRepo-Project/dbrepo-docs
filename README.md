# DBRepo documentation

[Read the documentation](https://dbrepo-project.github.io/dbrepo-docs/). Edit the guides in
`docs/` and navigation in `zensical.toml`. Use `@DBREPO_VERSION@` for the release number,
`@CHART_VERSION@` for Helm and `@PYTHON_VERSION@` for the Python package.
The application repository owns the changelog, operational guides and generated API references.

## Build a preview

Use Python 3.11 and authenticate the GitHub CLI with read access to the public repositories.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s scripts -v
work=$(mktemp -d)
python scripts/releases.py plan "$work/releases.json"
python scripts/releases.py preview "$work/releases.json" "$work/site"
python -m http.server --directory "$work/site"
```

Open the version directory shown by the plan. Use `build` instead of `preview`
to include historical releases and the root redirects. Choose an empty output directory.

## Publishing

The DBRepo **Release documentation** workflow publishes four files and a checksum
manifest on every stable release. **Docs** checks GitHub Releases twice an hour,
on pushes to main, and on manual dispatch. An unchanged, successfully deployed
bundle skips the periodic build. Preview and weekly link checks cannot publish.

The latest version uses the current guides. Older versions from 1.15.0 onward use
the template revision recorded in the release manifest. The versioned pages for
1.13, 1.14 and 1.14.1 come from the last legacy Pages commit. Matching media files of at least 64 KiB are shared across new versions. The root and
`latest/` point to the highest stable version. Set the GitHub Pages source to
GitHub Actions and allow main in the github-pages environment.

If a release is incomplete, the job fails before deployment. Inspect the application
workflow, regenerate the bundle for the exact tag if necessary, then run **Docs**.
The previous Pages deployment remains available. The first migration PR can run
the reference generator directly on v1.15.0 for its read-only CI preview.
