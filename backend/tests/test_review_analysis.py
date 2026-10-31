import json
import pytest
from fastapi.testclient import TestClient
from backend import database
from backend.main import create_app
from backend.seed_product import seed_sample_product
from backend.seed_analysis import seed_sample_analysis


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "analysis.sqlite3"
    seed_sample_product(path)
    seed_sample_analysis(path)
    with database.connect(path) as db:
        db.execute("INSERT INTO products (product_id, product_name, is_demo) VALUES ('OTHER', 'Other Product', 0), ('EMPTY', 'Empty Product', 0)")
        db.execute("""INSERT INTO analyses VALUES ('OTHER', 45, 30, 12, 'low', 'negative', 'Other summary', '["Cost"]', '["Quality"]')""")
    with TestClient(create_app(path)) as client:
        yield client, path


def test_product_matching_sentiment_and_sample_label(catalog):
    client, _ = catalog
    sample = client.get("/api/products/P12345/analysis")
    assert sample.status_code == 200
    assert sample.json()["isSample"] is True
    assert sample.json()["sentiment"] is None
    assert sample.json()["confidence"] == "high"
    other = client.get("/api/products/OTHER/analysis").json()
    assert other["productId"] == "OTHER"
    assert other["summary"] == "Other summary"
    assert other["isSample"] is False
    assert other["sentiment"] == "negative"
    assert other["confidence"] == "low"


def test_missing_analysis_is_404(catalog):
    for product_id, expected_status in [
        ("EMPTY", 404),
        ("MISSING", 404),
        ("' OR 1=1 --", 422),
    ]:
        response = catalog[0].get(
            f"/api/products/{product_id}/analysis"
        )
        assert response.status_code == expected_status


@pytest.mark.parametrize("contents", ["not json", '{"bad": true}', '[123]'])
def test_unreadable_analysis_reports_retryable_error(catalog, contents):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("UPDATE analyses SET pros_json=? WHERE product_id='P12345'", (contents,))
    response = client.get("/api/products/P12345/analysis")
    assert response.status_code == 503
    assert "could not be read" in response.json()["detail"]


def test_database_failure_and_recovery(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("ALTER TABLE analyses RENAME TO unavailable_analyses")
    assert client.get("/api/products/P12345/analysis").status_code == 503
    with database.connect(path) as db:
        db.execute("ALTER TABLE unavailable_analyses RENAME TO analyses")
    assert client.get("/api/products/P12345/analysis").status_code == 200


def test_older_database_upgrades_without_replacing_analysis(catalog):
    client, path = catalog
    with database.connect(path) as db:
        db.execute("ALTER TABLE analyses DROP COLUMN sentiment")
    database.initialize(path)
    database.initialize(path)
    with TestClient(create_app(path)) as restarted:
        result = restarted.get("/api/products/OTHER/analysis").json()
        assert result["summary"] == "Other summary"
        assert result["confidence"] == "low"
        assert result["sentiment"] is None


def test_optional_sentiment_is_stored_and_preserved_by_legacy_seed(catalog, tmp_path, monkeypatch):
    client, path = catalog
    from backend import seed_analysis
    data = json.loads(seed_analysis.SAMPLE_PATH.read_text())
    data["sentiment"] = "mixed"
    sample_path = tmp_path / "provided-analysis.json"
    sample_path.write_text(json.dumps(data))
    original = seed_analysis.SAMPLE_PATH
    monkeypatch.setattr(seed_analysis, "SAMPLE_PATH", sample_path)
    seed_sample_analysis(path)
    assert client.get("/api/products/P12345/analysis").json()["sentiment"] == "mixed"
    monkeypatch.setattr(seed_analysis, "SAMPLE_PATH", original)
    seed_sample_analysis(path)
    assert client.get("/api/products/P12345/analysis").json()["sentiment"] == "mixed"
