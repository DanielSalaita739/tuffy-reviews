"""Startup uses the bundled snapshot, never a website or the user's database."""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.database import HERE, connect, initialize
from backend.import_product import save_real_product
from backend.main import create_app

ROOT = HERE.parent
SOURCE = HERE / 'real_products' / 'logitech-m185-walmart.json'
SNAPSHOT = json.loads(SOURCE.read_text())


def test_fresh_startup_supports_name_and_walmart_page_lookup(tmp_path):
    path = tmp_path / 'new catalog' / 'products.sqlite3'
    ids = []
    for _ in range(2):
        with TestClient(create_app(path, bootstrap_product=True)) as client:
            assert client.get('/health').status_code == 200
            by_name = client.get('/api/products', params={'q': 'Logitech M185'}).json()
            assert len(by_name) == 1
            url = 'https://www.walmart.com/ip/any-slug/16207314?utm_source=demo'
            assert client.get('/api/products', params={'q': url}).json() == by_name
            product_id = by_name[0]['productId']
            ids.append(product_id)
            assert client.get(f'/api/products/{product_id}').json() == by_name[0]
            assert by_name[0]['isDemo'] is False
    assert ids[0] == ids[1]
    with connect(path) as db:
        assert db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0] == 5
        assert db.execute('SELECT COUNT(*) FROM analyses').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM price_records').fetchone()[0] == 0


def test_startup_preserves_existing_identity_fields_and_linked_data(tmp_path):
    path = tmp_path / 'existing.sqlite3'
    initialize(path)
    with connect(path) as db:
        db.execute('INSERT INTO products (product_id, product_name, product_url, price, rating, is_demo) VALUES (?, ?, ?, ?, ?, 0)',
                   ('TEAM-ID', 'Teammate name', SNAPSHOT['product_url'], 8.5, None))
        db.execute("INSERT INTO products (product_id, product_name) VALUES ('OTHER', 'Keep other')")
        db.execute("INSERT INTO reviews (review_id, product_id, review_text) VALUES ('R1', 'TEAM-ID', 'Keep review')")
        db.execute("""INSERT INTO analyses (product_id, trust_score, suspicious_review_percentage, total_reviews, confidence, summary, pros_json, cons_json)
                   VALUES ('TEAM-ID', 80, 10, 1, 'low', 'Keep analysis', '[]', '[]')""")
        db.execute("""INSERT INTO price_records (id, product_id, retailer_id, price, currency, captured_at)
                   VALUES ('PRICE1', 'TEAM-ID', 'Walmart', 8.5, 'USD', '2026-11-01')""")
        before = {table: [dict(row) for row in db.execute(f'SELECT * FROM {table}')]
                  for table in ['products', 'reviews', 'analyses', 'price_records']}
    with TestClient(create_app(path, bootstrap_product=True)) as client:
        assert client.get('/api/products', params={'q': SNAPSHOT['product_url']}).json()[0]['productId'] == 'TEAM-ID'
    with connect(path) as db:
        for table, rows in before.items():
            after = [dict(row) for row in db.execute(f'SELECT * FROM {table}')]
            assert all(row in after for row in rows)


def test_parallel_insert_only_imports_do_not_duplicate_or_overwrite(tmp_path):
    path = tmp_path / 'parallel.sqlite3'
    initialize(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: save_real_product(path, SNAPSHOT, only_if_missing=True), range(4)))
    assert len({row['product_id'] for row in results}) == 1
    with connect(path) as db:
        assert db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 1


@pytest.mark.parametrize('duplicate', [False, True])
def test_conflicting_sample_or_duplicate_url_stops_startup(tmp_path, duplicate):
    path = tmp_path / 'conflict.sqlite3'
    initialize(path)
    with connect(path) as db:
        for n in range(2 if duplicate else 1):
            db.execute('INSERT INTO products (product_id, product_name, product_url, is_demo) VALUES (?, ?, ?, ?)',
                       (str(n), 'Keep', SNAPSHOT['product_url'], 0 if duplicate else 1))
    with pytest.raises(ValueError):
        with TestClient(create_app(path, bootstrap_product=True)):
            pass
    with connect(path) as db:
        assert db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == (2 if duplicate else 1)


def test_real_entrypoint_honors_custom_database(tmp_path):
    path = tmp_path / 'configured.sqlite3'
    result = subprocess.run([sys.executable, '-c',
        'from backend.main import app; from fastapi.testclient import TestClient\n'
        'with TestClient(app) as client:\n'
        ' assert len(client.get("/api/products", params={"q":"Logitech M185"}).json()) == 1\n'],
        cwd=ROOT, env={**os.environ, 'TUFFY_DB_PATH': str(path)}, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert path.exists()


def test_bad_snapshot_stops_startup_without_saving_product(tmp_path, monkeypatch):
    read = Path.read_text
    def broken(path, *args, **kwargs):
        return '{invalid json' if path == SOURCE else read(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', broken)
    path = tmp_path / 'bad.sqlite3'
    with pytest.raises(ValueError):
        with TestClient(create_app(path, bootstrap_product=True)):
            pass
    with connect(path) as db:
        assert db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 0


@pytest.mark.skipif(os.name == 'nt', reason='macOS launcher uses bash')
def test_mac_launcher_uses_project_directory_even_with_spaces(tmp_path):
    project = tmp_path / 'project with spaces'
    python = project / '.venv' / 'bin' / 'python'
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/sh\npwd\nprintf "%s\\n" "$@"\n')
    python.chmod(0o755)
    script = project / 'launch-tuffy-reviews.command'
    shutil.copyfile(ROOT / script.name, script)
    result = subprocess.run(['bash', str(script)], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert str(project) in result.stdout
    assert 'backend.main:app' in result.stdout
    assert '127.0.0.1' in result.stdout
    python.unlink()
    result = subprocess.run(['bash', str(script)], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 1
    assert 'one-time setup' in result.stdout
