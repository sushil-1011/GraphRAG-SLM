import pytest

from config import Config
from src.index import Index
from src.ingestion import demo


@pytest.fixture(scope="session")
def index():
    return Index(demo(), Config()).connect()
