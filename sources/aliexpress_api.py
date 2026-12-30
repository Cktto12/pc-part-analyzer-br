"""AliExpress Open Platform + Portals Affiliate API connector (stdlib only).

Reads credentials from environment variables or `<repo>/.env`:
  - ALIEXPRESS_APP_KEY
  - ALIEXPRESS_APP_SECRET
  - ALIEXPRESS_TRACKING_ID (optional, enables promotion_link output)
"""

import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_ENDPOINT = "https://api-sg.aliexpress.com/sync"
_ENV_LOADED = False


def load_local_env(env_path=None):
    """Load KEY=VALUE pairs from `.env` into os.environ without overriding existing vars."""
    global _ENV_LOADED
    if env_path is None:
        if _ENV_LOADED:
            return
        env_path = os.path.join(BASE_DIR, ".env")
        _ENV_LOADED = True

    if not os.path.isfile(env_path):
        return

    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                if key.startswith("export "):
                    key = key[len("export "):].strip()
                value = value.strip()
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError as exc:
        print(f"Warning: could not read .env at {env_path}: {exc}")


def is_configured():
    """Return True when both ALIEXPRESS_APP_KEY and ALIEXPRESS_APP_SECRET are set."""
    load_local_env()
    return bool(
        str(os.environ.get("ALIEXPRESS_APP_KEY", "")).strip()
        and str(os.environ.get("ALIEXPRESS_APP_SECRET", "")).strip()
    )


def _sign_params(params, app_secret):
    """Compute AliExpress Open Platform HMAC-SHA256 uppercase hex signature."""
    canonical_str = "".join(f"{k}{params[k]}" for k in sorted(params.keys()) if k != "sign" and params[k] is not None)
    return hmac.new(
        str(app_secret).encode("utf-8"),
        canonical_str.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest().upper()


def _parse_float(val, default=0.0):
    if isinstance(val, (int, float)):
        return float(val)
    txt = str(val or "").strip()
    if not txt:
        return default
    cleaned = re.sub(r"[^\d.,-]", "", txt)
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return default


def _parse_positive_pct(raw_rate):
    if raw_rate is None:
        return None
    if isinstance(raw_rate, (int, float)):
        val = float(raw_rate)
        return val if 0.0 <= val <= 100.0 else None
    m = re.search(r"(\d+(?:[.,]\d+)?)", str(raw_rate))
    if not m:
        return None
    val = float(m.group(1).replace(",", "."))
    return val if 0.0 <= val <= 100.0 else None


def parse_api_products(payload, ship_from_br=False):
    """Normalize `aliexpress.affiliate.product.query` JSON payload to internal item dicts."""
    if not isinstance(payload, dict):
        return []

    resp = payload.get("aliexpress_affiliate_product_query_response") or {}
    resp_result = resp.get("resp_result") or {}
    result = resp_result.get("result") or {}
    products_obj = result.get("products") or {}
    raw_list = products_obj.get("product") or []
    if isinstance(raw_list, dict):
        raw_list = [raw_list]
    if not isinstance(raw_list, list):
        return []

    normalized = []
    for prod in raw_list:
        if not isinstance(prod, dict):
            continue
        pid = str(prod.get("product_id") or "").strip()
        title = str(prod.get("product_title") or "").strip()
        if not pid or not title:
            continue

        price = _parse_float(prod.get("target_sale_price"), 0.0)
        if price <= 0.0:
            price = _parse_float(prod.get("target_app_sale_price"), 0.0)
        if price <= 0.0:
            continue

        url = str(prod.get("promotion_link") or prod.get("product_detail_url") or "").strip()
        seller_name = str(prod.get("shop_name") or "").strip()
        seller_lower = seller_name.lower()

        is_choice = bool(prod.get("is_choice"))
        is_official = ("official" in seller_lower) or ("oficial" in seller_lower) or is_choice

        orders_raw = prod.get("lastest_volume")
        try:
            orders = int(orders_raw or 0)
        except (TypeError, ValueError):
            orders = 0

        ship_flag = bool(ship_from_br)
        prod_ship_country = str(prod.get("ship_from_country") or prod.get("warehouse_country") or "").strip().upper()
        if prod_ship_country == "BR":
            ship_flag = True

        api_metrics = {
            "positive_pct": _parse_positive_pct(prod.get("evaluate_rate")),
            "orders": orders,
            "is_official": is_official,
            "ship_from_br": ship_flag,
        }

        normalized.append({
            "product_id": pid,
            "title": title,
            "price": round(price, 2),
            "url": url,
            "ship_from_br": ship_flag,
            "seller_name": seller_name,
            "api_metrics": api_metrics,
        })

    return normalized


def search_products(keywords, ship_from_br=False, page_size=40, page_no=1, timeout=15):
    """Query AliExpress Open Platform affiliate product search API.

    Returns normalized list[dict] on success, or None when unconfigured or on error.
    """
    if not is_configured():
        return None

    app_key = str(os.environ.get("ALIEXPRESS_APP_KEY", "")).strip()
    app_secret = str(os.environ.get("ALIEXPRESS_APP_SECRET", "")).strip()
    tracking_id = str(os.environ.get("ALIEXPRESS_TRACKING_ID", "")).strip()

    clean_keywords = re.sub(r"\s+", " ", str(keywords or "").replace("-", " ")).strip()
    if not clean_keywords:
        return []

    params = {
        "method": "aliexpress.affiliate.product.query",
        "app_key": app_key,
        "sign_method": "sha256",
        "timestamp": str(int(time.time() * 1000)),
        "keywords": clean_keywords,
        "target_currency": "BRL",
        "target_language": "PT",
        "ship_to_country": "BR",
        "page_size": str(int(page_size)),
        "page_no": str(int(page_no)),
    }
    if tracking_id:
        params["tracking_id"] = tracking_id
    if ship_from_br:
        params["ship_from_country"] = "BR"

    params["sign"] = _sign_params(params, app_secret)

    query_str = urllib.parse.urlencode(params)
    url = f"{API_ENDPOINT}?{query_str}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "pc-part-analyzer-br/1.0",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
        payload = json.loads(raw)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"AliExpress API request failed for '{clean_keywords}' (BR={ship_from_br}): {exc}")
        return None

    if "error_response" in payload:
        err = payload.get("error_response") or {}
        print(
            f"AliExpress API error for '{clean_keywords}' (BR={ship_from_br}): "
            f"{err.get('code')} - {err.get('msg') or err.get('sub_msg')}"
        )
        return None

    return parse_api_products(payload, ship_from_br=ship_from_br)
