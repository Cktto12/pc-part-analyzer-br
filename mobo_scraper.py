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
    r"fgtec|ciapc|cia\s*pc|chipart|hardstore|netshop(?:\s*inform[aá]tica)?|"
    r"lojadomercado|performance[- ]?solutions|microgem|"
    r"atual|referencia|refer[êe]ncia"
    r")\b",
    re.IGNORECASE,
)

# Vetted Brazilian hardware store trust directory (saved into hardware_db.json["store_trust_directory"])
STORE_TRUST_DIRECTORY = [
    {
        "id": "kabum", "name": "KaBuM!", "domain": "kabum.com.br",
        "tier": "tier1_major", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Big 3 nacional (venda direta KaBuM!). Verificar vendedor quando for marketplace.",
    },
    {
        "id": "pichau", "name": "Pichau", "domain": "pichau.com.br",
        "tier": "tier1_major", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Big 3 nacional com estoque próprio e garantia BR.",
    },
    {
        "id": "terabyte", "name": "TerabyteShop", "domain": "terabyteshop.com.br",
        "tier": "tier1_major", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Big 3 nacional com estoque próprio e garantia BR.",
    },
    {
        "id": "guerra-digital", "name": "Guerra Digital", "domain": "guerradigital.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Loja entusiasta consolidada desde os anos 2000; reputação limpa, boa embalagem e estoque real sem drop-shipping.",
    },
    {
        "id": "gigantec", "name": "Gigantec", "domain": "gigantec.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Varejista de porte médio muito confiável (também seller verificado no KaBuM!); forte em CPUs, placas-mãe e fontes.",
    },
    {
        "id": "patoloco", "name": "Patoloco", "domain": "patoloco.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Loja gamer/hardware consolidada com entrega consistente e bons preços em GPUs, CPUs e placas-mãe.",
    },
    {
        "id": "waz", "name": "WAZ", "domain": "waz.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR (MG)", "origin": "local",
        "note": "Loja física + online tradicional (20+ anos em BH); ótimo RMA e estoque de SKUs nicho/workstation (ex: Z690/Z790).",
    },
    {
        "id": "inpower", "name": "Inpower", "domain": "inpower.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR", "origin": "local",
        "note": "Varejista tradicional com loja física e estoque local real (sem mercado cinza).",
    },
    {
        "id": "oficina-dos-bits", "name": "Oficina dos Bits", "domain": "oficinadosbits.com.br",
        "tier": "tier1_trusted", "trust_score": 5, "region": "BR (MG)", "origin": "local",
        "note": "Loja física + e-commerce tradicional com estoque local real e garantia nacional.",
    },
    {
        "id": "hardstore", "name": "Hardstore Informática", "domain": "hardstore.com.br",
        "tier": "tier1_local_rs", "trust_score": 5, "region": "RS (Porto Alegre / Caxias do Sul)", "origin": "local",
        "note": "Loja entusiasta gaúcha tradicional (Av. Goethe POA / Caxias do Sul); retirada local ou entrega rápida no RS.",
    },
    {
        "id": "ciapc", "name": "CiaPC", "domain": "ciapc.com.br",
        "tier": "tier1_local_rs", "trust_score": 5, "region": "RS", "origin": "local",
        "note": "Operação de hardware do Rio Grande do Sul com bom histórico na comunidade.",
    },
    {
        "id": "chipart", "name": "Chipart", "domain": "chipart.com.br",
        "tier": "tier1_local_rs", "trust_score": 5, "region": "RS", "origin": "local",
        "note": "Operação de hardware gaúcha tradicional com forte histórico na comunidade.",
    },
    {
        "id": "netshop", "name": "Netshop Informática", "domain": "netshopinformatica.com.br",
        "tier": "caution", "trust_score": 3, "region": "BR (DF)", "origin": "local",
        "note": "CNPJ nacional legítimo (10+ anos, Brasília, sem imposto de importação), porém status não verificado no Reclame Aqui e relatos de estoque dessincronizado/suporte lento. Confirme estoque físico via WhatsApp/telefone antes do Pix (e pergunte sobre atualização de BIOS).",
    },
    {
        "id": "gkinfostore", "name": "GK InfoStore", "domain": "gkinfostore.com.br",
        "tier": "caution", "trust_score": 3, "region": "BR", "origin": "local",
        "note": "Loja real com preços agressivos no Pix, mas equipe pequena com relatos de atraso no envio (4–11 dias) e RMA/suporte lento em 2025–2026. Use apenas se o desconto for muito alto e não tiver pressa.",
    },
    {
        "id": "aliexpress-br", "name": "AliExpress (Estoque BR)", "domain": "aliexpress.com",
        "tier": "caution", "trust_score": 3, "region": "BR (Armazém Local)", "origin": "local",
        "note": "Envio do Brasil (sem ICMS/imposto de importação extra), porém garantia/RMA depende do vendedor dentro do AliExpress.",
    },
    {
        "id": "aliexpress-intl", "name": "AliExpress (Internacional)", "domain": "aliexpress.com",
        "tier": "international", "trust_score": 1, "region": "Internacional (China/Global)", "origin": "international",
        "note": "Compra internacional no AliExpress — verifique ICMS/Imposto de Importação (Remessa Conforme) e garantia.",
    },
]

_STORE_TRUST_MATCHERS = [
    ("guerra-digital", r"guerra[- ]?digital|guerradigital\.com\.br"),
    ("gigantec", r"\bgigantec\b|gigantec\.com\.br"),
    ("patoloco", r"pato[- ]?loco|patoloco\.com\.br"),
    ("waz", r"\bwaz\b|waz\.com\.br"),
    ("inpower", r"\binpower\b|inpower\.com\.br"),
    ("oficina-dos-bits", r"oficina[- ]?dos[- ]?bits|oficinadosbits\.com\.br"),
    ("hardstore", r"\bhardstore\b|hardstore\.com\.br"),
    ("ciapc", r"cia[- ]?pc|ciapc\.com\.br"),
    ("chipart", r"\bchipart\b|chipart\.com\.br"),
    ("netshop", r"\bnetshop\b|netshopinformatica\.com\.br"),
    ("gkinfostore", r"gk[- ]?info(?:store)?|gkinfostore\.com\.br"),
    ("pichau", r"\bpichau\b|pichau\.com\.br"),
    ("terabyte", r"terabyte(?:shop)?|terabyteshop\.com\.br"),
    ("kabum", r"\bkabum!?\b|kabum\.com\.br"),
]
_STORE_TRUST_BY_ID = {s["id"]: s for s in STORE_TRUST_DIRECTORY}
_TIER_LABELS = {
    "tier1_major": "Confiável 5/5 (Big 3 BR)",
    "tier1_trusted": "Confiável 5/5 (Loja Verificada)",
    "tier1_local_rs": "Confiável 5/5 (Local RS)",
    "caution": "Cautela 3/5 (Verificar estoque/prazo)",
}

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
    r"\b(?:"
    r"envio\s+(?:gr[aá]tis\s+)?do\s+brasil|enviado\s+do\s+brasil|"
    r"estoque\s+(?:no\s+)?brasil|estoque\s+br\b|armaz[ée]m\s+(?:no\s+)?brasil|"
    r"j[aá]\s+no\s+brasil|envio\s+imediato\s+br(?:asil)?|"
    r"pronta\s+entrega\s+no\s+brasil|br\s+stock|nota\s+fiscal|"
    r"sem\s+taxas?(?:\s+de\s+importa[çc][ãa]o)?|sem\s+impostos?|sem\s+icms"
    r")\b",
    re.IGNORECASE,
)

REMESSA_INCLUSO_RE = re.compile(
    r"\b(?:"
    r"impostos?\s+inclus[oa]s?|taxas?\s+inclus[oa]s?|"
    r"com\s+impostos?|j[aá]\s+com\s+imposto|com\s+taxas?|"
    r"remessa\s+conforme|icms\s+incluso"
    r")\b",
    re.IGNORECASE,
)

ALIEXPRESS_MARKER_RE = re.compile(
    r"aliexpress|a\.aliexpress\.com|s\.click\.ali",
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
    has_remessa_incluso = bool(REMESSA_INCLUSO_RE.search(f"{nm} {st}"))
    is_aliexpress = bool(ALIEXPRESS_MARKER_RE.search(combo))
    is_non_br_amazon = bool(re.search(r"https?://(?:www\.)?amazon\.com(?!/|$|\?)", url_low)) and "amazon.com.br" not in url_low

    # AliExpress tag-aware classification (BR warehouse vs Remessa Conforme w/ taxes included vs standard international)
    if is_aliexpress:
        if has_local_override:
            return (
                "local",
                "Local (BR · AliExpress Estoque BR)",
                "Anúncio indica estoque/envio do Brasil (AliExpress BR) — sem imposto de importação / ICMS extra.",
            )
        if has_remessa_incluso:
            return (
                "international",
                "Internacional (Remessa Conforme · Impostos inclusos)",
                "Compra internacional (AliExpress) com tag de impostos/ICMS inclusos (Remessa Conforme) — confira o total no checkout.",
            )
        return (
            "international",
            "Internacional (ICMS/Importação)",
            "Compra internacional (AliExpress): sujeito a ICMS + Imposto de Importação (Remessa Conforme) no checkout.",
        )

    if is_international or is_non_br_amazon or (INTL_MARKER_RE.search(combo) and not has_local_override):
        if has_remessa_incluso:
            return (
                "international",
                "Internacional (Remessa Conforme · Impostos inclusos)",
                "Compra internacional com tag de impostos/ICMS inclusos (Remessa Conforme) — confira o total no checkout.",
            )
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


def classify_store_trust(store_name="", offer_url="", origin="uncertain"):
    """Return (tier, score_1_to_5, label, note) from the vetted BR store trust directory."""
    st_low = str(store_name or "").lower().strip()
    url_low = str(offer_url or "").lower().strip()
    # For KaBuM! marketplace like "GIGANTEC (KaBuM!)", prefer matching the actual seller name first
    seller_part = re.sub(r"\s*\(kabum!?\)\s*$", "", st_low, flags=re.I).strip()
    is_kb_marketplace = bool(re.search(r"\(kabum!?\)\s*$", st_low)) and seller_part not in ("kabum", "kabum!", "")

    # 0. AliExpress special handling (local BR warehouse vs international)
    if ALIEXPRESS_MARKER_RE.search(f"{st_low} {url_low}"):
        if origin == "local":
            return (
                "caution", 3,
                "Cautela 3/5 (AliExpress Estoque BR)",
                "Envio do Brasil (sem ICMS extra), porém garantia/RMA depende do vendedor no AliExpress.",
            )
        return (
            "international", 1,
            "Internacional 1/5 (Remessa Conforme)",
            "Compra internacional no AliExpress — verifique ICMS/Imposto de Importação e garantia.",
        )

    # 1. Check seller name against vetted directory
    for sid, pat in _STORE_TRUST_MATCHERS:
        if sid == "kabum" and is_kb_marketplace:
            continue
        if re.search(pat, seller_part, re.I):
            entry = _STORE_TRUST_BY_ID[sid]
            return entry["tier"], entry["trust_score"], _TIER_LABELS[entry["tier"]], entry["note"]

    # 2. If not a KaBuM! third-party marketplace seller, also check offer_url domain
    if not is_kb_marketplace:
        for sid, pat in _STORE_TRUST_MATCHERS:
            if re.search(pat, url_low, re.I):
                entry = _STORE_TRUST_BY_ID[sid]
                return entry["tier"], entry["trust_score"], _TIER_LABELS[entry["tier"]], entry["note"]

    # 3. Fallback by origin classification
    if origin == "international":
        return (
            "international", 1,
            "Internacional 1/5 (ICMS/Importação)",
            "Compra internacional: sujeito a ICMS e Imposto de Importação.",
        )
    if origin == "local":
        return (
            "tier2_br", 4,
            "Confiável 4/5 (Varejo BR)",
            "Loja nacional confirmada sem imposto de importação.",
        )
    return (
        "marketplace", 2,
        "Incerto 2/5 (Marketplace/Agregador)",
        "Vendedor ou agregador sem confirmação de reputação/envio nacional — conferir antes de comprar.",
    )


def estimate_remessa_conforme_brl(price_brl, origin="", origin_label="", origin_note="", usd_brl=5.80):
    """Estimate checkout landed price in BRL under Brazil's Remessa Conforme rules (II + 17% ICMS por dentro).

    Returns: (landed_brl, tax_brl, tax_note)
    """
    try:
        pr = round(float(price_brl or 0), 2)
    except (TypeError, ValueError):
        return 0.0, 0.0, ""
    if pr <= 0:
        return 0.0, 0.0, ""
    orig = str(origin or "").lower().strip()
    tags_low = f"{origin_label or ''} {origin_note or ''}".lower()
    if orig != "international" or "inclusos" in tags_low or "incluso" in tags_low:
        return pr, 0.0, ""
    try:
        fx = max(1.0, float(usd_brl or 5.80))
    except (TypeError, ValueError):
        fx = 5.80
    threshold = 50.0 * fx
    if pr <= threshold:
        landed = round(pr * 1.20 / 0.83, 2)
    else:
        landed = round(max(pr * 1.20 / 0.83, ((pr * 1.60) - (20.0 * fx)) / 0.83), 2)
    tax = round(max(0.0, landed - pr), 2)
    note = f"Estimativa Remessa Conforme (II+ICMS): ~R$ {landed:.2f}".replace(".", ",")
    return landed, tax, note


def classify_marketplace_seller_trust(store_name="", seller_name="", offer_url="", origin="uncertain", api_metrics=None):
    """Compute per-seller trust inside marketplaces (3P sellers on KaBuM!/Amazon/ML/AliExpress).

    Supports optional `api_metrics` for future API integrations:
      - positive_pct (float, 0-100): AliExpress / eBay positive feedback %
      - orders (int): completed order count
      - is_official (bool): Official Store / Loja Oficial badge
      - ml_level (str): Mercado Livre `seller_reputation.level_id` (e.g. '5_green', '4_light_green')
      - power_seller_status (str): Mercado Livre 'platinum' / 'gold' / 'silver'
      - ship_from_br (bool): confirmed domestic BR dispatch

    Returns: (tier, score_1_to_5, label, note)
    """
    raw_store = str(store_name or "").strip()
    inner_seller = str(seller_name or "").strip()
    if not inner_seller:
        m_inner = re.match(r"^(.*?)\s*\((?:kabum!?|amazon|mercado\s*livre|shopee|magalu)\)\s*$", raw_store, re.I)
        if m_inner:
            inner_seller = m_inner.group(1).strip()

    eff_origin = "local" if (api_metrics and api_metrics.get("ship_from_br")) else origin

    # 1. If the inner 3P seller matches a vetted BR store in STORE_TRUST_DIRECTORY, promote it directly
    if inner_seller:
        for sid, pat in _STORE_TRUST_MATCHERS:
            if sid == "kabum":
                continue
            if re.search(pat, inner_seller, re.I):
                entry = _STORE_TRUST_BY_ID[sid]
                return (
                    entry["tier"],
                    entry["trust_score"],
                    f"{_TIER_LABELS[entry['tier']]} · {entry['name']}",
                    f"Vendedor 3P identificado como loja BR verificada ({entry['name']} via {raw_store or 'marketplace'}). {entry['note']}",
                )

    # 2. If structured API metrics are provided (future AliExpress / Mercado Livre / Shopee API hook)
    if isinstance(api_metrics, dict) and api_metrics:
        is_official = bool(api_metrics.get("is_official"))
        ship_br = bool(api_metrics.get("ship_from_br"))
        pos_pct = api_metrics.get("positive_pct")
        orders = int(api_metrics.get("orders") or 0)
        ml_level = str(api_metrics.get("ml_level") or "").lower()
        power_status = str(api_metrics.get("power_seller_status") or "").lower()

        if is_official and (ship_br or ml_level.startswith("5_")):
            return ("tier1_trusted", 5, "Confiável 5/5 (Loja Oficial)", f"Loja oficial verificada via API{' (envio BR)' if ship_br else ''}.")
        if ml_level.startswith("5_") or power_status in ("platinum", "gold"):
            badge = f"MercadoLíder {power_status.title()}" if power_status else "Reputação Verde"
            return ("tier2_br", 4, f"Confiável 4/5 ({badge})", f"Vendedor com reputação alta confirmada via API ({badge}, {orders} vendas).")
        if isinstance(pos_pct, (int, float)):
            if pos_pct >= 97.0 and orders >= 500:
                sc = 4 if ship_br else 3
                lbl = f"{'Confiável 4/5' if ship_br else 'Cautela 3/5'} ({pos_pct:.1f}% pos · {orders} vendas)"
                return ("tier2_br" if ship_br else "caution", sc, lbl, f"Vendedor bem avaliado via API ({pos_pct:.1f}% positivo em {orders} pedidos).")
            if pos_pct < 93.0:
                return ("caution", 1, f"Risco 1/5 ({pos_pct:.1f}% pos)", f"Avaliação baixa via API ({pos_pct:.1f}% positivo) — evite ou confira reclamações.")
            return ("caution", 2, f"Cautela 2/5 ({pos_pct:.1f}% pos)", f"Avaliação intermediária via API ({pos_pct:.1f}% positivo, {orders} pedidos).")

    # 3. Fallback to store-level trust directory
    return classify_store_trust(store_name=raw_store or inner_seller, offer_url=offer_url, origin=eff_origin)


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
    t_tier, t_score, t_label, t_note = classify_store_trust(store_name=store_name, offer_url=offer_url, origin=origin)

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
        "store_trust_tier": t_tier,
        "store_trust_score": t_score,
        "store_trust_label": t_label,
        "store_trust_note": t_note,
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
        "store_trust_tier": "tier2_br",
        "store_trust_score": 4,
        "store_trust_label": "Confiável 4/5 (Varejo BR)",
        "store_trust_note": "Referência local da sua build atual.",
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
