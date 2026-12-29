#!/usr/bin/env python3
"""Standalone Brazilian Motherboard Scraper with Local / International (ICMS) / Uncertain origin flags.

Sources:
  1. KaBuM! BR (live catalog & LGA1700 DDR4 / AM5 / LGA1851 shelves)
  2. Zoom BR (live aggregator shelves with retry)
  3. HardwareBarato BR (/produtos/placas-mae)
  4. Cross-check against data/promos_cache.json matched_deals (strictly filtered)

Only replaces db["motherboards"] when run standalone.
"""

import concurrent.futures
import html
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime

from promo_radar import _NON_MOBO_TITLE_RE, extract_mobo_specs_from_text

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "hardware_db.json")
PROMOS_PATH = os.path.join(BASE_DIR, "data", "promos_cache.json")

KABUM_BASE_URL = "https://www.kabum.com.br"
ZOOM_BASE_URL = "https://www.zoom.com.br"
HB_BASE_URL = "https://www.hardwarebarato.com"

SCRAPER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

KABUM_MOBO_SHELVES = [
    "/busca/placa-mae-lga-1700-ddr4?page_number=1&page_size=40",
    "/busca/placa-mae-lga-1700?page_number=1&page_size=40",
    "/busca/placa-mae-b760-ddr4?page_number=1&page_size=30",
    "/busca/placa-mae-h610-ddr4?page_number=1&page_size=30",
    "/hardware/placas-mae?page_number=1&page_size=60",
    "/hardware/placas-mae?page_number=2&page_size=60",
    "/busca/placa-mae-am5?page_number=1&page_size=40",
    "/busca/placa-mae-lga-1851?page_number=1&page_size=30",
]

ZOOM_MOBO_SHELVES = [
    "/placa-mae",
    "/placa-mae?page=2",
    "/search?q=placa+mae+lga+1700+ddr4",
    "/search?q=placa+mae+b760+ddr4",
    "/search?q=placa+mae+h610+ddr4",
]

# Confirmed Brazilian domestic retailers (note: Amazon BR / Shopee / Mercado Livre omitted from
# auto-local because they also host international/import sellers — marked uncertain unless confirmed)
KNOWN_LOCAL_BR_STORES_RE = re.compile(
    r"\b(?:"
    r"kabum!?|pichau|terabyte(?:shop)?|gk[- ]?info(?:store)?|pato[- ]?loco|"
    r"guerra[- ]?digital|waz|oficina[- ]?dos[- ]?bits|inpower|gigantec|"
    r"venturi|magazine[- ]?luiza|magalu|casas[- ]?bahia|fast[- ]?shop|"
    r"kalunga|carrefour|alligator[- ]?shop|itx[- ]?gamer|shopinfo|miranda|"
    r"fgtec|ciapc|lojadomercado|performance[- ]?solutions|microgem|"
    r"atual|referencia|refer[êe]ncia"
    r")\b",
    re.IGNORECASE,
)

# Confirmed international marketplaces / import phrasing
INTL_MARKER_RE = re.compile(
    r"\b(?:"
    r"aliexpress|ali\s*express|banggood|temu|shein|gearbest|dhgate|newegg|"
    r"compra\s+internacional|envio\s+internacional|envio\s+do\s+exterior|"
    r"envio\s+da\s+china|importad[oa]|remessa\s+conforme|direto\s+da\s+china|"
    r"produto\s+internacional|imposto\s+de\s+importa[çc][ãa]o"
    r")\b",
    re.IGNORECASE,
)

LOCAL_OVERRIDE_RE = re.compile(
    r"\b(?:envio\s+do\s+brasil|estoque\s+no\s+brasil|envio\s+imediato\s+br(?:asil)?|"
    r"armaz[ée]m\s+(?:no\s+)?brasil|pronta\s+entrega\s+no\s+brasil|nota\s+fiscal)\b",
    re.IGNORECASE,
)

GENERIC_UNCERTAIN_STORES = {
    "", "zoom br", "zoom", "e-commerce br", "ecommerce br", "hardwarebarato",
    "hardware barato", "loja", "loja br", "promo br", "buscape", "buscapé",
}

KNOWN_MOBO_BRANDS = {
    "asus": "ASUS",
    "msi": "MSI",
    "gigabyte": "Gigabyte",
    "asrock": "ASRock",
    "biostar": "Biostar",
    "maxsun": "Maxsun",
    "colorful": "Colorful",
    "duex": "Duex",
    "husky": "Husky",
    "pichau": "Pichau",
    "mancer": "Mancer",
    "superframe": "SuperFrame",
    "soyo": "Soyo",
    "machinist": "Machinist",
    "huananzhi": "Huananzhi",
    "nzxt": "NZXT",
    "evga": "EVGA",
    "aorus": "Gigabyte",
    "galax": "Galax",
    "pcware": "PCWare",
    "brazilpc": "BrazilPC",
    "bluecase": "Bluecase",
    "revenger": "Revenger",
    "t-dagger": "T-Dagger",
}


def classify_mobo_origin(name, store_name="", offer_url="", is_international=False):
    """Classify a motherboard listing as local (BR), international (ICMS/Import), or uncertain.

    Returns: (origin, origin_label, origin_note)
    """
    nm = str(name or "")
    st = str(store_name or "").strip()
    url = str(offer_url or "").strip()
    combo = f"{nm} {st} {url}"
    st_low = st.lower().strip()
    url_low = url.lower()

    has_local_override = bool(LOCAL_OVERRIDE_RE.search(f"{nm} {st}"))
    is_non_br_amazon = bool(re.search(r"https?://(?:www\.)?amazon\.com(?!/|$|\?)", url_low)) and "amazon.com.br" not in url_low

    if is_international or is_non_br_amazon or (INTL_MARKER_RE.search(combo) and not has_local_override):
        return (
            "international",
            "Internacional (ICMS/Importação)",
            "Possível compra internacional/importação: verifique ICMS, Imposto de Importação e Remessa Conforme antes de comprar.",
        )

    # Known BR store check (for KaBuM! marketplace like "XYZ (KaBuM!)", check seller part too)
    if st_low and st_low not in GENERIC_UNCERTAIN_STORES:
        seller_part = re.sub(r"\s*\(kabum!?\)\s*$", "", st_low, flags=re.I).strip()
        # Direct KaBuM! or known BR seller
        if st_low in ("kabum", "kabum!") or KNOWN_LOCAL_BR_STORES_RE.search(seller_part):
            if not re.search(r"internacional|global|china|hong\s*kong|import", seller_part):
                return (
                    "local",
                    "Local (BR)",
                    f"Vendida por loja nacional confirmada ({st}). Sem imposto de importação / Remessa Conforme.",
                )

    if has_local_override and not INTL_MARKER_RE.search(combo):
        return (
            "local",
            "Local (BR)",
            "Anúncio indica estoque/envio do Brasil.",
        )

    if st_low and st_low not in GENERIC_UNCERTAIN_STORES:
        return (
            "uncertain",
            "Origem incerta (verificar ICMS)",
            f"Vendedor '{st}' não está na lista de varejo BR confirmado; confirme se o envio é nacional antes de fechar (risco de ICMS/importação).",
        )

    return (
        "uncertain",
        "Origem incerta (verificar ICMS)",
        "Loja/vendedor não confirmado no agregador; verifique na página da oferta se o envio é do Brasil ou internacional (ICMS/importação).",
    )


classify_part_origin = classify_mobo_origin


def _clean_mobo_title(raw_name):
    txt = html.unescape(str(raw_name or "")).strip()
    txt = re.sub(r"^(?:\s*(?:[➡➡️🆘⭐⭐️🔥📣🇧🇷📍✅⚠️🚨💎🟣🎮📺🔴🟢⚡🎁]+|#\w+\s*[-–—:]\s*))+\s*", "", txt)
    txt = re.sub(r"\s+(?:por|a\s+partir\s+de)\s*[-–—:]?\s*$", "", txt, flags=re.I)
    txt = re.sub(r"\s*[-–—:]\s*$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:160]


def _normalize_brand(raw_brand, title=""):
    b = str(raw_brand or "").strip()
    if b and b.lower() not in ("outros", "generico", "genérico", ""):
        return KNOWN_MOBO_BRANDS.get(b.lower(), b)
    low = title.lower()
    for k, v in KNOWN_MOBO_BRANDS.items():
        if re.search(rf"\b{re.escape(k)}\b", low):
            return v
    return ""


def _slugify(txt):
    s = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:72].rstrip("-")


def _safe_price(val, default=0.0):
    try:
        v = float(val)
        return v if v > 0 else default
    except (TypeError, ValueError):
        return default


def _is_valid_mobo(name, price_brl):
    if not name or price_brl < 220 or price_brl > 15000:
        return False
    low = name.lower()
    if _NON_MOBO_TITLE_RE.search(low):
        return False
    if re.search(r"\b(?:recondicionad[oa]|usad[oa]|seminov[oa]|vitrine|open\s*box|para\s*pe[çc]as|defeito|sucata)\b", low):
        return False
    if not re.search(r"placa[\s-]*m[ãa]e|motherboard|\bmobo\b", low):
        specs = extract_mobo_specs_from_text(name)
        if not specs.get("chipset"):
            return False
    return True


def _extract_mobo_record(name, price_brl, store_name, offer_url, source, brand_hint="", mem_hint="", socket_hint="", is_international=False):
    clean_name = _clean_mobo_title(name)
    pr = round(_safe_price(price_brl), 2)
    if not _is_valid_mobo(clean_name, pr):
        return None

    specs = extract_mobo_specs_from_text(f"{clean_name} {offer_url}")
    socket = (specs.get("socket") or socket_hint or "").upper().strip()
    chipset = (specs.get("chipset") or "").upper().strip()
    chip_base = (specs.get("chip_base") or "").upper().strip()

    # Fallback socket inference from offer_url / hints
    low_combo = f"{clean_name} {offer_url}".lower()
    if not socket:
        if "am5" in low_combo or any(k in low_combo for k in ("a620", "b650", "b840", "b850", "x670", "x870")):
            socket = "AM5"
        elif "am4" in low_combo or any(k in low_combo for k in ("a320", "a520", "b350", "b450", "b550", "x370", "x470", "x570")):
            socket = "AM4"
        elif "lga1851" in low_combo or "lga 1851" in low_combo or any(k in low_combo for k in ("h810", "b860", "z890")):
            socket = "LGA1851"
        elif "lga1700" in low_combo or "lga 1700" in low_combo or any(k in low_combo for k in ("h610", "b660", "h670", "b760", "h770", "z690", "z790")):
            socket = "LGA1700"
        elif "lga1200" in low_combo or "lga 1200" in low_combo or any(k in low_combo for k in ("h410", "b460", "h510", "b560", "z490", "z590")):
            socket = "LGA1200"
        elif "x99" in low_combo or "lga2011" in low_combo:
            socket = "LGA2011-3"

    # Accurate memory_type extraction (critical for dual-DDR LGA1700 boards!)
    low_name = clean_name.lower()
    if re.search(r"\bddr4\b|(?<![a-z0-9])d4(?![a-z0-9])", low_name):
        mem_type = "DDR4"
    elif re.search(r"\bddr5\b|(?<![a-z0-9])d5(?![a-z0-9])", low_name):
        mem_type = "DDR5"
    elif socket == "AM4":
        mem_type = "DDR4"
    elif socket in ("AM5", "LGA1851"):
        mem_type = "DDR5"
    elif mem_hint and mem_hint.upper() in ("DDR4", "DDR5", "DDR3"):
        mem_type = mem_hint.upper()
    elif specs.get("memory_type"):
        mem_type = specs["memory_type"].upper()
    else:
        mem_type = ""

    # Skip incomplete legacy/unknown rows without socket or chipset
    if not socket:
        return None
    if socket == "LGA1700" and not mem_type:
        # Leave explicit unknown marker instead of silently mislabeling DDR5/DDR4
        mem_type = "DDR4/DDR5?"

    brand = _normalize_brand(specs.get("brand") or brand_hint, clean_name)
    origin, origin_label, origin_note = classify_mobo_origin(
        clean_name, store_name=store_name, offer_url=offer_url, is_international=is_international
    )

    slug_parts = [p for p in [brand, chipset or chip_base, mem_type.replace("/", "").replace("?", ""), socket] if p]
    if not slug_parts:
        slug_parts = [clean_name[:50]]
    slug = _slugify(f"{brand} {chipset or clean_name[:40]} {mem_type if mem_type != 'DDR4/DDR5?' else ''}") or _slugify(clean_name)

    return {
        "slug": slug,
        "name": clean_name,
        "brand": brand,
        "socket": socket,
        "chipset": chipset or chip_base,
        "memory_type": mem_type,
        "tdp_w": 35,
        "price_brl": pr,
        "store_name": str(store_name or "Loja não informada").strip(),
        "origin": origin,
        "origin_label": origin_label,
        "origin_note": origin_note,
        "offer_url": offer_url or "",
        "source": source,
    }


def _dedup_key(m):
    """Normalize key so identical (brand, chipset/model, socket, memory_type) boards merge cleanly."""
    name_low = m["name"].lower()
    # Strip boilerplate words
    stripped = re.sub(
        r"\b(?:placa[- ]?m[ãa]e|motherboard|chipset|intel|amd|lga\s*\d{4}|am[45]|"
        r"m-?atx|micro[- ]?atx|mini[- ]?itx|atx|preto|branco|black|white|"
        r"ddr[345]|d[45]|m\.2|nvme|sata|hdmi|vga|dp|displayport|usb|pcie|pci-e|"
        r"rev\.?\s*\d+(?:\.\d+)?|12[ªa]/?13[ªa]/?14[ªa]?\s*gen|ger(?:a[çc][ãa]o)?|"
        r"wi-?fi\s*6e?|bluetooth|bt|rgb|argb|hdmi/dp|90mb[a-z0-9-]+|"
        r"gaming|series|edition|suporte|para|com)\b",
        " ",
        name_low,
    )
    brand_low = (m.get("brand") or "").lower()
    if brand_low:
        stripped = re.sub(rf"\b{re.escape(brand_low)}\b", " ", stripped)
    tokens = re.findall(r"[a-z0-9]+", stripped)
    model_sig = "-".join(tokens[:4]) if tokens else re.sub(r"[^a-z0-9]+", "", name_low)[:24]
    return (brand_low, m.get("socket", ""), m.get("memory_type", ""), (m.get("chipset") or "").lower()[:6], model_sig)


def fetch_kabum_mobos():
    def _fetch_shelf(path):
        url = KABUM_BASE_URL + path
        for attempt in range(2):
            req = urllib.request.Request(url, headers=SCRAPER_HEADERS)
            try:
                html_str = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", errors="ignore")
                m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_str, re.S)
                if not m:
                    return []
                pp = json.loads(m.group(1)).get("props", {}).get("pageProps", {})
                raw = pp.get("data")
                dd = json.loads(raw) if isinstance(raw, str) else (raw or {})
                return dd.get("catalogServer", {}).get("data") or []
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt == 0:
                    time.sleep(1.0)
                    continue
                return []
            except Exception:
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                return []
        return []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        all_lists = list(ex.map(_fetch_shelf, KABUM_MOBO_SHELVES))

    out = []
    seen_codes = set()
    for plist in all_lists:
        for p in plist:
            if not p or not p.get("available"):
                continue
            kcode = str(p.get("code") or "")
            if not kcode or kcode in seen_codes:
                continue
            seen_codes.add(kcode)
            nm = p.get("name") or ""
            pr = _safe_price(p.get("priceWithDiscount") or p.get("price"))
            fn = p.get("friendlyName") or ""
            offer_url = f"{KABUM_BASE_URL}/produto/{kcode}/{fn}" if fn else f"{KABUM_BASE_URL}/produto/{kcode}"
            seller = (p.get("sellerName") or "KaBuM!").strip()
            store_name = "KaBuM!" if seller.lower() in ("kabum", "kabum!") else f"{seller} (KaBuM!)"
            mf = (p.get("manufacturer") or {}).get("name") or ""
            is_intl = bool(p.get("isInternational") or p.get("international") or p.get("internationalPurchase"))
            rec = _extract_mobo_record(
                nm, pr, store_name, offer_url, "kabum",
                brand_hint=mf, is_international=is_intl,
            )
            if rec:
                out.append(rec)
    return out


def fetch_zoom_mobos():
    def _fetch_shelf(path):
        url = ZOOM_BASE_URL + path
        for attempt in range(2):
            req = urllib.request.Request(url, headers=SCRAPER_HEADERS)
            try:
                html_str = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", errors="ignore")
                m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_str, re.S)
                if not m:
                    return []
                redux = json.loads(m.group(1)).get("props", {}).get("initialReduxState", {})
                hits_obj = redux.get("hits", {})
                return hits_obj.get("hits") or hits_obj.get("results") or []
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt == 0:
                    time.sleep(1.0)
                    continue
                return []
            except Exception:
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                return []
        return []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        all_lists = list(ex.map(_fetch_shelf, ZOOM_MOBO_SHELVES))

    out = []
    seen_ids = set()
    for hlist in all_lists:
        for h in hlist:
            nm = h.get("name") or ""
            raw_url = h.get("url") or ""
            bo = h.get("bestOffer") or {}
            pr = _safe_price(h.get("price") or bo.get("price"))
            uid = (h.get("seoUrl") or str(h.get("sourceId") or "") or nm).lower()
            if not uid or uid in seen_ids:
                continue
            seen_ids.add(uid)
            seller = (bo.get("sellerName") or "Zoom BR").strip()
            offer_url = raw_url if raw_url.startswith("http") else f"{ZOOM_BASE_URL}{raw_url}"
            rec = _extract_mobo_record(nm, pr, seller, offer_url, "zoom")
            if rec:
                out.append(rec)
    return out


def fetch_hardwarebarato_mobos():
    """Fetch motherboards from hardwarebarato.com/produtos/placas-mae."""
    out = []
    try:
        from scraper import fetch_json_arrays
        _, mobo_arrays = fetch_json_arrays("/produtos/placas-mae")
    except Exception:
        return out

    seen = set()
    for arr in (mobo_arrays or []):
        for m in arr:
            if not isinstance(m, dict) or not m.get("slug"):
                continue
            sl = m["slug"]
            if sl in seen:
                continue
            seen.add(sl)
            lp = m.get("lowestPrice") or {}
            pr = _safe_price(lp.get("price"))
            if pr <= 0:
                continue
            href = m.get("href") or ""
            store_name = (lp.get("storeName") or "HardwareBarato").strip()
            offer_url = lp.get("url") or f"{HB_BASE_URL}{href}"
            rec = _extract_mobo_record(
                m.get("name") or "",
                pr,
                store_name,
                offer_url,
                "hardwarebarato",
                brand_hint=m.get("brandName") or "",
                mem_hint=m.get("memoryType") or "",
            )
            if rec:
                rec["slug"] = sl
                out.append(rec)
    return out


def load_promo_cache_mobos():
    """Cross-check data/promos_cache.json for genuine motherboard deals."""
    out = []
    if not os.path.exists(PROMOS_PATH):
        return out
    try:
        pc = json.load(open(PROMOS_PATH, "r", encoding="utf-8"))
    except Exception:
        return out
    for d in (pc.get("matched_deals") or []):
        if not isinstance(d, dict):
            continue
        title = d.get("title") or ""
        if d.get("matched_kind") != "mobo" and not re.search(r"placa[\s-]*m[ãa]e|motherboard", title, re.I):
            continue
        if _NON_MOBO_TITLE_RE.search(title.lower()):
            continue
        pr = _safe_price(d.get("price_brl") or d.get("price"))
        store = d.get("store_name") or d.get("store") or "E-commerce BR"
        offer_url = d.get("buy_url") or d.get("post_url") or d.get("url") or ""
        rec = _extract_mobo_record(title, pr, store, offer_url, "promo_radar")
        if rec:
            out.append(rec)
    return out


def build_motherboards_catalog(existing_mobos=None):
    print("Fetching Brazilian motherboards from KaBuM!, Zoom BR, HardwareBarato & promos_cache...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        f_kb = ex.submit(fetch_kabum_mobos)
        f_zm = ex.submit(fetch_zoom_mobos)
        f_hb = ex.submit(fetch_hardwarebarato_mobos)
        kb_items = f_kb.result()
        zm_items = f_zm.result()
        hb_items = f_hb.result()
    promo_items = load_promo_cache_mobos()

    print(f"Fetched raw mobos: KaBuM!={len(kb_items)}, Zoom={len(zm_items)}, HB={len(hb_items)}, Promos={len(promo_items)}")

    # Anchor user's reference X99 board
    x99_ref = {
        "slug": "x99-p4-lga2011",
        "name": "Placa-Mãe X99-P4 (LGA2011-3 - Sua Placa Atual)",
        "brand": "X99",
        "socket": "LGA2011-3",
        "chipset": "X99",
        "memory_type": "DDR4",
        "tdp_w": 40,
        "price_brl": 280.0,
        "store_name": "Referência Local",
        "origin": "local",
        "origin_label": "Local (BR)",
        "origin_note": "Placa de referência local já possuída.",
        "offer_url": "https://www.hardwarebarato.com/produtos/placas-mae",
        "source": "reference",
    }

    all_items = kb_items + zm_items + hb_items + promo_items
    by_key = {}
    origin_rank = {"local": 0, "uncertain": 1, "international": 2}
    for m in all_items:
        dk = _dedup_key(m)
        prev = by_key.get(dk)
        if not prev:
            by_key[dk] = m
            continue
        # Prefer local over uncertain when within 5% of price; otherwise keep cheaper
        m_or = origin_rank.get(m["origin"], 1)
        p_or = origin_rank.get(prev["origin"], 1)
        if m_or < p_or and m["price_brl"] <= prev["price_brl"] * 1.05:
            by_key[dk] = m
        elif p_or < m_or and prev["price_brl"] <= m["price_brl"] * 1.05:
            continue
        elif m["price_brl"] < prev["price_brl"]:
            by_key[dk] = m

    # Guarantee unique slugs across all records
    used_slugs = {x99_ref["slug"]}
    final_list = [x99_ref]
    sorted_vals = sorted(
        by_key.values(),
        key=lambda x: (
            x.get("socket") or "ZZZ",
            x.get("memory_type") or "ZZZ",
            float(x.get("price_brl") or 0),
        ),
    )
    for m in sorted_vals:
        base_sl = m.get("slug") or _slugify(m["name"])
        if not base_sl:
            base_sl = "mobo-item"
        sl = base_sl
        idx = 2
        while sl in used_slugs:
            sl = f"{base_sl[:68]}-{idx}"
            idx += 1
        m["slug"] = sl
        used_slugs.add(sl)
        final_list.append(m)

    print(f"Built {len(final_list)} deduplicated motherboards.")
    return final_list


if __name__ == "__main__":
    db = {}
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r", encoding="utf-8") as f:
            db = json.load(f) or {}
    existing = db.get("motherboards") or []
    mobos = build_motherboards_catalog(existing_mobos=existing)
    if mobos:
        db["motherboards"] = mobos
        db["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tmp_path = f"{DB_PATH}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DB_PATH)
        print(f"Saved {len(mobos)} motherboards into {DB_PATH}")
