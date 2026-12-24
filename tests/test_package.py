"""Smoke test: the package installs and imports."""

from importlib.metadata import version

import alm_engine


def test_installed_version_matches_package() -> None:
    assert version("alm-engine") == alm_engine.__version__
