import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app as flask_app
from db import init_db


@pytest.fixture
def client(tmp_path):
    test_db = str(tmp_path / "test_otel.db")
    flask_app.config["TESTING"] = True
    flask_app.config["DATABASE"] = test_db
    init_db(test_db)
    return flask_app.test_client()
