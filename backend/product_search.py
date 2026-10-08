"""Search the small local product catalog; never fetch a retailer website."""
import re
from urllib.parse import parse_qsl, urlencode, urlsplit

from fastapi import HTTPException
from pydantic import BaseModel

from . import database


class ProductResult(BaseModel):
    productId: str
    productName: str
    brand: str | None
    retailer: str | None
    productUrl: str | None
    image: str | None
    price: float | None
    currency: str | None
    rating: float | None
    isDemo: bool


def canonical_url(value):
    if not re.match(r"^[a-z][a-z0-9+.-]*:", value, re.I):
        value = "https://" + value
    try:
        parts = urlsplit(value)
        if (parts.scheme.lower() not in {"http", "https"} or not parts.hostname
                or parts.username is not None or parts.password is not None
                or any(char.isspace() for char in value)):
            raise ValueError()
        host = parts.hostname.lower().removeprefix("www.")
        port = parts.port  # Also validates malformed ports.
        if port is not None and not ((parts.scheme == "http" and port == 80)
                                     or (parts.scheme == "https" and port == 443)):
            host += f":{port}"
        # Preserve parameters that may identify a product, such as ?id=123.
        query = sorted((key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True)
                       if not key.lower().startswith("utm_") and key.lower() not in {"ref", "tag"})
        return host, parts.path.rstrip("/") or "/", urlencode(query)
    except ValueError:
        raise HTTPException(400, "Enter a valid HTTP or HTTPS product link.") from None


def product_url_key(value):
    """Compare Walmart item aliases while preserving possible variant parameters."""
    host, path, query = canonical_url(value)
    if host == "walmart.com":
        item = re.fullmatch(r"/ip/(?:[^/]+/)?([0-9]+)", path)
        if item:
            path = f"/ip/{item.group(1)}"
    return host, path, query


def search_products(path, query):
    query = query.strip()
    if not query:
        raise HTTPException(400, "Enter a product name or link.")
    if len(query) > 500:
        raise HTTPException(400, "Use a product name or link of 500 characters or fewer.")
    if any(ord(char) < 32 and not char.isspace() for char in query):
        raise HTTPException(400, "Enter a valid product name or link.")
    is_url = bool(re.match(r"^[a-z][a-z0-9+.-]*:", query, re.I)
                  or query.lower().startswith("www.")
                  or re.match(r"^[^\s/]+\.[^\s/]+/", query))
    target = product_url_key(query) if is_url else None
    words = query.casefold().split()
    with database.connect(path) as db:
        rows = db.execute("SELECT * FROM products ORDER BY product_name, product_id").fetchall()
    matches = []
    for row in rows:
        if is_url:
            if not row["product_url"]:
                continue
            try:
                if product_url_key(row["product_url"]) != target:
                    continue
            except HTTPException:
                continue
        elif not all(word in f"{row['product_name']} {row['brand'] or ''}".casefold() for word in words):
            continue
        matches.append(product_result(row))
    return matches


def product_result(row):
    return ProductResult(
        productId=row["product_id"], productName=row["product_name"],
        brand=row["brand"], retailer=row["retailer"], productUrl=row["product_url"],
        image=row["image_path"], price=row["price"], currency=row["currency"],
        rating=row["rating"], isDemo=bool(row["is_demo"]),
    )


def get_product(path, product_id):
    with database.connect(path) as db:
        row = db.execute("SELECT * FROM products WHERE product_id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "This product is no longer available. Return to search results and search again.")
    return product_result(row)
