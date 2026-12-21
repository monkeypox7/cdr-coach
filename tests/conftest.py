"""Tests run on the production rule profile, Guidelines (Career Episode Guidelines.docx), unless a test or module is
marked @pytest.mark.mech: those were written against the Mech template numbers (about 700 words, PEA 150+, optional
sections) and run on Mech. tests/test_profile_guidelines.py holds the Guidelines-only checks.
CE_TEST_PROFILE=mech pytest runs the whole suite on Mech instead (the Guidelines asserts will differ)."""
import os

import pytest

from core import templates


def pytest_configure(config):
    config.addinivalue_line("markers", "mech: runs on the Mech rule profile (CE_RULES=mech), not the default Guidelines")


@pytest.fixture(autouse=True)
def _rule_profile(request):
    templates.use("mech" if request.node.get_closest_marker("mech") else os.getenv("CE_TEST_PROFILE") or "guidelines")
    yield
    templates.use("guidelines")
