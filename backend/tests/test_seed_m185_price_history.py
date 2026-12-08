import os
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.database import connect
from backend.main import create_app
from backend.price_tracking import get_price_records
from backend.seed_m185_price_history import (
    DEMO_OBSERVATIONS,
    seed_price_history,
)

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL_PRODUCT_ID = "P7d1fe930a95f58ab942b45b9ad2084c3"


def records(path, product_id=ORIGINAL_PRODUCT_ID):
    with connect(path) as db:
        return get_price_records(db, product_id)


def run(command, **env):
    return subprocess.run(
        command,
        cwd=ROOT,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
    )


def test_one_command_works_on_a_fresh_database(tmp_path):
    path = tmp_path / "new-folder" / "demo.sqlite3"  # neither exists yet

    result = seed_price_history(path)

    assert result == {
        "product_id": ORIGINAL_PRODUCT_ID,
        "retailer_id": "Walmart",
        "inserted": 3,
        "skipped": 0,
    }
    saved = records(path)
    assert [r.price for r in saved] == [14.99, 11.99, 12.99]
    assert all(r.currency == "USD" and r.retailer_id == "Walmart" for r in saved)
    with connect(path) as db:
        rating = db.execute(
            "SELECT rating FROM products WHERE product_id = ?", (ORIGINAL_PRODUCT_ID,)
        ).fetchone()["rating"]
    assert rating == 4.5


def test_record_ids_match_the_original_script(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)

    expected = [
        "DEMO-" + str(uuid5(NAMESPACE_URL, f"{ORIGINAL_PRODUCT_ID}:Walmart:{when}"))
        for _, when in DEMO_OBSERVATIONS
    ]
    assert [r.id for r in records(path)] == expected


def test_repeating_the_seed_changes_nothing(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)
    before = records(path)

    again = seed_price_history(path)

    assert (again["inserted"], again["skipped"]) == (0, 3)
    assert records(path) == before


def test_only_the_missing_observation_is_restored(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)
    before = records(path)
    with connect(path) as db:
        db.execute("DELETE FROM price_records WHERE id = ?", (before[1].id,))

    again = seed_price_history(path)

    assert (again["inserted"], again["skipped"]) == (1, 2)
    assert records(path) == before


def test_a_conflicting_stored_observation_stops_the_seed_and_rolls_back(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)
    first, second, _ = records(path)
    with connect(path) as db:
        db.execute("DELETE FROM price_records WHERE id = ?", (first.id,))  # missing
        db.execute("UPDATE price_records SET price = 99.99 WHERE id = ?", (second.id,))  # wrong
    before = records(path)

    with pytest.raises(ValueError, match="differs from the demo data"):
        seed_price_history(path)

    assert records(path) == before  # the missing first one was NOT added back
    assert len(before) == 2


def test_an_existing_product_keeps_its_own_id_and_details(tmp_path):
    path = tmp_path / "demo.sqlite3"
    with TestClient(create_app(path)):
        pass  # creates the empty database
    with connect(path) as db:
        db.execute(
            "INSERT INTO products(product_id, product_name, product_url, price, currency, rating, is_demo)"
            " VALUES('EXISTING-M185', 'Logitech M185',"
            " 'https://www.walmart.com/ip/Logitech-M185-Wireless-Computer-Mouse/16207314',"
            " 19.99, 'USD', 4.0, 0)"
        )

    result = seed_price_history(path)

    assert result["product_id"] == "EXISTING-M185"
    assert len(records(path, "EXISTING-M185")) == 3
    with connect(path) as db:
        rows = db.execute("SELECT product_id, price, rating FROM products").fetchall()
    assert [tuple(row) for row in rows] == [("EXISTING-M185", 19.99, 4.0)]


def test_seeding_first_then_starting_the_backend_keeps_prices_and_adds_reviews(tmp_path):
    """The fresh-laptop order: run the seed, then start the app (twice)."""
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)
    before = records(path)
    review_counts = []

    for _ in range(2):  # a restart must not duplicate anything
        with TestClient(create_app(path, bootstrap_product=True)):
            pass
        with connect(path) as db:
            assert db.execute("SELECT count(*) FROM products").fetchone()[0] == 1
            review_counts.append(db.execute("SELECT count(*) FROM reviews").fetchone()[0])
        assert records(path) == before

    assert review_counts[0] > 0
    assert review_counts[0] == review_counts[1]


def test_seeded_demo_drives_the_pricing_and_best_deal_endpoints(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)

    with TestClient(create_app(path)) as client:
        pricing = client.get(f"/api/products/{ORIGINAL_PRODUCT_ID}/pricing").json()
        deal = client.get(
            f"/api/products/{ORIGINAL_PRODUCT_ID}/best-deal",
            params={"retailer_id": "Walmart"},
        )

    assert (pricing["price"], pricing["lowestPrice"]) == (12.99, 11.99)
    assert [p["price"] for p in pricing["history"]] == [14.99, 11.99, 12.99]
    assert deal.status_code == 200
    assert deal.json()["best_deal_score"] == 91.38


def test_importing_the_seed_modules_touches_no_database(tmp_path):
    # Import in a copy of the source so the default database location
    # (backend/data/) is covered as well as TUFFY_DB_PATH.
    repo = tmp_path / "repo"
    shutil.copytree(
        database.HERE,
        repo / "backend",
        ignore=shutil.ignore_patterns("data", "__pycache__", "tests"),
    )
    shutil.copy2(ROOT / "seed_price_history_demo.py", repo)
    env_db = tmp_path / "from-env.sqlite3"
    env = {**os.environ, "TUFFY_DB_PATH": str(env_db)}
    env.pop("PYTHONPATH", None)

    for statement in (
        "import backend.seed_m185_price_history",
        "import seed_price_history_demo",
    ):
        result = subprocess.run(
            [sys.executable, "-B", "-c", statement],
            cwd=repo, env=env, capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout == ""

    assert not env_db.exists()
    assert not (repo / "backend" / "data").exists()


@pytest.mark.parametrize(
    "command",
    [
        [sys.executable, "-m", "backend.seed_m185_price_history"],
        [sys.executable, "seed_price_history_demo.py"],  # the original entry point
    ],
    ids=["module", "original-script"],
)
def test_command_line_uses_tuffy_db_path(tmp_path, command):
    path = tmp_path / "from-env.sqlite3"

    result = run(command, TUFFY_DB_PATH=str(path))

    assert result.returncode == 0, result.stderr
    assert "synthetic" in result.stdout
    assert len(records(path)) == 3


def test_explicit_db_argument_beats_tuffy_db_path(tmp_path):
    env_db, chosen_db = tmp_path / "env.sqlite3", tmp_path / "chosen.sqlite3"

    result = run(
        [sys.executable, "-m", "backend.seed_m185_price_history", "--db", str(chosen_db)],
        TUFFY_DB_PATH=str(env_db),
    )

    assert result.returncode == 0, result.stderr
    assert len(records(chosen_db)) == 3
    assert not env_db.exists()


def test_command_line_reports_a_conflict_without_a_traceback(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed_price_history(path)
    with connect(path) as db:
        db.execute("UPDATE price_records SET price = 99.99 WHERE price = 11.99")

    result = run([sys.executable, "-m", "backend.seed_m185_price_history"], TUFFY_DB_PATH=str(path))

    assert result.returncode != 0
    assert "was not seeded" in result.stderr
    assert "Traceback" not in result.stderr
