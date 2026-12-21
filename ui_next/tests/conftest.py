import pytest


@pytest.fixture(autouse=True)
def _no_sign_in(monkeypatch):
    """The screens are tested without the sign-in page; tests/test_login.py turns it on for itself."""
    monkeypatch.setenv("CE_LOGIN", "off")
