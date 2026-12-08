"""Compatibility wrapper: the logic lives in backend/seed_m185_price_history.py.

Prefer: python -m backend.seed_m185_price_history [--db PATH]
"""
from backend.seed_m185_price_history import main

if __name__ == "__main__":
    main()
