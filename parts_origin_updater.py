#!/usr/bin/env python3
"""Standalone GPU/CPU origin enricher + expanded Brazilian RAM catalog scraper.

Updates ONLY db["gpus"], db["cpus"], and db["rams"] when run directly, preserving
all GPU/CPU benchmarks, VRAM, TDP, prices, slugs, and histories, and leaving every
other category in data/hardware_db.json untouched.
"""

import concurrent.futures
import html
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from mobo_scraper import (
    ALIEXPRESS_MARKER_RE,
    SCRAPER_HEADERS,
    STORE_TRUST_DIRECTORY,
    _extract_mobo_record,
    classify_part_origin,
    classify_store_trust,
)
from promo_radar import _NON_MOBO_TITLE_RE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "hardware_db.json")
PROMOS_PATH = os.path.join(BASE_DIR, "data", "promos_cache.json")
KABUM_BASE_URL = "https://www.kabum.com.br"
ZOOM_BASE_URL = "https://www.zoom.com.br"

ALI_TG_CHANNELS = [
    "benchpromos",
    "ofertasadrenaline",
    "peperaiohardware",
    "iskandarsouza",
    "nerdofertas",
]
ALI_TG_QUERIES = [
    "aliexpress ryzen",
    "aliexpress placa mae",
    "aliexpress memoria ram",
    "aliexpress rtx",
    "aliexpress rx",
    "aliexpress xeon",
    "aliexpress i5",
]
ALI_EXCLUDE_RE = re.compile(
    r"\b(?:multiprocessador|liquidificador|air\s*fryer|fritadeira|panela|batedeira|"
    r"water\s*cooler|air\s*cooler|cooler\b|ventoinha|fan\b|pasta\s*t[ée]rmica|"
    r"ssd\b|nvme\s+\d+(?:gb|tb)|cart[ãa]o\s*(?:sd|micro)|pen\s*drive|hd\s+externo|"
    r"gabinete|fonte\s+(?:atx|\d{3}w)|monitor\b|teclado|mouse\b|headset|fone\b|"
    r"cadeira|controle\b|cabo\b|suporte\b|adaptador|notebook|laptop|celular|smartphone|"
    r"kit\s*upgrade|kit\s*x(?:79|99)|kit\s*xeon|kit\s*(?:com\s+)?placa|\+\s*(?:xeon|ram|mem[óo]ria|ryzen|core\s*i)|"
    r"conjunto\s+(?:de\s+)?placa[\s\S]{0,60}(?:xeon|ryzen|ram|mem[óo]ria)|"
    r"placa[\s-]*m[ãa]e[\s\S]{0,50}\bcom\s+(?:cpu|xeon|ryzen|core\s*i|ram|mem[óo]ria)\b|"
    r"so-?dimm|para\s+notebook|ecc\s+\d{4}|registrad[oa]\s*ecc)\b",
    re.IGNORECASE,
)

KABUM_RAM_SHELVES = [
    "/hardware/memoria-ram?page_number=1&page_size=60",
    "/busca/memoria-ram-ddr4?page_number=1&page_size=40",
    "/busca/memoria-ram-ddr5?page_number=1&page_size=40",
]

ZOOM_RAM_SHELVES = [
    "/memoria-ram",
    "/search?q=memoria+ram+ddr4+16gb",
    "/search?q=memoria+ram+ddr5+32gb",
]

NON_RAM_RE = re.compile(
    r"\b(?:ssd|nvme|hd\s+externo|disco\s+r[íi]gido|pen\s*drive|cart[ãa]o\s*(?:sd|micro)|"
    r"placa[- ]?m[ãa]e|motherboard|processador|placa\s*de\s*v[íi]deo|notebook|laptop|"
    r"water\s*cooler|air\s*cooler|dissipador\s+para|gabinete|fonte\s+atx|"
    r"recondicionad[oa]|usad[oa]|seminov[oa]|vitrine|open\s*box)\b",
    re.IGNORECASE,
)

KNOWN_RAM_BRANDS = {
    "kingston": "Kingston",
    "fury": "Kingston",
    "corsair": "Corsair",
    "xpg": "XPG",
    "adata": "ADATA",
    "crucial": "Crucial",
    "g.skill": "G.Skill",
    "gskill": "G.Skill",
    "teamgroup": "TeamGroup",
    "team group": "TeamGroup",
    "t-force": "TeamGroup",
    "hiksemi": "Hiksemi",
    "hikvision": "Hikvision",
    "lexar": "Lexar",
    "patriot": "Patriot",
    "viper": "Patriot",
    "geil": "GeIL",
    "rise mode": "Rise Mode",
    "husky": "Husky",
    "mancer": "Mancer",
    "pichau": "Pichau",
    "macrovip": "Macrovip",
    "asgard": "Asgard",
    "juhor": "Juhor",
    "cusu": "CUSU",
    "kbm": "KBM!",
    "kbm!": "KBM!",
    "kbm! gaming": "KBM!",
    "apacer": "Apacer",
    "netac": "Netac",
    "silicon power": "Silicon Power",
    "kingbank": "KingBank",
    "pny": "PNY",
    "zilia": "Zilia",
    "smart": "Smart",
}


def _safe_price(val, default=0.0):
    try:
        v = float(val)
        return v if v > 0 else default
    except (TypeError, ValueError):
        return default


def _slugify(txt):
    s = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:72].rstrip("-")


def _clean_ram_title(raw_name):
    txt = html.unescape(str(raw_name or "")).strip()
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:160]


def _detect_ram_brand(raw_brand, title):
    b = str(raw_brand or "").strip()
    if b and b.lower() not in ("outros", "generico", "genérico", ""):
        return KNOWN_RAM_BRANDS.get(b.lower(), b)
    low = title.lower()
    for k, v in KNOWN_RAM_BRANDS.items():
        if re.search(rf"\b{re.escape(k)}\b", low):
            return v
    return ""


def _parse_ram_specs(title):
    low = title.lower()
    # Memory type
    if re.search(r"\bddr5\b", low):
        mem_type = "DDR5"
    elif re.search(r"\bddr4\b", low):
        mem_type = "DDR4"
    elif re.search(r"\bddr3\b", low):
        mem_type = "DDR3"
    else:
        return None

    # Capacity (handles "32GB (2x16GB)", "2x16GB", "16GB")
    cap = 0
    m_kit = re.search(r"\b(\d{1,3})\s*gb\s*\(\s*(\d)\s*x\s*(\d{1,2})\s*gb\s*\)", low)
    if m_kit:
        cap = int(m_kit.group(1))
    else:
        m_mult = re.search(r"\b(\d)\s*x\s*(\d{1,2})\s*gb\b", low)
        if m_mult:
            cap = int(m_mult.group(1)) * int(m_mult.group(2))
        else:
            m_single = re.search(r"\b(4|8|16|24|32|48|64|96|128)\s*gb\b", low)
            if m_single:
                cap = int(m_single.group(1))
    if cap not in (4, 8, 12, 16, 24, 32, 48, 64, 96, 128):
        return None

    # Speed (MT/s or MHz)
    m_spd = re.search(r"\b(1[368]\d{2}|[2-9]\d{3})\s*(?:mhz|mt/s)\b", low)
    if not m_spd:
        m_spd = re.search(r"\b(1333|1600|1866|2133|2400|2666|3000|3200|3600|4000|4800|5200|5600|6000|6200|6400|6800|7200|7600|8000)\b", low)
    speed = int(m_spd.group(1)) if m_spd else (1600 if mem_type == "DDR3" else (3200 if mem_type == "DDR4" else 5600))
    return mem_type, cap, speed


def enrich_gpus_and_cpus_origin(db):
    """Attach origin / origin_label / origin_note and store_trust_* to all GPUs and CPUs in place."""
    for key in ("gpus", "cpus"):
        for item in (db.get(key) or []):
            if not isinstance(item, dict):
                continue
            store = str(item.get("store_name") or "").strip()
            if not store:
                store = "HardwareBarato"
                item["store_name"] = store
            orig, label, note = classify_part_origin(
                item.get("offer_title") or item.get("name") or "",
                store_name=store,
                offer_url=item.get("offer_url") or "",
            )
            t_tier, t_score, t_label, t_note = classify_store_trust(
                store_name=store, offer_url=item.get("offer_url") or "", origin=orig
            )
            item["origin"] = orig
            item["origin_label"] = label
            item["origin_note"] = note
            item["store_trust_tier"] = t_tier
            item["store_trust_score"] = t_score
            item["store_trust_label"] = t_label
            item["store_trust_note"] = t_note


def enrich_parts_origin_and_trust(db):
    """Attach origin and vetted store trust fields to GPUs, CPUs, RAMs, and Motherboards, and save directory."""
    for key in ("gpus", "cpus", "rams", "motherboards"):
        for item in (db.get(key) or []):
            if not isinstance(item, dict):
                continue
            store = str(item.get("store_name") or "").strip()
            if not store:
                store = "HardwareBarato"
                item["store_name"] = store
            orig, label, note = classify_part_origin(
                item.get("offer_title") or item.get("name") or "",
                store_name=store,
                offer_url=item.get("offer_url") or "",
            )
            t_tier, t_score, t_label, t_note = classify_store_trust(
                store_name=store, offer_url=item.get("offer_url") or "", origin=orig
            )
            item["origin"] = orig
            item["origin_label"] = label
            item["origin_note"] = note
            item["store_trust_tier"] = t_tier
            item["store_trust_score"] = t_score
            item["store_trust_label"] = t_label
            item["store_trust_note"] = t_note
    db["store_trust_directory"] = STORE_TRUST_DIRECTORY


def _extract_ram_record(name, price_brl, store_name, offer_url, source, brand_hint="", is_international=False):
    clean_name = _clean_ram_title(name)
    pr = round(_safe_price(price_brl), 2)
    if not clean_name or pr < 70 or pr > 12000:
        return None
    low = clean_name.lower()
    if NON_RAM_RE.search(low):
        return None
    if not re.search(r"\bmem[óo]ria\b|\bram\b|\bddr[345]\b", low):
        return None
    parsed = _parse_ram_specs(clean_name)
    if not parsed:
        return None
    mem_type, cap, speed = parsed
    # Skip SO-DIMM / notebook-only modules to avoid mismatching desktop builds
    if re.search(r"\bso-?dimm\b|\bpara\s+notebook\b|\blaptop\b|\bmacbook\b", low):
        return None
    brand = _detect_ram_brand(brand_hint, clean_name)
    orig, label, note = classify_part_origin(
        clean_name, store_name=store_name, offer_url=offer_url, is_international=is_international
    )
    t_tier, t_score, t_label, t_note = classify_store_trust(
        store_name=store_name, offer_url=offer_url, origin=orig
    )
    slug = _slugify(f"{mem_type} {cap}gb {speed} {brand}") or _slugify(clean_name)
    return {
        "slug": slug,
        "name": clean_name,
        "brand": brand,
        "memory_type": mem_type,
        "capacity_gb": cap,
        "speed_mtps": speed,
        "tdp_w": 8 if cap <= 16 else 15,
        "price_brl": pr,
        "store_name": str(store_name or "Loja não informada").strip(),
        "origin": orig,
        "origin_label": label,
        "origin_note": note,
        "store_trust_tier": t_tier,
        "store_trust_score": t_score,
        "store_trust_label": t_label,
        "store_trust_note": t_note,
        "offer_url": offer_url or "",
        "source": source,
    }


def fetch_kabum_rams():
    def _fetch_shelf(path):
        url = KABUM_BASE_URL + path
        for attempt in range(2):
            try:
                html_str = urllib.request.urlopen(
                    urllib.request.Request(url, headers=SCRAPER_HEADERS), timeout=12
                ).read().decode("utf-8", errors="ignore")
                m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_str, re.S)
                if not m:
                    return []
                raw = json.loads(m.group(1)).get("props", {}).get("pageProps", {}).get("data")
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

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        all_lists = list(ex.map(_fetch_shelf, KABUM_RAM_SHELVES))

    out = []
    seen = set()
    for plist in all_lists:
        for p in plist:
            if not p or not p.get("available"):
                continue
            kcode = str(p.get("code") or "")
            if not kcode or kcode in seen:
                continue
            seen.add(kcode)
            pr = _safe_price(p.get("priceWithDiscount") or p.get("price"))
            fn = p.get("friendlyName") or ""
            offer_url = f"{KABUM_BASE_URL}/produto/{kcode}/{fn}" if fn else f"{KABUM_BASE_URL}/produto/{kcode}"
            seller = (p.get("sellerName") or "KaBuM!").strip()
            store_name = "KaBuM!" if seller.lower() in ("kabum", "kabum!") else f"{seller} (KaBuM!)"
            mf = (p.get("manufacturer") or {}).get("name") or ""
            is_intl = bool(p.get("isInternational") or p.get("international") or p.get("internationalPurchase"))
            rec = _extract_ram_record(p.get("name") or "", pr, store_name, offer_url, "kabum", brand_hint=mf, is_international=is_intl)
            if rec:
                out.append(rec)
    return out


def fetch_zoom_rams():
    def _fetch_shelf(path):
        url = ZOOM_BASE_URL + path
        for attempt in range(2):
            try:
                html_str = urllib.request.urlopen(
                    urllib.request.Request(url, headers=SCRAPER_HEADERS), timeout=12
                ).read().decode("utf-8", errors="ignore")
                m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_str, re.S)
                if not m:
                    return []
                hits_obj = json.loads(m.group(1)).get("props", {}).get("initialReduxState", {}).get("hits", {})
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

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        all_lists = list(ex.map(_fetch_shelf, ZOOM_RAM_SHELVES))

    out = []
    seen = set()
    for hlist in all_lists:
        for h in hlist:
            nm = h.get("name") or ""
            raw_url = h.get("url") or ""
            bo = h.get("bestOffer") or {}
            pr = _safe_price(h.get("price") or bo.get("price"))
            uid = (h.get("seoUrl") or str(h.get("sourceId") or "") or nm).lower()
            if not uid or uid in seen:
                continue
            seen.add(uid)
            seller = (bo.get("sellerName") or "Zoom BR").strip()
            offer_url = raw_url if raw_url.startswith("http") else f"{ZOOM_BASE_URL}{raw_url}"
            rec = _extract_ram_record(nm, pr, seller, offer_url, "zoom")
            if rec:
                out.append(rec)
    return out


def _ram_dedup_key(r):
    b = (r.get("brand") or "").lower()
    if not b:
        # Reference/generic HB entry stays distinct per slug
        return ("ref", r.get("slug", ""), r.get("memory_type", ""), r.get("capacity_gb", 0), r.get("speed_mtps", 0))
    return (r.get("memory_type", ""), r.get("capacity_gb", 0), r.get("speed_mtps", 0), b)


def build_rams_catalog(existing_rams=None):
    print("Fetching Brazilian RAMs from KaBuM! and Zoom BR (keeping existing HardwareBarato refs)...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        f_kb = ex.submit(fetch_kabum_rams)
        f_zm = ex.submit(fetch_zoom_rams)
        kb_items = f_kb.result()
        zm_items = f_zm.result()

    print(f"Fetched raw RAMs: KaBuM!={len(kb_items)}, Zoom={len(zm_items)}, existing={len(existing_rams or [])}")

    enriched_existing = []
    for r in (existing_rams or []):
        if not isinstance(r, dict) or not r.get("slug"):
            continue
        item = dict(r)
        store = str(item.get("store_name") or "HardwareBarato").strip()
        item["store_name"] = store
        if not item.get("brand"):
            item["brand"] = _detect_ram_brand("", item.get("name") or "")
        orig, label, note = classify_part_origin(
            item.get("name") or "", store_name=store, offer_url=item.get("offer_url") or ""
        )
        t_tier, t_score, t_label, t_note = classify_store_trust(
            store_name=store, offer_url=item.get("offer_url") or "", origin=orig
        )
        item["origin"] = orig
        item["origin_label"] = label
        item["origin_note"] = note
        item["store_trust_tier"] = t_tier
        item["store_trust_score"] = t_score
        item["store_trust_label"] = t_label
        item["store_trust_note"] = t_note
        if not item.get("source"):
            item["source"] = "hardwarebarato"
        enriched_existing.append(item)

    origin_rank = {"local": 0, "uncertain": 1, "international": 2}
    by_key = {}
    for r in (enriched_existing + kb_items + zm_items):
        dk = _ram_dedup_key(r)
        prev = by_key.get(dk)
        if not prev:
            by_key[dk] = r
            continue
        r_or = origin_rank.get(r.get("origin"), 1)
        p_or = origin_rank.get(prev.get("origin"), 1)
        if r_or < p_or and r["price_brl"] <= prev["price_brl"] * 1.05:
            by_key[dk] = r
        elif p_or < r_or and prev["price_brl"] <= r["price_brl"] * 1.05:
            continue
        elif r["price_brl"] < prev["price_brl"]:
            by_key[dk] = r

    used_slugs = set()
    final_list = []
    sorted_vals = sorted(
        by_key.values(),
        key=lambda x: (
            x.get("memory_type") or "ZZZ",
            int(x.get("capacity_gb") or 0),
            float(x.get("price_brl") or 0),
        ),
    )
    for r in sorted_vals:
        base_sl = r.get("slug") or _slugify(r.get("name") or "ram-item")
        sl = base_sl
        idx = 2
        while sl in used_slugs:
            sl = f"{base_sl[:68]}-{idx}"
            idx += 1
        r["slug"] = sl
        used_slugs.add(sl)
        final_list.append(r)

    print(f"Built {len(final_list)} deduplicated RAM entries.")
    return final_list


def _parse_brl_price(text):
    for m in re.finditer(r"r\$\s*([\d.]{2,7}(?:,\d{1,2})?)", text or "", re.I):
        prefix = (text or "")[max(0, m.start() - 24):m.start()].lower()
        if re.search(r"(?:\d{1,2}\s*x\s*(?:de\s*)?|cupom\s*(?:de\s*)?|desconto\s*(?:de\s*)?|off\s*|moedas?\s*)$", prefix):
            continue
        raw = m.group(1).strip(".")
        if "," in raw:
            val_str = raw.replace(".", "").replace(",", ".")
        elif raw.count(".") == 1 and len(raw.split(".")[1]) == 3:
            val_str = raw.replace(".", "")
        elif raw.count(".") >= 2:
            val_str = raw.replace(".", "")
        else:
            val_str = raw
        try:
            pr = float(val_str)
            if 70.0 <= pr <= 25000.0:
                return round(pr, 2)
        except ValueError:
            continue
    return 0.0


def _clean_tg_title(raw_head):
    txt = html.unescape(str(raw_head or "")).strip()
    txt = re.sub(r"^(?:\s*(?:[➡➡️🆘⭐⭐️🔥📣🇧🇷📍✅⚠️🚨💎🟣🎮📺🔴🟢⚡🎁✨🪙🛒]+|#\w+\s*[-–—:]\s*))+\s*", "", txt)
    txt = re.sub(r"\s+(?:por|a\s+partir\s+de|em|na|no)\s*[-–—:]?\s*$", "", txt, flags=re.I)
    txt = re.sub(r"\s*[-–—:]\s*$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:160]


def _match_existing_cpu(title, cpus):
    low = title.lower()
    if not re.search(r"\b(?:ryzen|intel\s*core|core\s*i[3579]|core\s*ultra|xeon|processador|cpu)\b", low):
        return None
    best, best_len = None, 0
    for c in cpus:
        if str(c.get("slug", "")).startswith("ali-"):
            continue
        cname = str(c.get("name") or "").lower()
        # Extract key CPU model token (e.g. 5600, 5700x, 5700x3d, 7500f, 12400f, 14600kf, e5-2680)
        m = re.search(r"\b((?:e5[- ]?\d{4}(?:\s*v\d)?)|(?:[1-9]\d{3}[a-z0-9]{0,3})|(?:2\d{2}[a-z]{0,2}))\b", cname)
        if not m:
            continue
        tok = m.group(1).strip()
        pat = re.escape(tok).replace(r"\ ", r"\s*").replace(r"\-", r"[- ]?")
        if re.search(rf"\b{pat}\b", low) and len(tok) > best_len:
            best, best_len = c, len(tok)
    return best


def _match_existing_gpu(title, gpus):
    low = title.lower()
    if not re.search(r"\b(?:rtx|gtx|rx|arc|placa\s+de\s+v[íi]deo|geforce|radeon)\b", low):
        return None
    best, best_len = None, 0
    for g in gpus:
        if str(g.get("slug", "")).startswith("ali-"):
            continue
        gname = str(g.get("name") or "").lower()
        m = re.search(r"\b((?:rtx|gtx|rx|arc)\s*[a-z]?\d{3,4}(?:\s*(?:ti|super|xt|xtx|gre|m))?)\b", gname)
        if not m:
            continue
        tok = re.sub(r"\s+", " ", m.group(1).strip())
        pat = re.escape(tok).replace(r"\ ", r"\s*")
        if re.search(rf"\b{pat}(?!\s*(?:ti|super|xt|xtx|gre))\b", low) and len(tok) > best_len:
            best, best_len = g, len(tok)
    return best


def _collect_ali_posts():
    posts = []
    # 1. From local data/promos_cache.json
    if os.path.exists(PROMOS_PATH):
        try:
            pc = json.load(open(PROMOS_PATH, "r", encoding="utf-8"))
            for key in ("matched_deals", "recent_feed"):
                for d in (pc.get(key) or []):
                    if not isinstance(d, dict):
                        continue
                    title = d.get("title") or ""
                    raw = d.get("raw_text") or ""
                    url = d.get("buy_url") or d.get("post_url") or d.get("url") or ""
                    if not ALIEXPRESS_MARKER_RE.search(f"{title} {raw} {url} {d.get('store_name','')}"):
                        continue
                    pr = _safe_price(d.get("price_brl") or d.get("price")) or _parse_brl_price(raw)
                    posts.append({
                        "title": title,
                        "raw": raw,
                        "price": pr,
                        "url": url,
                        "date": str(d.get("timestamp") or d.get("date") or "")[:10],
                        "src": "promos_cache",
                    })
        except Exception:
            pass

    # 2. From public BR Telegram promo channels (no anti-bot bypass)
    today_dt = datetime.now()
    tasks = [(ch, q) for ch in ALI_TG_CHANNELS for q in ALI_TG_QUERIES]

    def _fetch_one(arg):
        ch, q = arg
        url = f"https://t.me/s/{ch}?q={urllib.parse.quote_plus(q)}"
        try:
            html_str = urllib.request.urlopen(
                urllib.request.Request(url, headers=SCRAPER_HEADERS), timeout=8
            ).read().decode("utf-8", errors="ignore")
        except Exception:
            return []
        found = []
        for blk in re.split(r'data-post="', html_str)[1:]:
            m_dt = re.search(r'datetime="(\d{4}-\d{2}-\d{2})', blk)
            if not m_dt:
                continue
            dt_str = m_dt.group(1)
            try:
                age = (today_dt - datetime.strptime(dt_str, "%Y-%m-%d")).days
            except ValueError:
                continue
            if age < -1 or age > 180:
                continue
            m_msg = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blk, re.S)
            if not m_msg:
                continue
            raw_html = re.sub(r"<br\s*/?>", "\n", m_msg.group(1), flags=re.I)
            links = [
                html.unescape(u) for u in re.findall(r'href="(https?://[^"]+)"', raw_html)
                if not re.search(r"t\.me/|whatsapp\.com|instagram\.com|youtube\.com", u, re.I)
            ]
            body = html.unescape(re.sub(r"<[^>]+>", " ", raw_html))
            body = re.sub(r"[ \t]+", " ", body).strip()
            ali_link = next((u for u in links if ALIEXPRESS_MARKER_RE.search(u)), "")
            if not ali_link and not ALIEXPRESS_MARKER_RE.search(body):
                continue
            head = re.split(r"(?:\br\$\s*\d|💰|💵|💸|\bcompre\s+aqui\b|\blink\b|#an[úu]ncio|\n)", body, maxsplit=1, flags=re.I)[0]
            pr = _parse_brl_price(body[:500])
            if pr <= 0:
                continue
            found.append({
                "title": head,
                "raw": body[:600],
                "price": pr,
                "url": ali_link or (links[0] if links else ""),
                "date": dt_str,
                "src": f"tg:{ch}",
            })
        return found

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_fetch_one, tasks):
            posts.extend(batch)
    return posts


def fetch_aliexpress_parts_from_promos_and_tg(db):
    """Ingest standalone AliExpress CPU/GPU/RAM/Mobo deals from promos_cache + public BR Telegram channels."""
    posts = _collect_ali_posts()
    print(f"Collected {len(posts)} raw AliExpress promo/Telegram posts (<=180d).")

    # Remove previous ali-* entries before refreshing so stale promos don't accumulate
    for key in ("gpus", "cpus", "rams", "motherboards"):
        db[key] = [x for x in (db.get(key) or []) if not str(x.get("slug", "")).startswith("ali-")]

    added_by_key = {"gpus": {}, "cpus": {}, "rams": {}, "motherboards": {}}
    base_cpus = list(db.get("cpus") or [])
    base_gpus = list(db.get("gpus") or [])

    for p in sorted(posts, key=lambda x: x.get("date") or "", reverse=True):
        title = _clean_tg_title(p["title"])
        raw = p["raw"] or ""
        pr = round(float(p["price"] or 0), 2)
        url = p["url"] or ""
        if not title or pr < 70 or len(title) < 10:
            continue
        if ALI_EXCLUDE_RE.search(title):
            continue
        if re.search(r"agora\s+tem\s+\d+\s+cupo|cupom\s+para\s+toda", title.lower()):
            continue

        # Read full post text so body tags (Estoque no Brasil, Remessa Conforme, Impostos inclusos) are detected!
        tag_probe = f"{title} {raw}"
        orig, o_lbl, o_note = classify_part_origin(tag_probe, store_name="AliExpress", offer_url=url or "https://aliexpress.com")
        st_name = "AliExpress (Estoque BR)" if orig == "local" else "AliExpress"
        t_tier, t_score, t_label, t_note = classify_store_trust(store_name=st_name, offer_url=url or "https://aliexpress.com", origin=orig)
        date_tag = f" (ref. {p['date'][5:7]}/{p['date'][:4]})" if len(p.get("date") or "") >= 7 else ""
        o_note_full = f"{o_note}{date_tag}"

        # 1. Motherboard
        if re.search(r"placa[\s-]*m[ãa]e|motherboard", title.lower()) and not _NON_MOBO_TITLE_RE.search(title.lower()):
            rec = _extract_mobo_record(title, pr, st_name, url, "aliexpress_tg")
            if rec:
                if "jginyue" in title.lower():
                    rec["brand"] = "Jginyue"
                    rec["slug"] = "jginyue-" + re.sub(r"^msi-", "", rec["slug"])
                rec["slug"] = f"ali-{rec['slug'][:64]}"
                rec["origin"] = orig
                rec["origin_label"] = o_lbl
                rec["origin_note"] = o_note_full
                rec["store_trust_tier"] = t_tier
                rec["store_trust_score"] = t_score
                rec["store_trust_label"] = t_label
                rec["store_trust_note"] = t_note
                prev = added_by_key["motherboards"].get(rec["slug"])
                if not prev or pr < prev["price_brl"]:
                    added_by_key["motherboards"][rec["slug"]] = rec
            continue

        # 2. RAM
        if re.search(r"\bmem[óo]ria\b|\bram\b", title.lower()) and re.search(r"\bddr[345]\b", title.lower()):
            rec = _extract_ram_record(title, pr, st_name, url, "aliexpress_tg")
            if rec:
                rec["slug"] = f"ali-{rec['slug'][:64]}"
                rec["origin"] = orig
                rec["origin_label"] = o_lbl
                rec["origin_note"] = o_note_full
                rec["store_trust_tier"] = t_tier
                rec["store_trust_score"] = t_score
                rec["store_trust_label"] = t_label
                rec["store_trust_note"] = t_note
                prev = added_by_key["rams"].get(rec["slug"])
                if not prev or pr < prev["price_brl"]:
                    added_by_key["rams"][rec["slug"]] = rec
            continue

        # 3. CPU
        cpu_m = _match_existing_cpu(title, base_cpus)
        if cpu_m and 120 <= pr <= 6000 and pr >= float(cpu_m.get("price_brl") or 0) * 0.28:
            sl = f"ali-{cpu_m['slug'][:64]}"
            rec = dict(cpu_m)
            rec["slug"] = sl
            rec["name"] = f"{cpu_m['name']} [AliExpress]"
            rec["price_brl"] = pr
            rec["regular_price_brl"] = pr
            rec["coupon_price_brl"] = None
            rec["coupon"] = None
            rec["coupon_label"] = None
            rec["store_name"] = st_name
            rec["offer_url"] = url
            rec["source"] = "aliexpress_tg"
            rec["history"] = []
            rec["origin"] = orig
            rec["origin_label"] = o_lbl
            rec["origin_note"] = o_note_full
            rec["store_trust_tier"] = t_tier
            rec["store_trust_score"] = t_score
            rec["store_trust_label"] = t_label
            rec["store_trust_note"] = t_note
            prev = added_by_key["cpus"].get(sl)
            if not prev or pr < prev["price_brl"]:
                added_by_key["cpus"][sl] = rec
            continue

        # 4. GPU
        gpu_m = _match_existing_gpu(title, base_gpus)
        if gpu_m and 350 <= pr <= 18000 and pr >= float(gpu_m.get("price_brl") or 0) * 0.35:
            sl = f"ali-{gpu_m['slug'][:64]}"
            rec = dict(gpu_m)
            rec["slug"] = sl
            rec["name"] = f"{gpu_m['name']} [AliExpress]"
            rec["price_brl"] = pr
            rec["regular_price_brl"] = pr
            rec["coupon_price_brl"] = None
            rec["coupon"] = None
            rec["coupon_label"] = None
            rec["store_name"] = st_name
            rec["offer_url"] = url
            rec["offer_title"] = title
            rec["source"] = "aliexpress_tg"
            rec["history"] = []
            rec["origin"] = orig
            rec["origin_label"] = o_lbl
            rec["origin_note"] = o_note_full
            rec["store_trust_tier"] = t_tier
            rec["store_trust_score"] = t_score
            rec["store_trust_label"] = t_label
            rec["store_trust_note"] = t_note
            prev = added_by_key["gpus"].get(sl)
            if not prev or pr < prev["price_brl"]:
                added_by_key["gpus"][sl] = rec

    for key in ("gpus", "cpus", "rams", "motherboards"):
        items = sorted(added_by_key[key].values(), key=lambda x: x["price_brl"])
        db[key] = list(db.get(key) or []) + items
        print(f"  Added {len(items)} AliExpress {key}")


if __name__ == "__main__":
    db = {}
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r", encoding="utf-8") as f:
            db = json.load(f) or {}
    enrich_parts_origin_and_trust(db)
    fetch_aliexpress_parts_from_promos_and_tg(db)
    db["store_trust_directory"] = STORE_TRUST_DIRECTORY
    db["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tmp_path = f"{DB_PATH}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, DB_PATH)
    print(f"Saved GPUs ({len(db.get('gpus', []))}), CPUs ({len(db.get('cpus', []))}), RAMs ({len(db.get('rams', []))}), Mobos ({len(db.get('motherboards', []))}) + {len(db.get('store_trust_directory', []))} stores in {DB_PATH}")
