from importlib.metadata import version

import kaukab


def test_package_version_matches_distribution_metadata() -> None:
    assert kaukab.__version__ == version("kaukab")


def test_package_exposes_only_the_initial_public_surface() -> None:
    assert kaukab.__all__ == ["__version__"]
