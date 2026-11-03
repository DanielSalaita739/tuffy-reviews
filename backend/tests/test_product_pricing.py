from fastapi.testclient import TestClient
from backend.main import create_app
from backend.database import connect


def test_pricing_endpoint_reads_saved_observations_without_modifying_them(tmp_path):
    path = tmp_path / 'prices.sqlite3'
    with TestClient(create_app(path)) as client:
        with connect(path) as db:
            db.execute("INSERT INTO products(product_id,product_name,price,currency,is_demo) VALUES('REAL','Real product',12.99,'USD',0)")
            db.execute("INSERT INTO products(product_id,product_name) VALUES('EMPTY','Empty product')")
        route = '/api/products/REAL/pricing'
        initial = client.get(route).json()
        assert initial == dict(productId='REAL',price=12.99,lowestPrice=None,currency='USD',history=[])
        assert client.get('/api/products/EMPTY/pricing').json()['price'] is None
        assert client.get('/api/products/MISSING/pricing').status_code == 404
        with connect(path) as db:
            for id, price, date in [('later',20,'2026-11-02T10:00:00-08:00'),('earlier',0,'2026-11-02T16:00:00+00:00')]:
                db.execute('INSERT INTO price_records VALUES(?,?,?,?,?,?)',(id,'REAL','Walmart',price,'USD',date))
        result = client.get(route).json()
        assert result['price'] == 20
        assert result['lowestPrice'] == 0
        assert [r['price'] for r in result['history']] == [0,20]
        assert all(r['productId']=='REAL' and r['currency']=='USD' for r in result['history'])
        assert client.get('/api/products/EMPTY/pricing').json()['history'] == []
        with connect(path) as db:
            assert db.execute('SELECT count(*) FROM price_records').fetchone()[0] == 2
            assert db.execute("SELECT price FROM products WHERE product_id='REAL'").fetchone()[0] == 12.99
            db.execute("UPDATE price_records SET currency='EUR' WHERE id='later'")
        assert client.get(route).status_code == 503
        with connect(path) as db:
            db.execute("UPDATE price_records SET currency='USD',captured_at='invalid' WHERE id='later'")
        assert client.get(route).status_code == 503
