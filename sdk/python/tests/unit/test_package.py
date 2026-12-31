from importlib.metadata import version

import kaukab


def test_package_version_matches_distribution_metadata() -> None:
    assert kaukab.__version__ == version("kaukab")


def test_package_exposes_expected_public_surface() -> None:
    assert kaukab.__all__ == [
        "Agent",
        "AgentStatus",
        "Kaukab",
        "KaukabAPIError",
        "KaukabConfigurationError",
        "KaukabConnectionError",
        "KaukabError",
        "KaukabResponseError",
        "KaukabTimeoutError",
        "__version__",
    ]


def test_public_exports_are_importable() -> None:
    assert kaukab.Agent is not None
    assert kaukab.AgentStatus is not None
    assert kaukab.Kaukab is not None
    assert kaukab.KaukabAPIError is not None
    assert kaukab.KaukabConfigurationError is not None
    assert kaukab.KaukabConnectionError is not None
    assert kaukab.KaukabError is not None
    assert kaukab.KaukabResponseError is not None
    assert kaukab.KaukabTimeoutError is not None
