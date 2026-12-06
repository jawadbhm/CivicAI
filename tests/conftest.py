import pytest
@pytest.fixture(autouse=True)
def local_experimental_mode(monkeypatch):
    # Historical API tests explicitly exercise synthetic local mode.
    monkeypatch.setenv('CIVICAI_EXPERIMENTAL_TEXT','1')
