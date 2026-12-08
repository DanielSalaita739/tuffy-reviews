import json
import pytest
from fastapi.testclient import TestClient
from backend import database
from backend.main import create_app
from backend.saved_review_pipeline import import_review_snapshot

SOURCE = database.HERE / 'real_products' / 'logitech-m185-reviews.json'


def test_real_snapshot_reaches_both_tabs_and_is_repeatable(tmp_path):
    path = tmp_path / 'db.sqlite3'
    for _ in range(2):
        with TestClient(create_app(path, bootstrap_product=True)) as client:
            product = client.get('/api/products',params={'q':'Logitech M185'}).json()[0]
            pid = product['productId']
            reviews = client.get(f'/api/products/{pid}/reviews').json()['reviews']
            analysis = client.get(f'/api/products/{pid}/analysis').json()
            assert len(reviews) == 5
            assert {r['rating'] for r in reviews} == {1,5}
            assert all(r['productId'] == pid and r['sourceUrl'].endswith('/16207314') for r in reviews)
            assert analysis['totalReviews'] == 5
            assert analysis['confidence'] == 'low'
            assert not analysis['isSample']
            assert len(analysis['reviewResults']) == 5
            assert 'subset' in analysis['summary']
            assert 'VADER' in analysis['summary']
            assert analysis['pros'] == ['Comfortable to use']
            assert analysis['cons'] == ['Reported missing included component']
            assert analysis['sentiment'] in {'positive', 'negative', 'neutral', 'mixed'}
            assert sum(r['title'] == 'Short excerpt — Blue variant' for r in reviews) == 3
            assert 'excerpts' in analysis['confidenceExplanation']
            assert client.get('/api/products/UNKNOWN/reviews').status_code == 404


@pytest.mark.parametrize('change', ['wrong_product','bad_rating','blank_text','bad_date','bad_source'])
def test_invalid_snapshot_never_partially_imports(tmp_path,change):
    path = tmp_path/'db.sqlite3'
    with TestClient(create_app(path,bootstrap_product=True)) as client:
        pid = client.get('/api/products',params={'q':'Logitech'}).json()[0]['productId']
    data = json.loads(SOURCE.read_text())
    if change == 'wrong_product': data['product_url'] += 'wrong'
    if change == 'bad_source': data['source_url'] = 'javascript:alert(1)'
    if change == 'bad_rating': data['reviews'][1]['rating'] = 9
    if change == 'blank_text': data['reviews'][1]['review_text'] = ' '
    if change == 'bad_date': data['reviews'][1]['review_date'] = 'yesterday'
    snapshot = tmp_path/'snapshot.json'
    snapshot.write_text(json.dumps(data))
    with pytest.raises(ValueError): import_review_snapshot(path,pid,snapshot)
    with database.connect(path) as db:
        assert db.execute('SELECT count(*) FROM reviews').fetchone()[0] == 5


def test_existing_analysis_preserved_and_other_product_untouched(tmp_path):
    path=tmp_path/'db.sqlite3'
    with TestClient(create_app(path,bootstrap_product=True)) as client:
        pid=client.get('/api/products',params={'q':'Logitech'}).json()[0]['productId']
    with database.connect(path) as db:
        db.execute("UPDATE analyses SET summary='Teammate generated analysis' WHERE product_id=?",(pid,))
        db.execute("INSERT INTO products(product_id,product_name) VALUES ('OTHER','Other')")
    import_review_snapshot(path,pid,SOURCE)
    with database.connect(path) as db:
        assert db.execute('SELECT summary FROM analyses WHERE product_id=?',(pid,)).fetchone()[0]=='Teammate generated analysis'
        assert db.execute("SELECT count(*) FROM reviews WHERE product_id='OTHER'").fetchone()[0]==0
    with pytest.raises(ValueError): import_review_snapshot(path,'OTHER',SOURCE)


def test_deduplicates_teammate_review_and_recalculates_owned_assessment(tmp_path):
    path = tmp_path / 'existing.sqlite3'
    database.initialize(path)
    from backend.import_product import save_real_product
    product = json.loads((database.HERE / 'real_products' / 'logitech-m185-walmart.json').read_text())
    pid = save_real_product(path, product, only_if_missing=True)['product_id']
    record = json.loads(SOURCE.read_text())['reviews'][0]
    with database.connect(path) as db:
        db.execute('''INSERT INTO reviews
            (review_id, product_id, reviewer_name, rating, review_text, review_date, source_url)
            VALUES ('TEAM-REVIEW', ?, ?, ?, ?, ?, ?)''',
            (pid, record['reviewer_name'], record['rating'], record['review_text'],
             record['review_date'], 'https://www.walmart.com/reviews/product/16207314'))
    assert import_review_snapshot(path, pid, SOURCE) == 4
    with database.connect(path) as db:
        assert db.execute('SELECT count(*) FROM reviews').fetchone()[0] == 5
        db.execute("INSERT INTO reviews(review_id,product_id,review_text) VALUES ('NEW',?,'Additional test review')",(pid,))
    assert import_review_snapshot(path, pid, SOURCE) == 0
    with database.connect(path) as db:
        assert db.execute('SELECT total_reviews FROM analyses').fetchone()[0] == 6
        results = json.loads(db.execute('SELECT review_results_json FROM review_authenticity_explanations').fetchone()[0])
        assert {r['reviewId'] for r in results} >= {'NEW','TEAM-REVIEW'}


def test_analysis_failure_rolls_back_review_import(tmp_path, monkeypatch):
    path = tmp_path / 'failed.sqlite3'
    database.initialize(path)
    from backend.import_product import save_real_product
    from backend import saved_review_pipeline
    product = json.loads((database.HERE / 'real_products' / 'logitech-m185-walmart.json').read_text())
    pid = save_real_product(path, product, only_if_missing=True)['product_id']
    def failed(_reviews):
        raise RuntimeError('Analysis unavailable')
    monkeypatch.setattr(saved_review_pipeline, 'calculate_authenticity', failed)
    with pytest.raises(RuntimeError, match='Analysis unavailable'):
        import_review_snapshot(path,pid,SOURCE)
    with database.connect(path) as db:
        assert db.execute('SELECT count(*) FROM reviews').fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM analyses').fetchone()[0] == 0


def test_regeneration_preserves_excerpt_confidence_after_existing_database_upgrade(tmp_path):
    from backend.offline_sentiment import classify_offline
    from backend.review_analysis_refresh import refresh_review_analysis

    path = tmp_path / "db.sqlite3"
    with TestClient(create_app(path, bootstrap_product=True)) as client:
        product_id = client.get("/api/products", params={"q": "Logitech"}).json()[0]["productId"]

    # Simulate a database from before excerpt provenance was stored.
    with database.connect(path) as db:
        db.execute("ALTER TABLE reviews DROP COLUMN is_excerpt")

    with TestClient(create_app(path, bootstrap_product=True)) as client:
        assert refresh_review_analysis(path, product_id, classifier=classify_offline)
        analysis = client.get(f"/api/products/{product_id}/analysis").json()
        assert analysis["totalReviews"] == 5
        assert analysis["confidence"] == "low"
        assert "excerpts" in analysis["confidenceExplanation"]
        assert len(client.get(f"/api/products/{product_id}/reviews").json()["reviews"]) == 5
