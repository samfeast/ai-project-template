from importlib.metadata import metadata

# The distribution this code is installed as (see tooling/pyproject.toml)
DISTRIBUTION = "ai-project-template"


def tooling_source() -> str:
    """The uv requirement pinning this release of tooling, for generated projects.

    Releases are git tags (v<version>) on the repository named in the package's
    [project.urls], with the package in its tooling/ directory. Both the
    version and the URL are read from the installed package's metadata, so
    pyproject.toml stays their single source.
    """
    meta = metadata(DISTRIBUTION)
    urls = dict(url.split(", ", 1) for url in meta.get_all("Project-URL") or [])
    return f"git+{urls['Repository']}@v{meta['Version']}#subdirectory=tooling"
