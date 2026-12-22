from importlib.metadata import version as distribution_version
from typing import Any

DISTRIBUTION: str = "infobim"


def __getattr__(name: str) -> Any:
    """
    ``infobim.__version__``: the version of the installed InfoBIM distribution, the same one ``infobim --version`` reports.

    It is read from the metadata of the distribution on access, not on import, so importing ``infobim`` does not need the distribution to be installed;
    asking for the version does, and fails with ``PackageNotFoundError`` when it is not.
    """
    if name == "__version__":
        return distribution_version(DISTRIBUTION)

    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
