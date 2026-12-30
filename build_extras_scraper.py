#!/usr/bin/env python3
"""Standalone Brazilian scraper for PC build extras: Storage (SSD/NVMe/HDD), CPU Coolers, and PC Cases.

Sources (zero AliExpress requests — uses KaBuM! & Zoom BR SSR `__NEXT_DATA__`):
  - KaBuM! BR shelves
  - Zoom BR shelves (with retry/backoff)

When run directly:
  - Updates db["storages"], db["coolers"], db["cases"]
  - Runs enrich_parts_origin_and_trust(db) to attach estimated_landed_brl / seller trust
    across gpus, cpus, rams, motherboards, storages, coolers, cases
  - Leaves monitors, psus, laptops, smartphones, peripherals untouched.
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

from mobo_scraper import (
    SCRAPER_HEADERS,
    classify_marketplace_seller_trust,
    classify_part_origin,
    estimate_remessa_conforme_brl,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "hardware_db.json")
KABUM_BASE_URL = "https://www.kabum.com.br"
ZOOM_BASE_URL = "https://www.zoom.com.br"

KABUM_STORAGE_SHELVES = [
    "/hardware/ssd-2-5?page_number=1&page_size=60",
    "/busca/ssd-nvme?page_number=1&page_size=60",
    "/busca/ssd-m2?page_number=1&page_size=40",
]
ZOOM_STORAGE_SHELVES = [
    "/ssd",
    "/search?q=ssd+nvme+1tb",
]

KABUM_COOLER_SHELVES = [
    "/busca/water-cooler?page_number=1&page_size=50",
    "/busca/air-cooler?page_number=1&page_size=50",
    "/busca/cooler-processador?page_number=1&page_size=40",
]
ZOOM_COOLER_SHELVES = [
    "/search?q=water+cooler+240mm",
    "/search?q=air+cooler+cpu",
]

KABUM_CASE_SHELVES = [
    "/perifericos/gabinetes?page_number=1&page_size=60",
    "/busca/gabinete-gamer-mesh?page_number=1&page_size=40",
]
ZOOM_CASE_SHELVES = [
    "/gabinete",
]

# Known drives with silent controller/QLC swap risk or low-end QLC endurance
SWAP_WARNING_RE = re.compile(
    r"\b(?:kingston\s+nv2|crucial\s+p3(?!\s*plus)|wd\s+green\s+sn350|sn350|"
    r"kingston\s+a400|adata\s+su630|adata\s+su650|husky\s+gaming|multilaser)\b",
    re.IGNORECASE,
)

# Known TLC/DRAM-equipped enthusiast SSD families
KNOWN_DRAM_TLC_RE = re.compile(
    r"\b(?:samsung\s+9(?:70\s+evo|80\s+pro|90\s+pro)|wd[_\s]*black\s+sn850x?|sn850x?|"
    r"kingston\s+kc3000|fury\s+renegade|xpg\s+(?:s70|gammix\s+s70|sx8200\s+pro)|"
    r"crucial\s+t500|crucial\s+p5\s+plus|crucial\s+mx500|corsair\s+mp600\s+pro|"
    r"lexar\s+nm790|teamgroup\s+mp44|sabrent\s+rocket\s+4\s+plus)\b",
    re.IGNORECASE,
)

KNOWN_HMB_TLC_RE = re.compile(
    r"\b(?:wd[_\s]*black\s+sn770|sn770|wd\s+blue\s+sn580|sn580|kingston\s+nv3|"
    r"lexar\s+nm620|lexar\s+nm710|adata\s+legend\s+8(?:00|50|60)|legend\s+900|crucial\s+p3\s+plus)\b",
    re.IGNORECASE,
)

NON_STORAGE_RE = re.compile(
    r"\b(?:case\s+(?:para\s+)?hd|case\s+ssd|adaptador|gaveta|dock\s*station|"
    r"dissipador\s+para\s+ssd|cabo\s+sata|suporte|notebook|desktop\s+pc|computador\s+gamer|"
    r"ssd\s+externo|hd\s+externo|port[áa]til|pen\s*drive|cart[ãa]o\s*(?:sd|micro)|"
    r"mem[óo]ria\s+ram|ddr[345]|placa[- ]?m[ãa]e|usad[oa]|seminov[oa]|recondicionad[oa])\b",
    re.IGNORECASE,
)

NON_COOLER_RE = re.compile(
    r"\b(?:pasta\s*t[ée]rmica|cabo\s+splitter|controladora|hub\s+fan|suporte\s+para|"
    r"base\s+refrigerada|cooler\s+para\s+notebook|kit\s+(?:\d+\s*)?(?:fans?|ventoinhas?)|"
    r"ventoinha\s+avulsa|fan\s+120mm\s+gabinete|filtro\s+de\s+poeira|notebook|"
    r"gabinete\s+gamer|fonte\s+atx|usad[oa]|seminov[oa])\b",
    re.IGNORECASE,
)

NON_CASE_RE = re.compile(
    r"\b(?:pc\s+gamer|computador\s+gamer|cpu\s+intel|ryzen\s+\d|i[3579][- ]\d{4}|"
    r"suporte\s+(?:de\s+)?gpu|suporte\s+vertical|cabo\s+riser|filtro\s+de\s+poeira|"
    r"fita\s+led|kit\s+(?:\d+\s*)?fans?|ventoinha|case\s+(?:para\s+)?(?:hd|ssd)|"
    r"gaveta|mochila|bolsa|usad[oa]|seminov[oa])\b",
    re.IGNORECASE,
)

KNOWN_BRANDS = {
    "kingston": "Kingston", "samsung": "Samsung", "wd": "Western Digital",
    "western digital": "Western Digital", "sandisk": "SanDisk", "crucial": "Crucial",
    "adata": "ADATA", "xpg": "XPG", "lexar": "Lexar", "corsair": "Corsair",
    "teamgroup": "TeamGroup", "hiksemi": "Hiksemi", "hikvision": "Hikvision",
    "pny": "PNY", "seagate": "Seagate", "toshiba": "Toshiba", "patriot": "Patriot",
    "husky": "Husky", "mancer": "Mancer", "pichau": "Pichau", "rise mode": "Rise Mode",
    "deepcool": "DeepCool", "cooler master": "Cooler Master", "coolermaster": "Cooler Master",
    "nzxt": "NZXT", "thermalright": "Thermalright", "be quiet": "be quiet!",
    "noctua": "Noctua", "arctic": "Arctic", "lian li": "Lian Li", "asus": "ASUS",
    "msi": "MSI", "gigabyte": "Gigabyte", "montech": "Montech", "redragon": "Redragon",
    "superframe": "SuperFrame", "gamdias": "Gamdias", "cougar": "Cougar",
    "thermaltake": "Thermaltake", "silverstone": "SilverStone", "aigo": "Aigo",
    "kbm": "KBM!", "kbm!": "KBM!", "aerocool": "AeroCool", "darkflash": "darkFlash",
    "hyrax": "Hyrax", "ninja": "Gamer Ninja", "liketec": "Liketec", "pcyes": "PCYes",
    "alseye": "Alseye", "id-cooling": "ID-Cooling", "scythe": "Scythe",
}


def _safe_price(val, default=0.0):
    try:
        v = float(val)
        return round(v, 2) if v > 0 else default
    except (TypeError, ValueError):
        return default


def _slugify(txt):
    s = unicodedata.normalize("NFKD", str(txt or "")).encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:72].rstrip("-")


def _clean_title(raw_name):
    txt = html.unescape(str(raw_name or "")).strip()
    return re.sub(r"\s+", " ", txt)[:160]


def _detect_brand(raw_brand, title):
    b = str(raw_brand or "").strip()
    if b and b.lower() not in ("outros", "generico", "genérico", ""):
        return KNOWN_BRANDS.get(b.lower(), b)
    low = title.lower()
    for k, v in KNOWN_BRANDS.items():
        if re.search(rf"\b{re.escape(k)}\b", low):
            return v
    return ""


def _fetch_kabum_shelf(path):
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


def _fetch_zoom_shelf(path):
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


def _attach_origin_trust_tax(rec, name, store_name, offer_url, is_intl=False):
    orig, label, note = classify_part_origin(
        name, store_name=store_name, offer_url=offer_url, is_international=is_intl
    )
    t_tier, t_score, t_label, t_note = classify_marketplace_seller_trust(
        store_name=store_name, offer_url=offer_url, origin=orig
    )
    landed, tax, tax_note = estimate_remessa_conforme_brl(
        rec["price_brl"], origin=orig, origin_label=label, origin_note=note
    )
    rec["origin"] = orig
    rec["origin_label"] = label
    rec["origin_note"] = note
    rec["store_trust_tier"] = t_tier
    rec["store_trust_score"] = t_score
    rec["store_trust_label"] = t_label
    rec["store_trust_note"] = t_note
    rec["estimated_landed_brl"] = landed
    rec["estimated_tax_brl"] = tax
    if tax_note:
        rec["estimated_tax_note"] = tax_note
    return rec


def _parse_storage_record(name, price_brl, store_name, offer_url, source, brand_hint="", is_intl=False):
    clean = _clean_title(name)
    pr = _safe_price(price_brl)
    low = clean.lower()
    if not clean or pr < 65 or pr > 12000:
        return None
    if NON_STORAGE_RE.search(low):
        return None
    if not re.search(r"\b(?:ssd|nvme|m\.?\s*2|hd\s+\d|hdd)\b", low):
        return None

    # Capacity in GB
    cap_gb = 0
    m_tb = re.search(r"\b(\d+(?:[.,]\d+)?)\s*tb\b", low)
    m_gb = re.search(r"\b(\d{2,4})\s*gb\b", low)
    if m_tb:
        val = float(m_tb.group(1).replace(",", "."))
        cap_gb = int(round(val * 1000))
    elif m_gb:
        cap_gb = int(m_gb.group(1))
    if cap_gb < 120 or cap_gb > 16000:
        return None

    # Interface & Form Factor
    is_nvme = bool(re.search(r"\b(?:nvme|pcie|gen\s*[345]|m\.?\s*2)\b", low)) and not re.search(r"\bm\.?\s*2\s+sata\b", low)
    if re.search(r"\b(?:gen\s*5|pcie\s*(?:5\.0|5|x4\s*5)|5\.0\s*x4)\b", low):
        iface = "PCIe 5.0 NVMe"
        ff = "M.2 2280"
        gen = 5
    elif re.search(r"\b(?:gen\s*4|pcie\s*(?:4\.0|4)|4\.0\s*x4)\b", low):
        iface = "PCIe 4.0 NVMe"
        ff = "M.2 2280"
        gen = 4
    elif re.search(r"\b(?:gen\s*3|pcie\s*(?:3\.0|3)|3\.0\s*x4)\b", low) or is_nvme:
        iface = "PCIe 3.0 NVMe"
        ff = "M.2 2280"
        gen = 3
    elif re.search(r"\bhdd\b|\b7200\s*rpm\b|\b5400\s*rpm\b|\bhd\s+(?:interno|seagate|wd)\b", low):
        iface = "HDD SATA"
        ff = '3.5"'
        gen = 0
    else:
        iface = "SATA III"
        ff = "M.2 2280" if re.search(r"\bm\.?\s*2\b", low) else '2.5"'
        gen = 0

    # Read speed (MB/s)
    read_mbs = 0
    m_rd = re.search(r"(?:leitura(?:\s*[:\-])?\s*)?(\d{3,5}(?:[.,]\d{3})?)\s*mb/s", low)
    if m_rd:
        raw_rd = m_rd.group(1).replace(".", "").replace(",", "")
        try:
            rd_val = int(raw_rd)
            if 100 <= rd_val <= 16000:
                read_mbs = rd_val
        except ValueError:
            pass
    if gen == 3 and read_mbs >= 4800 and not re.search(r"\bgen\s*3|pcie\s*3\b", low):
        iface = "PCIe 4.0 NVMe"
        gen = 4
    if read_mbs >= 10000:
        iface = "PCIe 5.0 NVMe"
        gen = 5
    if not read_mbs:
        read_mbs = 12000 if gen == 5 else (7000 if gen == 4 else (3500 if gen == 3 else (550 if iface == "SATA III" else 180)))

    # DRAM / NAND / Swap warning
    swap_warn = ""
    if SWAP_WARNING_RE.search(clean):
        swap_warn = "Risco conhecido de troca de controlador/NAND (QLC) ou menor durabilidade; verifique lote/review antes de usar como drive principal."
    if KNOWN_DRAM_TLC_RE.search(clean):
        nand_type = "TLC"
        dram_cache = "Sim (DRAM)"
    elif KNOWN_HMB_TLC_RE.search(clean):
        nand_type = "TLC"
        dram_cache = "HMB"
    elif swap_warn:
        nand_type = "QLC / Variável"
        dram_cache = "HMB / Dramless"
    elif gen >= 4 and read_mbs >= 6800:
        nand_type = "TLC"
        dram_cache = "HMB / Verificar"
    elif iface == "HDD SATA":
        nand_type = "HDD"
        dram_cache = "Cache HDD"
    else:
        nand_type = "N/I"
        dram_cache = "N/I"

    tbw_est = int(round((cap_gb / 1000.0) * (600 if nand_type == "TLC" else (250 if "QLC" in nand_type else 350)))) if iface != "HDD SATA" else 0
    brand = _detect_brand(brand_hint, clean)
    slug = _slugify(f"ssd {brand} {cap_gb}gb {iface} {clean[:34]}")

    rec = {
        "slug": slug,
        "name": clean,
        "brand": brand,
        "interface": iface,
        "pcie_gen": gen,
        "form_factor": ff,
        "capacity_gb": cap_gb,
        "read_mbs": read_mbs,
        "nand_type": nand_type,
        "dram_cache": dram_cache,
        "tbw_est": tbw_est,
        "controller_swap_warning": swap_warn,
        "tdp_w": 5 if gen >= 4 else (4 if gen == 3 else 3),
        "price_brl": pr,
        "store_name": str(store_name or "Loja não informada").strip(),
        "offer_url": offer_url or "",
        "source": source,
    }
    return _attach_origin_trust_tax(rec, clean, store_name, offer_url, is_intl=is_intl)


def _parse_cooler_record(name, price_brl, store_name, offer_url, source, brand_hint="", is_intl=False):
    clean = _clean_title(name)
    pr = _safe_price(price_brl)
    low = clean.lower()
    if not clean or pr < 45 or pr > 4500:
        return None
    if NON_COOLER_RE.search(low):
        return None
    is_wc = bool(re.search(r"\b(?:water\s*cooler|aio|l[íi]quido)\b", low))
    is_ac = bool(re.search(r"\b(?:air\s*cooler|cooler\s+para\s+processador|cooler\s+cpu|torre|dual\s*tower|ak\d{3}|ag\d{3}|hyper\s+212|peerless\s+assassin|phantom\s+spirit)\b", low))
    if not (is_wc or is_ac):
        return None

    rad_mm = 0
    if is_wc:
        if re.search(r"\b(?:420\s*mm|420mm)\b", low):
            rad_mm = 420
        elif re.search(r"\b(?:360\s*mm|360mm)\b", low):
            rad_mm = 360
        elif re.search(r"\b(?:280\s*mm|280mm)\b", low):
            rad_mm = 280
        elif re.search(r"\b(?:240\s*mm|240mm)\b", low):
            rad_mm = 240
        else:
            rad_mm = 120
        cooler_type = "Water Cooler"
        tdp_rating = 300 if rad_mm >= 360 else (260 if rad_mm == 280 else (230 if rad_mm == 240 else 150))
        power_w = 15 if rad_mm >= 240 else 10
    else:
        cooler_type = "Air Cooler"
        is_dual = bool(re.search(r"\b(?:dual\s*tower|ak620|nh-d15|peerless|phantom|assassin\s*iv|dark\s*rock\s*pro)\b", low))
        is_mid = bool(re.search(r"\b(?:ak500|ak400|ag400|ag500|ag620|hyper\s*212|gammaxx|se-224|120\s*mm)\b", low))
        tdp_rating = 240 if is_dual else (180 if is_mid else 130)
        power_w = 6

    sockets = []
    for sk, pat in [
        ("LGA1700", r"1700"),
        ("LGA1851", r"1851"),
        ("LGA1200", r"1200"),
        ("AM5", r"\bam5\b"),
        ("AM4", r"\bam4\b"),
    ]:
        if re.search(pat, low):
            sockets.append(sk)
    if not sockets:
        sockets = ["AM4", "AM5", "LGA1700"]

    brand = _detect_brand(brand_hint, clean)
    slug = _slugify(f"cooler {brand} {cooler_type} {rad_mm or ''} {clean[:34]}")
    rec = {
        "slug": slug,
        "name": clean,
        "brand": brand,
        "cooler_type": cooler_type,
        "radiator_mm": rad_mm,
        "tdp_rating_w": tdp_rating,
        "sockets": sockets,
        "tdp_w": power_w,
        "price_brl": pr,
        "store_name": str(store_name or "Loja não informada").strip(),
        "offer_url": offer_url or "",
        "source": source,
    }
    return _attach_origin_trust_tax(rec, clean, store_name, offer_url, is_intl=is_intl)


def _parse_case_record(name, price_brl, store_name, offer_url, source, brand_hint="", is_intl=False):
    clean = _clean_title(name)
    pr = _safe_price(price_brl)
    low = clean.lower()
    if not clean or pr < 90 or pr > 4500:
        return None
    if NON_CASE_RE.search(low):
        return None
    if not re.search(r"\bgabinete\b", low):
        return None

    if re.search(r"\bfull[\s-]*tower\b", low):
        ff = "Full Tower"
        mobo_sup = ["E-ATX", "ATX", "mATX", "ITX"]
        max_gpu = 400
        max_rad = 360
    elif re.search(r"\bmini[\s-]*itx\b|\bitx\b", low) and "mid" not in low and "atx" not in re.sub(r"mini[\s-]*itx|m-?atx", "", low):
        ff = "Mini-ITX"
        mobo_sup = ["ITX"]
        max_gpu = 290
        max_rad = 240
    elif re.search(r"\bmini[\s-]*tower\b|\bm-?atx\b|\bmicro[\s-]*atx\b", low) and not re.search(r"\b(?:mid[\s-]*tower|atx)\b", re.sub(r"m-?atx|micro[\s-]*atx", "", low)):
        ff = "Mini Tower"
        mobo_sup = ["mATX", "ITX"]
        max_gpu = 320
        max_rad = 240
    else:
        ff = "Mid Tower"
        mobo_sup = ["ATX", "mATX", "ITX"]
        max_gpu = 350
        max_rad = 360 if re.search(r"\b(?:360\s*mm|mesh|airflow|aqu[áa]rio|flow|o11|king\s*95|4000d|5000d|h6|h7|h9|lancool)\b", low) else 280

    if re.search(r"\b(?:mesh|airflow|air\s*flow|flow|perfurad[oa])\b", low):
        airflow = "Mesh (Alto Fluxo)"
    elif re.search(r"\b(?:aqu[áa]rio|panor[âa]mic[oa]|dual\s*chamber|vidro\s+temperado\s+duplo)\b", low):
        airflow = "Aquário / Vidro"
    else:
        airflow = "Padrão"

    brand = _detect_brand(brand_hint, clean)
    slug = _slugify(f"case {brand} {ff} {clean[:38]}")
    rec = {
        "slug": slug,
        "name": clean,
        "brand": brand,
        "form_factor": ff,
        "mobo_support": mobo_sup,
        "max_gpu_mm": max_gpu,
        "max_radiator_mm": max_rad,
        "airflow_type": airflow,
        "tdp_w": 0,
        "price_brl": pr,
        "store_name": str(store_name or "Loja não informada").strip(),
        "offer_url": offer_url or "",
        "source": source,
    }
    return _attach_origin_trust_tax(rec, clean, store_name, offer_url, is_intl=is_intl)


def _collect_category(kabum_shelves, zoom_shelves, parser_fn, cap=90):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        kb_futs = [ex.submit(_fetch_kabum_shelf, p) for p in kabum_shelves]
        zm_futs = [ex.submit(_fetch_zoom_shelf, p) for p in zoom_shelves]
        kb_lists = [f.result() for f in kb_futs]
        zm_lists = [f.result() for f in zm_futs]

    out = []
    seen_ids = set()
    for plist in kb_lists:
        for p in plist:
            if not p or not p.get("available"):
                continue
            code = str(p.get("code") or "")
            if not code or f"kb:{code}" in seen_ids:
                continue
            seen_ids.add(f"kb:{code}")
            pr = _safe_price(p.get("priceWithDiscount") or p.get("price"))
            fn = p.get("friendlyName") or ""
            url = f"{KABUM_BASE_URL}/produto/{code}/{fn}" if fn else f"{KABUM_BASE_URL}/produto/{code}"
            seller = (p.get("sellerName") or "KaBuM!").strip()
            store = "KaBuM!" if seller.lower() in ("kabum", "kabum!") else f"{seller} (KaBuM!)"
            brand = (p.get("manufacturer") or {}).get("name") or ""
            is_intl = bool(p.get("isInternational") or p.get("international") or p.get("internationalPurchase"))
            rec = parser_fn(p.get("name") or "", pr, store, url, "kabum", brand_hint=brand, is_intl=is_intl)
            if rec:
                out.append(rec)

    for hlist in zm_lists:
        for h in hlist:
            nm = h.get("name") or ""
            uid = (h.get("seoUrl") or str(h.get("sourceId") or "") or nm).lower()
            if not uid or f"zm:{uid}" in seen_ids:
                continue
            seen_ids.add(f"zm:{uid}")
            bo = h.get("bestOffer") or {}
            pr = _safe_price(h.get("price") or bo.get("price"))
            raw_url = h.get("url") or ""
            url = raw_url if raw_url.startswith("http") else f"{ZOOM_BASE_URL}{raw_url}"
            seller = (bo.get("sellerName") or "Zoom BR").strip()
            rec = parser_fn(nm, pr, seller, url, "zoom")
            if rec:
                out.append(rec)

    # Deduplicate by slug keeping lowest price (preferring local on ties/near-ties)
    rank = {"local": 0, "uncertain": 1, "international": 2}
    by_slug = {}
    for rec in out:
        sl = rec["slug"]
        prev = by_slug.get(sl)
        if not prev:
            by_slug[sl] = rec
        elif rank.get(rec.get("origin"), 1) < rank.get(prev.get("origin"), 1) and rec["price_brl"] <= prev["price_brl"] * 1.05:
            by_slug[sl] = rec
        elif rec["price_brl"] < prev["price_brl"]:
            by_slug[sl] = rec

    vals = sorted(by_slug.values(), key=lambda x: (rank.get(x.get("origin"), 1), x["price_brl"]))
    return vals[:cap]


def build_build_extras_catalog():
    """Fetch storages, coolers, and cases from KaBuM! and Zoom BR (no AliExpress calls)."""
    storages = _collect_category(KABUM_STORAGE_SHELVES, ZOOM_STORAGE_SHELVES, _parse_storage_record, cap=90)
    coolers = _collect_category(KABUM_COOLER_SHELVES, ZOOM_COOLER_SHELVES, _parse_cooler_record, cap=70)
    cases = _collect_category(KABUM_CASE_SHELVES, ZOOM_CASE_SHELVES, _parse_case_record, cap=70)
    print(f"Built build extras: storages={len(storages)}, coolers={len(coolers)}, cases={len(cases)}")
    return {"storages": storages, "coolers": coolers, "cases": cases}


if __name__ == "__main__":
    db = {}
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r", encoding="utf-8") as f:
            db = json.load(f) or {}

    extras = build_build_extras_catalog()
    for k in ("storages", "coolers", "cases"):
        if extras[k]:
            db[k] = extras[k]

    from parts_origin_updater import enrich_parts_origin_and_trust
    enrich_parts_origin_and_trust(db)

    db["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tmp = f"{DB_PATH}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DB_PATH)
    print(
        f"Saved storages={len(db.get('storages', []))}, coolers={len(db.get('coolers', []))}, "
        f"cases={len(db.get('cases', []))} + enriched landed prices across PC parts in {DB_PATH}"
    )
