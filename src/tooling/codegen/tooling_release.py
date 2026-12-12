from dataclasses import dataclass
from importlib.metadata import metadata

# The distribution this code is installed as (see pyproject.toml)
DISTRIBUTION = "ai-project-template"


@dataclass(frozen=True)
class ToolingRelease:
    # The repository releases are tagged on, e.g. "https://github.com/owner/repo"
    repository: str
    # The release's version, without the tag's "v", e.g. "1.2.3"
    version: str

    @property
    def source(self) -> str:
        """The uv requirement that installs this release."""
        return f"git+{self.repository}@v{self.version}"


def tooling_release() -> ToolingRelease:
    """This release of tooling, for generated projects to pin.

    Releases are git tags (v<version>) on the repository named in the package's
    [project.urls], with the package at the repository's root. Both the
    version and the URL are read from the installed package's metadata, so
    pyproject.toml stays their single source.
    """
    meta = metadata(DISTRIBUTION)
    urls = dict(url.split(", ", 1) for url in meta.get_all("Project-URL") or [])
    return ToolingRelease(repository=urls["Repository"], version=meta["Version"])
