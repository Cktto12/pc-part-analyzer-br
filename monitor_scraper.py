"""
Live Brazilian Monitor Catalog & Price History Scraper (Zoom BR + Kabum BR)
with deep technical enrichment covering panel architecture (IPS, Fast IPS, IPS Black,
IPS Mini-LED, VA, Fast VA, VA Mini-LED, TN, OLED, WOLED, MLA WOLED, Tandem WOLED,
QD-OLED, Tandem OLED), color gamut, SDR/HDR luminance, VRR/motion, text fringing,
viewing angles, burn-in history & warranty, power draw, speakers, extra features,
and reputable public review summaries.
"""
import concurrent.futures
import html
import json
import math
import os
import re
import statistics
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

try:
    sys_reconf = __import__("sys").stdout.reconfigure
    sys_reconf(encoding="utf-8")
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ZOOM_BASE_URL = "https://www.zoom.com.br"
KABUM_BASE_URL = "https://www.kabum.com.br"

SCRAPER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
}

ZOOM_RESTQL_HEADERS = {
    "User-Agent": SCRAPER_HEADERS["User-Agent"],
    "Accept": "application/json",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Referer": "https://www.zoom.com.br/",
    "Origin": "https://www.zoom.com.br",
}

ZOOM_MONITOR_SHELVES = [
    "/monitor",
    "/monitor?page=2",
    "/monitor?page=3",
    "/monitor?page=4",
    "/monitor/oled",
    "/monitor/lg",
    "/monitor/samsung",
    "/monitor/asus",
    "/monitor/dell",
    "/monitor/aoc",
    "/monitor/acer",
    "/monitor/gigabyte",
    "/monitor/asrock",
    "/monitor/philips",
    "/monitor/benq",
    "/monitor/superframe",
    "/monitor/husky",
    "/monitor/cooler-master",
    "/monitor/xiaomi",
    "/monitor/redragon",
    "/monitor/corsair",
    "/monitor/tcl",
    "/monitor/concordia",
    "/monitor/aitek",
    "/monitor/gamemax",
    "/search?q=monitor+oled",
    "/search?q=monitor+qd-oled",
    "/search?q=monitor+mini+led",
    "/search?q=monitor+qhd+1440p",
    "/search?q=monitor+4k",
    "/search?q=monitor+ultrawide",
    "/search?q=monitor+ultrasharp",
    "/search?q=monitor+proart",
    "/search?q=monitor+zowie",
    "/search?q=monitor+asrock",
    "/search?q=monitor+xiaomi",
    "/search?q=monitor+MO27Q28G",
    "/search?q=monitor+AW3425DW",
    "/search?q=monitor+AW2725Q",
    "/search?q=monitor+AW2725DF",
    "/search?q=monitor+AW3225QF",
    "/search?q=monitor+MPG+271QRX",
    "/search?q=monitor+MPG+321URX",
    "/search?q=monitor+MPG+272URX",
    "/search?q=monitor+XG27AQDMG",
    "/search?q=monitor+XG27ACDNG",
    "/search?q=monitor+XG27AQWMG",
    "/search?q=monitor+27GX700A",
    "/search?q=monitor+27GX790A",
    "/search?q=monitor+32GX850A",
    "/search?q=monitor+U2725QE",
    "/search?q=monitor+U3225QE",
    "/search?q=monitor+Q27G3XMN",
    "/search?q=monitor+CQ32G4E",
    "/search?q=monitor+XL2546X",
    "/search?q=monitor+XL2566X",
    "/search?q=monitor+XL2586X",
    "/search?q=monitor+M27Q",
]

KABUM_MONITOR_SHELVES = [
    "/busca/monitor-oled?page_number=1&page_size=40",
    "/busca/monitor-oled?page_number=2&page_size=40",
    "/busca/monitor-mini-led?page_number=1&page_size=30",
    "/computadores/monitores/monitor-gamer?page_number=1&page_size=60",
    "/computadores/monitores/monitor-gamer?page_number=2&page_size=60",
    "/computadores/monitores/monitor-gamer?page_number=3&page_size=60",
    "/computadores/monitores/monitor-gamer?page_number=4&page_size=60",
    "/computadores/monitores?page_number=1&page_size=40",
    "/busca/monitor-4k?page_number=1&page_size=30",
    "/busca/monitor-qhd?page_number=1&page_size=30",
    "/busca/monitor-qhd?page_number=2&page_size=30",
    "/busca/monitor-asrock?page_number=1&page_size=40",
    "/busca/monitor-msi?page_number=1&page_size=40",
    "/busca/monitor-philips-evnia?page_number=1&page_size=30",
    "/busca/monitor-husky?page_number=1&page_size=40",
    "/busca/monitor-kbm?page_number=1&page_size=20",
    "/busca/monitor-cooler-master?page_number=1&page_size=40",
    "/busca/monitor-xiaomi?page_number=1&page_size=30",
    "/busca/monitor-duex?page_number=1&page_size=40",
    "/busca/monitor-concordia?page_number=1&page_size=40",
    "/busca/monitor-redragon?page_number=1&page_size=20",
    "/busca/monitor-alienware?page_number=1&page_size=20",
    "/busca/monitor-benq?page_number=1&page_size=20",
    "/busca/monitor-aitek?page_number=1&page_size=25",
    "/busca/monitor-gamemax?page_number=1&page_size=20",
    "/busca/monitor-ultrasharp?page_number=1&page_size=15",
    "/busca/monitor-proart?page_number=1&page_size=15",
    "/busca/monitor-zowie?page_number=1&page_size=15",
    "/busca/xl2586x?page_number=1&page_size=10",
]

EXCLUDE_NON_MONITOR_RE = re.compile(
    r"\b(?:suporte|bra[cç]o\s*articulad[oa]?|pel[ií]cula|cabo\s*(?:hdmi|display|dp|usb|vga)|"
    r"adaptador|vesafix|fonte\s*para\s*monitor|conversor|limpa\s*tela|light\s*bar|barra\s*de\s*luz|base\s*girat[óo]ria|"
    r"amplificado\s*para\s*teclado|impressora\s*3d|ox[íi]metro|controle\s*remoto|"
    r"microfone|teclado\s*gamer|headset|cadeira\s*gamer|gabinete|water\s*cooler|air\s*cooler|"
    r"placa[- ]m[ãa]e|processador|mem[óo]ria\s*ram|ssd|"
    r"capa\s*(?:protetora?|para)|filtro\s*de\s*privacidade|smart\s*tv|televisor|"
    r"hotel\s*tv|pro\s*centric|v[ií]deo\s*wall|sinaliza[çc][ãa]o|signage|lfd|standalone|"
    r"monitor\s*profissional[^\n]{0,40}(?:outdoor|v[ií]deo\s*wall|standalone|qb\d{2}|qm\d{2}|lh\d{2}|ul5q)|"
    r"lh\d{2}[a-z]{2}|q[mb]\d{2}[a-z]|\d{2}ul[35][jq]|\d{2}um7\d{2}h|ls32betbl|e1920h|e2020h|m19xw|"
    r"smartwatch|rel[óo]gio|pulseira|mi\s*band|amazfit|galaxy\s*watch|apple\s*watch|watch\s*s\d+|"
    r"monitoramento|monitor\s*card[ií]ac[oa]s?|monitor\s*fetal|press[ãa]o\s*arterial|bab[aá]\s*eletr[ôo]nic[oa]?|"
    r"monitor\s*de\s*[áa]udio|monitor\s*de\s*refer[êe]ncia|caixa\s*de\s*som|notebook|laptop|"
    r"pc\s*gamer\s*complet[oa]?|computador\s*complet[oa]?|recondicionado|reembalado|seminovo|usad[oa]|vitrine|open\s*box|"
    r"suporte\s*de\s*parede|controlador|placa\s*de\s*v[ií]deo|rtx\s*[2-5]\d{3}|rx\s*[5-9]\d{3}|i[3579]-\d{4}|ryzen\s*[3579])\b|"
    r"\+\s*(?:suporte|microfone|cadeira|kit\s*perif[ée]ric[oa]?|mouse|teclado|headset|webcam)\b",
    re.IGNORECASE,
)

TINY_MONITOR_RE = re.compile(
    r"\b(?:1366\s*x\s*768|1440\s*x\s*900|1600\s*x\s*900|"
    r"1[3-9](?:[.,]\d)?\s*(?:\"|''|&quot;|quot\b|pol(?:egada[s]?)?\b)|"
    r"monitor\s+(?:led|port[aá]til)[^\n]{0,25}\b1[3-9](?:[.,]\d)?\b)",
    re.IGNORECASE,
)

MONITOR_KNOWN_BRANDS = [
    ("Alienware", r"\balienware\b"),
    ("ASUS", r"\b(?:asus|rog\s*(?:swift|strix)|proart|tuf\s*gaming)\b"),
    ("LG", r"\b(?:lg\b|ultragear|ultrafine)\b"),
    ("Samsung", r"\b(?:samsung|odyssey|viewfinity)\b"),
    ("Gigabyte", r"\b(?:gigabyte|aorus)\b"),
    ("MSI", r"\bmsi\b"),
    ("Dell", r"\b(?:dell|ultrasharp)\b"),
    ("AOC", r"\b(?:aoc|agonist|agon)\b"),
    ("TCL", r"\btcl\b"),
    ("BenQ", r"\b(?:benq|zowie)\b"),
    ("Philips", r"\b(?:philips|evnia)\b"),
    ("Acer", r"\b(?:acer|predator|nitro)\b"),
    ("Xiaomi", r"\bxiaomi\b"),
    ("Cooler Master", r"\bcooler\s*master\b"),
    ("Husky", r"\bhusky\b"),
    ("KBM!", r"\bkbm!?|\bkabum\b"),
    ("SuperFrame", r"\bsuperframe\b"),
    ("Pichau", r"\bpichau\b"),
    ("Mancer", r"\bmancer\b"),
    ("Concórdia", r"\bconc[óo]rdia\b"),
    ("Redragon", r"\bredragon\b"),
    ("Duex", r"\bduex\b"),
    ("GameMax", r"\bgamemax\b"),
    ("Ninja", r"\bninja\b"),
    ("ViewSonic", r"\bviewsonic\b"),
    ("KTC", r"\bktc\b"),
    ("Target", r"\btarget\b"),
    ("Aitek", r"\baitek\b"),
    ("ASRock", r"\basrock\b"),
    ("Corsair", r"\bcorsair\b"),
    ("Lenovo", r"\blenovo\b"),
    ("HP", r"\bhp\b"),
]

# Panel subtype human labels and families
PANEL_TECH_META = {
    "ips": ("LCD", "IPS Padrão"),
    "fast_ips": ("LCD", "Fast IPS / Nano IPS"),
    "ips_black": ("LCD", "IPS Black"),
    "ips_miniled": ("LCD", "IPS QD-Mini LED"),
    "va": ("LCD", "VA"),
    "fast_va": ("LCD", "Fast VA / HVA"),
    "va_miniled": ("LCD", "VA QD-Mini LED"),
    "tn": ("LCD", "TN / Fast TN"),
    "oled": ("OLED", "OLED"),
    "woled": ("OLED", "WOLED"),
    "mla_woled": ("OLED", "MLA+ WOLED"),
    "tandem_woled": ("OLED", "Tandem WOLED (4ª Ger.)"),
    "qd_oled": ("OLED", "QD-OLED"),
    "tandem_oled": ("OLED", "Tandem OLED"),
    "tandem_qd_oled": ("OLED", "Tandem QD-OLED"),
}


def _rtings_search_url(name):
    return f"https://www.rtings.com/search?q={urllib.parse.quote(name)}"


def _displayspec_search_url(code_or_name):
    return f"https://www.displayspecifications.com/en/search/{urllib.parse.quote(code_or_name)}"


def _monitors_unboxed_url(code_or_name):
    return f"https://www.youtube.com/results?search_query={urllib.parse.quote('Monitors Unboxed ' + code_or_name)}"


# Curated, verified technical profiles for major monitors sold in Brazil.
# All RTINGS/TFTCentral/Monitors Unboxed entries cite qualitative verdicts and public URLs
# rather than paywalled numeric sub-scores.
MONITOR_CURATED_SPECS = {
    "MO27Q28G": {
        "brand": "Gigabyte",
        "line": "Gaming OLED",
        "screen_inches": 26.5,
        "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano",
        "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED (4ª Ger.)",
        "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 335, "sdr_min_nits": 22, "hdr_peak_nits": 1500, "hdr_10_nits": 750, "hdr_100_nits": 335,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Leve-Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit nativo", "factory_calibrated": True, "delta_e_srgb_avg": 1.4, "delta_e_max": 3.1, "srgb_clamp_mode": True,
        "calibration_notes": "Emulação sRGB muito bem calibrada de fábrica e gama estável.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–280Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Moderado (cenas escuras VRR)", "bfi_strobing": "OLED Ultra Clear", "dsc_required": "Opcional em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "RGWB Tandem WOLED (4ª Ger.)", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.5,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte Anti-Reflexo)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ótima estabilidade OLED lateral com mínimo deslocamento de cor.",
        "panel_quality_score": 93, "build_quality_score": 8.6, "cooling_type": "Dissipador Passivo Custom",
        "qc_notes": "4ª Ger. Primary RGB Tandem evita queda de saturação em branco sem roxo sob luz forte.",
        "burn_in_risk": "Baixo-Moderado (4ª Ger. Tandem + 3a)", "burn_in_risk_score": 82,
        "burn_in_history": "Arquitetura Primary RGB Tandem reduz estresse elétrico por camada vs WOLEDs antigos (~60% mais longevidade estimada).",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Shift", "Pixel Clean", "Sensor Estático", "APL Stabilizer", "Heatsink Passivo"],
        "power_sdr_w": 36, "power_hdr_max_w": 78, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W (10W)", "speaker_quality_score": 5.5, "audio_notes": "Alto-falantes integrados 2x 5W (10W) + saída P2 para fone.",
        "hdmi_ports": "2x HDMI 2.1 (48 Gbps)", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 18, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.2, "smart_os": "Não",
        "extra_features": ["4ª Ger. Tandem WOLED", "DisplayHDR True Black 500", "KVM Integrado", "USB-C 18W PD", "Tactical Switch", "PiP/PbP", "Ajuste completo"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Destaque Custo-Benefício Tandem", "summary": "Elogiado pelo preço agressivo no ecossistema 4ª Ger. Tandem WOLED, emulação sRGB precisa e ótimo contraste sem blooming.", "url": "https://www.rtings.com/monitor/reviews/gigabyte/mo27q28g"},
            {"source": "Gigabyte Oficial", "status": "Ficha Técnica", "rating_tier": "True Black 500 / 99.5% P3", "summary": "335 nits SDR 100% APL, pico 1500 nits HDR, Primary RGB Tandem 280Hz 0.03ms.", "url": "https://www.gigabyte.com/Monitor/MO27Q28G"},
        ],
    },
    "XG27AQWMG": {
        "brand": "ASUS", "line": "ROG Strix OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED (4ª Ger. Glossy)", "coating": "TrueBlack Glossy",
        "sdr_peak_nits": 340, "sdr_min_nits": 20, "hdr_peak_nits": 1500, "hdr_10_nits": 780, "hdr_100_nits": 335,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Leve",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit nativo", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.9, "srgb_clamp_mode": True,
        "calibration_notes": "Modo Uniform Brightness mantém brilho consistente no desktop; TrueBlack Glossy preserva contraste percebido.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.7, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–280Hz)", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado (OLED Anti-Flicker 2.0)", "bfi_strobing": "ELMB OLED", "dsc_required": "Opcional em HDMI 2.1",
        "subpixel_layout": "RGWB Tandem WOLED (4ª Ger.)", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.5,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom (Glossy c/ Polarizador TrueBlack)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Excelente clareza lateral; glossy sem grão matte.",
        "panel_quality_score": 95, "build_quality_score": 9.1, "cooling_type": "Heatsink Custom ASUS OLED Care Pro",
        "qc_notes": "Glossy dá nitidez extra percebida vs matte, porém reflete luz direta atrás do usuário.",
        "burn_in_risk": "Baixo (4ª Ger. Tandem + Sensor Proximidade)", "burn_in_risk_score": 84,
        "burn_in_history": "ASUS destaca +60% longevidade vs WOLED anterior com Neo Proximity Sensor que desliga a tela ao sair da mesa.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Neo Proximity Sensor", "Pixel Cleaning", "Logo Dimming", "Heatsink Custom", "Uniform Brightness"],
        "power_sdr_w": 37, "power_hdr_max_w": 82, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 3.5mm para fones.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.5, "smart_os": "Não",
        "extra_features": ["TrueBlack Glossy 4ª Ger. Tandem", "Neo Proximity Sensor", "ASUS OLED Care Pro", "Anti-Flicker VRR", "DisplayWidget Center"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Excelente Gaming QHD", "summary": "Destaque pela clareza de movimento 280Hz sem compressão em HDMI 2.1, input lag baixíssimo e brilho Tandem superior.", "url": "https://www.rtings.com/monitor/reviews/asus/rog-strix-oled-xg27aqwmg"},
            {"source": "ASUS ROG", "status": "Oficial", "rating_tier": "+25% Volume de Cor", "summary": "4th Gen Tandem WOLED com TrueBlack Glossy e +60% de vida útil estimada.", "url": "https://rog.asus.com/monitors/27-to-31-5-inches/rog-strix-oled-xg27aqwmg/"},
        ],
    },
    "PG27AQWP": {
        "brand": "ASUS", "line": "ROG Swift OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 540, "dual_mode": "QHD 540Hz / HD 720Hz", "dual_mode_hz": 720,
        "response_gtg_ms": 0.02, "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED (4ª Ger. 540/720Hz)", "coating": "Matte / TrueBlack",
        "sdr_peak_nits": 345, "sdr_min_nits": 20, "hdr_peak_nits": 1500, "hdr_10_nits": 800, "hdr_100_nits": 340,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Leve",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 82.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.8, "srgb_clamp_mode": True,
        "calibration_notes": "Focado no ápice de movimento competitivo com brilho Tandem de 4ª geração.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.0, "input_lag_60hz_ms": 7.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–540Hz)", "vrr_min_hz": 48, "vrr_max_hz": 540, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado", "bfi_strobing": "ELMB 270Hz", "dsc_required": "DP 2.1 / HDMI 2.1",
        "subpixel_layout": "RGWB Tandem WOLED (4ª Ger.)", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.5,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos OLED excelentes.",
        "panel_quality_score": 96, "build_quality_score": 9.3, "cooling_type": "Heatsink Custom + OLED Care Pro",
        "qc_notes": "Modo 720Hz exige 720p para eSports extremos; QHD 540Hz já entrega nitidez de movimento quase sem rastro.",
        "burn_in_risk": "Baixo (Tandem 4ª Ger. + 3a)", "burn_in_risk_score": 83,
        "burn_in_history": "Stack Tandem 4ª geração suporta altas luminâncias sem degradar rapidamente em 540Hz.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Neo Proximity Sensor", "Pixel Cleaning", "Logo Dimming", "Heatsink Custom"],
        "power_sdr_w": 42, "power_hdr_max_w": 92, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DP 2.1 UHBR20", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.8, "smart_os": "Não",
        "extra_features": ["Dual-Mode QHD 540Hz / HD 720Hz", "4ª Ger. Tandem WOLED", "DP 2.1", "0.02ms GtG"],
        "reviews": [
            {"source": "TFTCentral / ASUS", "status": "Publicado", "rating_tier": "Referência eSports Tandem", "summary": "Primeiro OLED QHD 540Hz com Dual-Mode 720Hz utilizando pilha 4ª Ger. Tandem WOLED.", "url": _rtings_search_url("PG27AQWP")},
        ],
    },
    "27GX700A": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED (4ª Ger.)", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 330, "sdr_min_nits": 20, "hdr_peak_nits": 1500, "hdr_10_nits": 740, "hdr_100_nits": 330,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Moderado (ABL perceptível em pico HDR)",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Balanço de branco limpo de fábrica; ABL pode atuar de forma mais visível em certos modos HDR.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.9,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Moderado (cenas escuras)", "bfi_strobing": "Não", "dsc_required": "Opcional em DP 1.4",
        "subpixel_layout": "RGWB Tandem WOLED (4ª Ger.)", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte Anti-Glare)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos sem perda expressiva de contraste.",
        "panel_quality_score": 92, "build_quality_score": 8.7, "cooling_type": "Passivo + LG OLED Care",
        "qc_notes": "Painel 4ª geração traz grande ganho de brilho vs 27GR95QE/27GS95QE, sem tint roxo em salas claras.",
        "burn_in_risk": "Baixo-Moderado (4ª Ger. Tandem)", "burn_in_risk_score": 81,
        "burn_in_history": "Pilha Primary RGB Tandem reduz desgaste térmico em uso prolongado comparado a WOLED de 1 camada.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "LG OLED Care"],
        "power_sdr_w": 36, "power_hdr_max_w": 76, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 DTS Headphone:X.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["4ª Ger. Tandem WOLED", "DisplayHDR True Black 500", "280Hz 0.03ms", "HDMI 2.1"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Forte em Salas Claras", "summary": "Elogiado pelos pretos absolutos, ótimo balanço de branco e brilho bem superior aos WOLED antigos graças à camada Tandem.", "url": "https://www.rtings.com/monitor/reviews/lg/27gx700a-b"},
        ],
    },
    "39GX950B": {
        "brand": "LG", "line": "UltraGear Evo OLED",
        "screen_inches": 39.0, "resolution_w": 5120, "resolution_h": 2160, "resolution_label": "5K2K+",
        "aspect_ratio": "21:9", "curvature": "800R", "refresh_hz": 165, "dual_mode": "5K2K 165Hz / WFHD 330Hz", "dual_mode_hz": 330,
        "response_gtg_ms": 0.03, "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED (4ª Ger. 5K2K)", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 325, "sdr_min_nits": 20, "hdr_peak_nits": 1500, "hdr_10_nits": 760, "hdr_100_nits": 325,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "Altíssima densidade 5K2K em 39\" (~142 PPI) garante texto limpo e HDR imersivo 800R.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.4, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–165Hz / 330Hz)", "vrr_min_hz": 48, "vrr_max_hz": 330, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "DP 2.1 / HDMI 2.1",
        "subpixel_layout": "RGWB Tandem WOLED", "text_fringing": "Quase imperceptível (~142 PPI 5K2K)", "text_clarity_score": 8.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte Anti-Glare)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.2, "viewing_angle_notes": "Curvatura 800R ideal para uso central individual.",
        "panel_quality_score": 94, "build_quality_score": 9.0, "cooling_type": "Passivo + OLED Care",
        "qc_notes": "5K2K + Tandem eleva nitidez de texto muito acima dos ultrawides 34\"/45\" 1440p anteriores.",
        "burn_in_risk": "Baixo-Moderado (4ª Ger. Tandem)", "burn_in_risk_score": 81,
        "burn_in_history": "Tecnologia 4ª Ger. Tandem WOLED projetada para operar com folga térmica mesmo em 1500 nits pico.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "Logo Dimming"],
        "power_sdr_w": 56, "power_hdr_max_w": 125, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 7W Estéreo", "speaker_quality_score": 6.5, "audio_notes": "Áudio integrado acima da média de monitores gamer.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 2.1", "usbc_pd_w": 90, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 10.4, "smart_os": "Não",
        "extra_features": ["4ª Ger. Tandem WOLED", "Dual-Mode 5K2K 165Hz / WFHD 330Hz", "DP 2.1", "USB-C 90W", "Curvo 800R"],
        "reviews": [
            {"source": "LG / DisplayNinja", "status": "Publicado", "rating_tier": "Topo Ultrawide Tandem 5K2K", "summary": "Combina resolução 5K2K (142 PPI), brilho Tandem até 1500 nits e modo 330Hz para FPS.", "url": _rtings_search_url("LG 39GX950B")},
        ],
    },
    "32GX850A": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "dual_mode": "4K 240Hz / 1080p 480Hz", "dual_mode_hz": 480,
        "response_gtg_ms": 0.03, "panel_family": "OLED", "panel_subtype": "mla_woled", "is_tandem": False,
        "panel_tech_label": "MLA+ WOLED (Micro Lens Array)", "coating": "Matte / Anti-Glare",
        "sdr_peak_nits": 275, "sdr_min_nits": 20, "hdr_peak_nits": 1300, "hdr_10_nits": 650, "hdr_100_nits": 275,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 91.0, "gamut_rec2020_pct": 76.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "Utiliza MLA (Micro Lens Array) — atenção: NÃO é painel Tandem 4ª geração.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–240Hz / 480Hz)", "vrr_min_hz": 48, "vrr_max_hz": 480, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "RGWB MLA+ WOLED", "text_fringing": "Quase imperceptível (~140 PPI 4K)", "text_clarity_score": 8.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte LG)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Excelente uniformidade angular com preto firme em sala iluminada.",
        "panel_quality_score": 91, "build_quality_score": 8.9, "cooling_type": "Heatsink + LG OLED Care",
        "qc_notes": "Painel MLA+ entrega 275 nits SDR e ótimo antirreflexo sem tom roxo sob luz forte.",
        "burn_in_risk": "Moderado (MLA+ WOLED)", "burn_in_risk_score": 71,
        "burn_in_history": "Geração MLA+ consolidada; requer uso normal do Pixel Cleaning automático e precaução com barras estáticas 100% brilho.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "Logo Luminance Adjust"],
        "power_sdr_w": 45, "power_hdr_max_w": 95, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 DTS Headphone:X.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.0, "smart_os": "Não",
        "extra_features": ["Dual-Mode 4K 240Hz / 1080p 480Hz", "MLA+ WOLED", "98.5% DCI-P3", "DisplayHDR True Black 400"],
        "reviews": [
            {"source": "TFTCentral", "status": "Publicado", "rating_tier": "Confirmado MLA+ Dual-Mode", "summary": "4K 240Hz / 1080p 480Hz baseado na plataforma MLA+ WOLED (não Tandem), bom controle em salas claras.", "url": _rtings_search_url("32GX850A")},
        ],
    },
    "45GX950A": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 44.5, "resolution_w": 5120, "resolution_h": 2160, "resolution_label": "5K2K+",
        "aspect_ratio": "21:9", "curvature": "800R", "refresh_hz": 165, "dual_mode": "5K2K 165Hz / WFHD 330Hz", "dual_mode_hz": 330,
        "response_gtg_ms": 0.03, "panel_family": "OLED", "panel_subtype": "mla_woled", "is_tandem": False,
        "panel_tech_label": "MLA+ WOLED 5K2K", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 275, "sdr_min_nits": 18, "hdr_peak_nits": 1300, "hdr_10_nits": 650, "hdr_100_nits": 275,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 91.0, "gamut_rec2020_pct": 76.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Primeiro OLED 45\" 5K2K nativo; resolve a baixa densidade de pixels dos modelos 45\" 1440p antigos.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.4, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 330, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Nativo em DP 2.1 / HDMI 2.1",
        "subpixel_layout": "RGWB MLA+ WOLED", "text_fringing": "Muito leve (~125 PPI 5K2K)", "text_clarity_score": 8.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.1, "viewing_angle_notes": "Curvatura 800R envolve o campo de visão a ~70-80 cm.",
        "panel_quality_score": 93, "build_quality_score": 9.0, "cooling_type": "Ativo silencioso / Heatsink",
        "qc_notes": "Salto gigantesco de nitidez (125 PPI) sobre 45GR95QE/45GS95QE (84 PPI).",
        "burn_in_risk": "Moderado (MLA+ WOLED)", "burn_in_risk_score": 71,
        "burn_in_history": "MLA+ WOLED de 3ª geração; recomenda-se ocultação de barra de tarefas para uso em produtividade longa.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "Logo Dimming"],
        "power_sdr_w": 68, "power_hdr_max_w": 140, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 10W Rich Bass", "speaker_quality_score": 7.0, "audio_notes": "Caixas de 10W bastante competentes para uso geral.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 2.1", "usbc_pd_w": 90, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 13.5, "smart_os": "Não",
        "extra_features": ["Dual-Mode 5K2K 165Hz / WFHD 330Hz", "MLA+ WOLED", "DP 2.1", "USB-C 90W PD", "Som 2x 10W"],
        "reviews": [
            {"source": "RTINGS / LG", "status": "Publicado", "rating_tier": "Referência 5K2K Imersivo", "summary": "5K2K em 45\" 800R com MLA+ (275 nits SDR / 1300 HDR pico) e Dual-Mode 330Hz.", "url": "https://www.rtings.com/monitor/reviews/lg/45gx950a-b"},
        ],
    },
    "27GX790A": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 480, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "mla_woled", "is_tandem": False,
        "panel_tech_label": "WOLED 480Hz (MLA+)", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 275, "sdr_min_nits": 18, "hdr_peak_nits": 1300, "hdr_10_nits": 600, "hdr_100_nits": 275,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.7, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "Movimento de 480Hz OLED praticamente zero blur sem perder 1440p.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.1, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–480Hz)", "vrr_min_hz": 48, "vrr_max_hz": 480, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não em DP 2.1 UHBR13.5 / DSC DP 1.4",
        "subpixel_layout": "RGWB WOLED", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.3,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ótimos ângulos horizontais/verticais.",
        "panel_quality_score": 91, "build_quality_score": 8.8, "cooling_type": "Heatsink + Ventoinha silenciosa",
        "qc_notes": "Excelente opção eSports QHD 480Hz em salas iluminadas.",
        "burn_in_risk": "Moderado (WOLED 480Hz)", "burn_in_risk_score": 70,
        "burn_in_history": "Resfriamento reforçado para segurar 480Hz; use ciclo automático de limpeza.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "Logo Dimming"],
        "power_sdr_w": 42, "power_hdr_max_w": 90, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "P2 DTS Headphone:X.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 2.1", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.2, "smart_os": "Não",
        "extra_features": ["480Hz QHD Nativo", "DisplayPort 2.1", "0.03ms GtG", "98.5% DCI-P3"],
        "reviews": [
            {"source": "TFTCentral / RTINGS", "status": "Publicado", "rating_tier": "Elite 480Hz QHD", "summary": "Clareza de movimento superior a LCDs 540Hz com input lag ~1ms.", "url": "https://www.rtings.com/monitor/reviews/lg/27gx790a-b"},
        ],
    },
    "AW3225QF": {
        "brand": "Alienware", "line": "Alienware QD-OLED",
        "screen_inches": 31.6, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "1700R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (3ª Ger.)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 245, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "True Black 400 + Dolby Vision", "abl_aggressiveness": "Moderado (Peak 1000 atua em janelas médias)",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 96.0, "gamut_rec2020_pct": 80.5,
        "color_depth_bits": "10-bit nativo", "factory_calibrated": True, "delta_e_srgb_avg": 1.1, "delta_e_max": 2.4, "srgb_clamp_mode": True,
        "calibration_notes": "Precisão Creator sRGB excelente de fábrica; volume de cores HDR QD-OLED sem subpixel branco.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "G-Sync Compatible + VESA AdaptiveSync (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado (cenas escuras VRR)", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED (3ª Ger.)", "text_fringing": "Quase imperceptível (~140 PPI 4K)", "text_clarity_score": 8.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular c/ luz forte (preto arroxeado sem polarizador)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Melhor estabilidade angular entre painéis desktop.",
        "panel_quality_score": 93, "build_quality_score": 9.0, "cooling_type": "Ventoinha Ativa + Grafeno",
        "qc_notes": "Único 32\" 4K 240Hz curvo 1700R; cuidado com micro-riscos na película semi-glossy ao limpar.",
        "burn_in_risk": "Baixo-Moderado (Garantia Dell BR 3 anos)", "burn_in_risk_score": 76,
        "burn_in_history": "Painéis QD-OLED mostraram imunidade a edge-rot no teste RTINGS, exigindo proteção contra UI estática; Dell Brasil cobre burn-in por 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Garantia Burn-In 3a Dell BR", "Pixel Refresh", "Panel Refresh", "Ventoinha Ativa"],
        "power_sdr_w": 42, "power_hdr_max_w": 115, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui (HDMI eARC)", "speaker_quality_score": 0, "audio_notes": "Sem alto-falantes, mas traz HDMI 2.1 eARC para soundbar.",
        "hdmi_ports": "2x HDMI 2.1 (1x eARC)", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 4,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.3, "smart_os": "Não",
        "extra_features": ["Dolby Vision HDR", "HDMI 2.1 eARC", "Curvo 1700R", "Garantia Dell Burn-In 3 Anos", "Calibração ΔE < 2"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Referência 4K Imersivo", "summary": "Elogiado pelos pretos profundos em sala escura, volume de cor HDR vibrante, 140 PPI nítido e Dolby Vision; sem KVM ou P2.", "url": "https://www.rtings.com/monitor/reviews/dell/alienware-aw3225qf"},
            {"source": "Monitors Unboxed", "status": "Publicado", "rating_tier": "Top Pick 4K OLED Curvo", "summary": "Destaque pela ótima calibração de fábrica e garantia Dell de 3 anos.", "url": _monitors_unboxed_url("AW3225QF")},
        ],
    },
    "AW2725DF": {
        "brand": "Alienware", "line": "Alienware QD-OLED",
        "screen_inches": 26.7, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 360, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (3ª Ger. 360Hz)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.3, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.2, "delta_e_max": 2.6, "srgb_clamp_mode": True,
        "calibration_notes": "Excelente cobertura DCI-P3 (99.3%) e calibração Creator; Nota: listagens do Zoom às vezes citam '60Hz' por erro, mas o painel é 360Hz.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.4, "input_lag_60hz_ms": 7.6,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + VESA AdaptiveSync (48–360Hz)", "vrr_min_hz": 48, "vrr_max_hz": 360, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 para 360Hz 10-bit",
        "subpixel_layout": "Triangular QD-OLED (3ª Ger.)", "text_fringing": "Moderado (~110 PPI Triângulo verde/roxo)", "text_clarity_score": 6.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte (tom arroxeado no preto)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos QD-OLED.",
        "panel_quality_score": 92, "build_quality_score": 8.9, "cooling_type": "Ventoinha Ativa Silenciosa",
        "qc_notes": "HDMI é 2.0 (limitado a 144Hz); use DisplayPort 1.4 obrigatoriamente para 360Hz no PC.",
        "burn_in_risk": "Baixo-Moderado (Garantia Dell BR 3 anos)", "burn_in_risk_score": 76,
        "burn_in_history": "3ª geração QD-OLED com 3 anos de cobertura burn-in Dell no Brasil.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Garantia Burn-In 3a Dell BR", "Pixel Refresh", "Panel Refresh"],
        "power_sdr_w": 38, "power_hdr_max_w": 85, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Sem alto-falantes e sem saída P2.",
        "hdmi_ports": "1x HDMI 2.0 (máx 144Hz QHD)", "dp_ports": "2x DisplayPort 1.4 (360Hz)", "usbc_pd_w": 15, "usb_hub_ports": 4,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.7, "smart_os": "Não",
        "extra_features": ["360Hz 0.03ms", "99.3% DCI-P3", "Garantia Dell Burn-In 3 Anos", "Hub USB 4 portas"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Elite eSports 360Hz", "summary": "Movimento e input lag espetaculares em 360Hz; fringing visível em texto 1440p e HDMI limitado.", "url": "https://www.rtings.com/monitor/reviews/dell/alienware-aw2725df"},
        ],
    },
    "AW2725Q": {
        "brand": "Alienware", "line": "Alienware QD-OLED",
        "screen_inches": 26.7, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (4ª Ger. 27\" 4K)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 255, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 470, "hdr_100_nits": 255,
        "hdr_cert": "True Black 400 + Dolby Vision", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 95.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.2, "delta_e_max": 2.5, "srgb_clamp_mode": True,
        "calibration_notes": "Densidade extrema de 166 PPI elimina praticamente todo fringing mesmo em QD-OLED.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "G-Sync Compatible + FreeSync Premium Pro (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED (4ª Ger. 166 PPI)", "text_fringing": "Quase zero (~166 PPI Retina)", "text_clarity_score": 9.1,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos excelentes.",
        "panel_quality_score": 94, "build_quality_score": 9.0, "cooling_type": "Folha Grafeno / Ativo",
        "qc_notes": "4K em 27\" entrega nitidez superior até para código e design (observe se a listagem BR cita 180Hz/240Hz; painel oficial 240Hz).",
        "burn_in_risk": "Baixo (4ª Ger. + Garantia Dell BR 3a)", "burn_in_risk_score": 79,
        "burn_in_history": "4ª geração 27\" 4K com maior densidade e garantia Dell de 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Garantia Burn-In 3a Dell BR", "Pixel Refresh", "Grafeno"],
        "power_sdr_w": 40, "power_hdr_max_w": 96, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui (HDMI eARC)", "speaker_quality_score": 0, "audio_notes": "Suporte HDMI 2.1 eARC.",
        "hdmi_ports": "2x HDMI 2.1 (FRL)", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 3,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.0, "smart_os": "Não",
        "extra_features": ["27\" 4K 166 PPI", "240Hz QD-OLED", "Dolby Vision", "HDMI 2.1 eARC", "Garantia 3a Dell BR"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Máxima Densidade 4K OLED", "summary": "Nitidez de texto excepcional em 27\" 4K 166 PPI com HDMI 2.1 completo para consoles e PC.", "url": "https://www.rtings.com/monitor/reviews/dell/alienware-aw2725q"},
        ],
    },
    "AW3425DW": {
        "brand": "Alienware", "line": "Alienware QD-OLED",
        "screen_inches": 34.2, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1800R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED Ultrawide 240Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.3, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.7, "srgb_clamp_mode": True,
        "calibration_notes": "Sucessor 240Hz + HDMI 2.1 do clássico AW3423DWF.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.7,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Opcional",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Excelente imersão 1800R.",
        "panel_quality_score": 92, "build_quality_score": 8.9, "cooling_type": "Heatsink + Grafeno",
        "qc_notes": "Algumas lojas listam '180Hz' ou '240Hz'; modelo AW3425DW atualizado com HDMI 2.1.",
        "burn_in_risk": "Baixo-Moderado (Garantia Dell BR 3a)", "burn_in_risk_score": 76,
        "burn_in_history": "Baseado na arquitetura QD-OLED validada pela Dell com garantia burn-in de 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Garantia Burn-In 3a Dell BR", "Pixel Refresh", "Panel Refresh"],
        "power_sdr_w": 44, "power_hdr_max_w": 95, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Sem caixas integradas.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.5, "smart_os": "Não",
        "extra_features": ["21:9 1800R", "HDMI 2.1", "Garantia Dell Burn-In 3 Anos", "99.3% DCI-P3"],
        "reviews": [
            {"source": "RTINGS / Dell", "status": "Publicado", "rating_tier": "Sucessor 240Hz do AW3423DWF", "summary": "Adiciona HDMI 2.1 e 240Hz à fórmula QD-OLED 34\" com 3 anos de garantia Dell.", "url": _rtings_search_url("AW3425DW")},
        ],
    },
    "XG27AQDMG": {
        "brand": "ASUS", "line": "ROG Strix OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "Glossy WOLED (MLA+)", "coating": "Glossy",
        "sdr_peak_nits": 280, "sdr_min_nits": 20, "hdr_peak_nits": 1250, "hdr_10_nits": 600, "hdr_100_nits": 260,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.5, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "Primeiro WOLED Glossy moderno: mantém pretos perfeitos em salas claras melhor que QD-OLED.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.1, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado (Anti-Flicker ajuda)", "bfi_strobing": "ELMB 120Hz", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~110 PPI RWBG)", "text_clarity_score": 6.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom (Glossy c/ polarizador — sem tom roxo)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Sem perda de preto com luz ambiente.",
        "panel_quality_score": 91, "build_quality_score": 8.8, "cooling_type": "Heatsink Custom Passivo",
        "qc_notes": "Glossy melhora pop de contraste, porém HDMI é 2.0 (máx 144Hz); use DP 1.4 para 240Hz.",
        "burn_in_risk": "Moderado (WOLED 2ª/3ª Ger.)", "burn_in_risk_score": 73,
        "burn_in_history": "Heatsink custom passivo + ASUS OLED Care; 2 anos/3 anos conforme lote BR.",
        "warranty_years": 3, "burn_in_warranty_years": 2,
        "burn_in_protections": ["ASUS OLED Care", "Uniform Brightness", "Heatsink Custom"],
        "power_sdr_w": 32, "power_hdr_max_w": 72, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 3.5mm.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4 (240Hz)", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.7, "smart_os": "Não",
        "extra_features": ["WOLED Glossy", "ELMB BFI 120Hz", "Heatsink Passivo", "Uniform Brightness"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Top Glossy WOLED", "summary": "Brilho SDR forte para WOLED, preto profundo mesmo com luz ambiente (sem roxo); clareza de texto apenas mediana em 1440p.", "url": "https://www.rtings.com/monitor/reviews/asus/rog-strix-oled-xg27aqdmg"},
        ],
    },
    "XG27ACDMS": {
        "brand": "ASUS", "line": "ROG Strix OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 280Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.7, "srgb_clamp_mode": True,
        "calibration_notes": "Painel QD-OLED 280Hz com ASUS OLED Care Pro e Sensor de Proximidade Neo.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.6, "input_lag_60hz_ms": 7.6,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–280Hz)", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "ELMB OLED", "dsc_required": "Opcional em HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 92, "build_quality_score": 9.0, "cooling_type": "Heatsink Custom + Sensor Neo",
        "qc_notes": "Excelente pacote anti-burn-in da linha ASUS OLED Care Pro.",
        "burn_in_risk": "Baixo-Moderado (QD-OLED + Sensor Proximidade)", "burn_in_risk_score": 78,
        "burn_in_history": "Inclui Neo Proximity Sensor e heatsink custom.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Neo Proximity Sensor", "Heatsink Custom", "OLED Care Pro", "Uniform Brightness"],
        "power_sdr_w": 36, "power_hdr_max_w": 84, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.6, "smart_os": "Não",
        "extra_features": ["QD-OLED 280Hz", "Neo Proximity Sensor", "USB-C 15W PD", "HDMI 2.1", "OLED Care Pro"],
        "reviews": [
            {"source": "ASUS ROG", "status": "Ficha Oficial", "rating_tier": "QD-OLED 280Hz c/ Sensor Neo", "summary": "Combina QD-OLED 280Hz 0.03ms, heatsink customizado e sensor de proximidade anti burn-in.", "url": _rtings_search_url("XG27ACDMS")},
        ],
    },
    "XG27ACDNG": {
        "brand": "ASUS", "line": "ROG Strix OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 360, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (3ª Ger. 360Hz)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.2, "delta_e_max": 2.6, "srgb_clamp_mode": True,
        "calibration_notes": "QD-OLED 360Hz com USB-C 90W PD + KVM.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.3, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–360Hz)", "vrr_min_hz": 48, "vrr_max_hz": 360, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 93, "build_quality_score": 9.0, "cooling_type": "Heatsink Custom + Grafeno",
        "qc_notes": "Supera o AW2725DF em conectividade por ter HDMI 2.1 + USB-C 90W PD.",
        "burn_in_risk": "Baixo-Moderado (Heatsink + OLED Care)", "burn_in_risk_score": 77,
        "burn_in_history": "Mesma geração de painel QD-OLED 360Hz com boa proteção térmica.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["OLED Care Pro", "Heatsink Custom", "Uniform Brightness"],
        "power_sdr_w": 39, "power_hdr_max_w": 90, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 90, "usb_hub_ports": 3,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.0, "smart_os": "Não",
        "extra_features": ["QD-OLED 360Hz", "USB-C 90W PD", "HDMI 2.1", "Anti-Flicker VRR", "KVM"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Top 360Hz c/ HDMI 2.1 + USB-C", "summary": "Variação muito completa da plataforma QD-OLED 360Hz com carregamento USB-C 90W e HDMI 2.1.", "url": "https://www.rtings.com/monitor/reviews/asus/rog-strix-oled-xg27acdng"},
        ],
    },
    "PA329CDV": {
        "brand": "ASUS", "line": "ProArt OLED",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 120, "response_gtg_ms": 0.1,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED ProArt Calman (120Hz)", "coating": "Anti-Reflexo Profissional",
        "sdr_peak_nits": 280, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 500, "hdr_100_nits": 270,
        "hdr_cert": "True Black 500 / Dolby Vision / HLG", "abl_aggressiveness": "Leve (Modo Uniformidade)",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 97.5, "gamut_rec2020_pct": 82.0,
        "color_depth_bits": "10-bit nativo", "factory_calibrated": True, "delta_e_srgb_avg": 0.9, "delta_e_max": 1.5, "srgb_clamp_mode": True,
        "calibration_notes": "Certificado Calman Verified com ΔE < 1.5 e LUT hardware 3D para color grading.",
        "motion_clarity_score": 9.5, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 4.2, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync 48–120Hz", "vrr_min_hz": 48, "vrr_max_hz": 120, "lfc_support": True,
        "vrr_flicker": "Leve", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED (140 PPI 4K)", "text_fringing": "Quase imperceptível (~140 PPI)", "text_clarity_score": 8.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.6, "viewing_angle_notes": "Zero mudança tonal para múltiplos editores.",
        "panel_quality_score": 96, "build_quality_score": 9.3, "cooling_type": "Passivo ProArt",
        "qc_notes": "Projetado para edição de vídeo/cor HDR com 120Hz suaves e KVM automático.",
        "burn_in_risk": "Baixo-Moderado (Proteções ProArt)", "burn_in_risk_score": 78,
        "burn_in_history": "Proteções ProArt com alerta de estática, porém editores com timelines fixas devem alternar brilho/protetor.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Shift", "Screen Saver", "Uniform Brightness"],
        "power_sdr_w": 45, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 4.0, "audio_notes": "Alto-falantes básicos de referência.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "DP 1.4 + Out Daisy-Chain", "usbc_pd_w": 96, "usb_hub_ports": 3,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.8, "smart_os": "Não",
        "extra_features": ["Calman Verified ΔE < 1.5", "USB-C 96W PD", "Auto KVM", "Daisy-Chain DP", "True Black 500"],
        "reviews": [
            {"source": "ASUS ProArt", "status": "Ficha Oficial", "rating_tier": "Referência Criação QD-OLED 4K", "summary": "Calman Verified ΔE < 1.5, 99% DCI-P3, USB-C 96W, Auto KVM e Daisy-Chain a 120Hz.", "url": "https://www.asus.com/displays-desktops/monitors/proart/proart-display-oled-pa329cdv/"},
        ],
    },
    "G60SF": {
        "brand": "Samsung", "line": "Odyssey OLED G6",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 500, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 500Hz", "coating": "Glare Free Matte (UL Verified)",
        "sdr_peak_nits": 300, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 500, "hdr_100_nits": 280,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro; Matte controla reflexos)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.9, "srgb_clamp_mode": True,
        "calibration_notes": "Primeiro QD-OLED 500Hz QHD + certificação True Black 500 e Glare Free.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.0, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–500Hz)", "vrr_min_hz": 48, "vrr_max_hz": 500, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED (4ª Ger.)", "text_fringing": "Moderado (~111 PPI)", "text_clarity_score": 6.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente anti-reflexo (difunde luz melhor que glossy)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Excelente estabilidade lateral.",
        "panel_quality_score": 94, "build_quality_score": 9.0, "cooling_type": "Pulsating Heat Pipe (Samsung Safeguard+)",
        "qc_notes": "Revestimento Glare Free reduz reflexos drásticos mas suaviza um pouco o contraste em sala com luz direta.",
        "burn_in_risk": "Baixo-Moderado (Safeguard+ Pulsating Heat Pipe)", "burn_in_risk_score": 80,
        "burn_in_history": "Samsung Safeguard+ usa tubo de calor pulsante + modulação térmica para conter temperatura do painel 500Hz.",
        "warranty_years": 3, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pulsating Heat Pipe", "Thermal Modulation", "Logo & Taskbar Detection", "Screen Saver"],
        "power_sdr_w": 42, "power_hdr_max_w": 95, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.9, "smart_os": "Não",
        "extra_features": ["QD-OLED 500Hz", "DisplayHDR True Black 500", "Glare Free Matte", "CoreSync+", "Pulsating Heat Pipe"],
        "reviews": [
            {"source": "TFTCentral / RTINGS", "status": "Publicado", "rating_tier": "Referência 500Hz QD-OLED", "summary": "500Hz QHD com revestimento Glare Free eficiente e resfriamento Pulsating Heat Pipe.", "url": _rtings_search_url("Samsung G60SF")},
        ],
    },
    "LS27FG500": {
        "brand": "Samsung", "line": "Odyssey OLED G5",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (Entrada 180Hz)", "coating": "Glare Free Matte",
        "sdr_peak_nits": 240, "sdr_min_nits": 18, "hdr_peak_nits": 450, "hdr_10_nits": 380, "hdr_100_nits": 235,
        "hdr_cert": "HDR10 / Pantone Validated", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 93.0, "gamut_rec2020_pct": 78.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Ponto de entrada OLED mais barato no Brasil; foco em jogos SDR/HDR moderado a 180Hz.",
        "motion_clarity_score": 9.6, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.4, "input_lag_60hz_ms": 8.2,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~109 PPI)", "text_clarity_score": 6.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom (Glare Free)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Ângulos amplos QD-OLED.",
        "panel_quality_score": 88, "build_quality_score": 8.1, "cooling_type": "OLED Safeguard Passivo",
        "qc_notes": "Mais acessível que G6/G8 justamente por ter 180Hz e HDR mais modesto (~450 nits).",
        "burn_in_risk": "Moderado (Samsung Safeguard)", "burn_in_risk_score": 73,
        "burn_in_history": "Inclui algoritmo anti-burn-in Samsung Safeguard; evite uso 100% trabalho com UI estática fixa.",
        "warranty_years": 1, "burn_in_warranty_years": 1,
        "burn_in_protections": ["Logo Detection", "Screen Saver", "Thermal Modulation"],
        "power_sdr_w": 34, "power_hdr_max_w": 68, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Sem alto-falantes.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.2/1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 5.5, "smart_os": "Não",
        "extra_features": ["QD-OLED Custo-Benefício", "Pantone Validated", "180Hz 0.03ms", "Glare Free"],
        "reviews": [
            {"source": "Samsung Oficial", "status": "Ficha Oficial", "rating_tier": "OLED Entrada 180Hz", "summary": "Traz tempo de resposta 0.03ms e contraste OLED infinito para faixa de preço intermediária.", "url": _rtings_search_url("LS27FG500")},
        ],
    },
    "MPG321URX": {
        "brand": "MSI", "line": "MPG QD-OLED",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (3ª Ger.)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 20, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 97.0, "gamut_rec2020_pct": 80.5,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.1, "delta_e_max": 2.3, "srgb_clamp_mode": True,
        "calibration_notes": "Um dos 32\" 4K OLED mais completos em conectividade (USB-C 90W + KVM + resfriamento sem fan).",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.6,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Quase imperceptível (~140 PPI 4K)", "text_clarity_score": 8.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos excelentes.",
        "panel_quality_score": 94, "build_quality_score": 8.9, "cooling_type": "Grafeno + Heatsink Fanless (0 dB)",
        "qc_notes": "Totalmente silencioso (sem ventoinha!) com filme de grafeno e 3 anos de garantia OLED Care 2.0.",
        "burn_in_risk": "Baixo-Moderado (OLED Care 2.0 + 3a)", "burn_in_risk_score": 78,
        "burn_in_history": "MSI OLED Care 2.0 adiciona detecção de limites, logos e taskbar com garantia global de 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["MSI OLED Care 2.0", "Grafeno Fanless", "Taskbar Detection", "Multi Logo Detection"],
        "power_sdr_w": 42, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 3.5mm.",
        "hdmi_ports": "2x HDMI 2.1 (48 Gbps)", "dp_ports": "1x DisplayPort 1.4a", "usbc_pd_w": 90, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.6, "smart_os": "Não",
        "extra_features": ["Fanless Grafeno 0dB", "USB-C 90W PD", "KVM", "HDMI 2.1 48Gbps", "OLED Care 2.0 (3 Anos)"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Favorito Custo/Recursos 4K", "summary": "Excelente valor frente ao PG32UCDM mantendo USB-C 90W, KVM, resfriamento silencioso sem fan e ótima calibração.", "url": "https://www.rtings.com/monitor/reviews/msi/mpg-321urx-qd-oled"},
            {"source": "Monitors Unboxed", "status": "Publicado", "rating_tier": "Top Pick 4K OLED", "summary": "Recomendado pela ausência de ventoinha, firmware ativo e ótimo conjunto de portas.", "url": _monitors_unboxed_url("MPG 321URX")},
        ],
    },
    "MPG271QRX": {
        "brand": "MSI", "line": "MPG QD-OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 360, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 360Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 20, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.2, "delta_e_max": 2.6, "srgb_clamp_mode": True,
        "calibration_notes": "Inclui USB-C 90W PD, KVM e HDMI 2.1 48Gbps completos.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.4, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync + G-Sync Compatible (48–360Hz)", "vrr_min_hz": 48, "vrr_max_hz": 360, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 93, "build_quality_score": 8.9, "cooling_type": "Grafeno + Heatsink Fanless",
        "qc_notes": "Supera o AW2725DF em portas (HDMI 2.1 48Gbps + USB-C 90W PD + P2 + KVM).",
        "burn_in_risk": "Baixo-Moderado (OLED Care 2.0 + 3a)", "burn_in_risk_score": 78,
        "burn_in_history": "Garantia 3 anos burn-in MSI com OLED Care 2.0 e refrigeração silenciosa sem ventoinha.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["MSI OLED Care 2.0", "Grafeno Fanless", "Taskbar Detection"],
        "power_sdr_w": 39, "power_hdr_max_w": 90, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1 (48 Gbps)", "dp_ports": "1x DisplayPort 1.4a", "usbc_pd_w": 90, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.3, "smart_os": "Não",
        "extra_features": ["QD-OLED 360Hz", "Fanless Grafeno", "USB-C 90W PD", "KVM", "HDMI 2.1 48Gbps"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Top QD-OLED 1440p 360Hz", "summary": "Movimento 360Hz excepcional com USB-C 90W PD e HDMI 2.1 48Gbps completos.", "url": "https://www.rtings.com/monitor/reviews/msi/mpg-271qrx-qd-oled"},
        ],
    },
    "MPG272URX": {
        "brand": "MSI", "line": "MPG QD-OLED",
        "screen_inches": 26.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED (4ª Ger. 27\" 4K)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 255, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 470, "hdr_100_nits": 255,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 96.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.1, "delta_e_max": 2.4, "srgb_clamp_mode": True,
        "calibration_notes": "Painel 4ª geração 27\" 4K (166 PPI) com DisplayPort 2.1a UHBR20 real (80 Gbps sem DSC).",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "G-Sync Compatible + FreeSync (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não! DP 2.1a UHBR20 (80 Gbps)",
        "subpixel_layout": "Triangular QD-OLED (4ª Ger. 166 PPI)", "text_fringing": "Quase zero (~166 PPI)", "text_clarity_score": 9.1,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 95, "build_quality_score": 9.1, "cooling_type": "Grafeno + Fanless",
        "qc_notes": "Combinação rara de 166 PPI + DP 2.1 UHBR20 + 98W USB-C PD.",
        "burn_in_risk": "Baixo (4ª Ger. + OLED Care 2.0 + 3a)", "burn_in_risk_score": 80,
        "burn_in_history": "5-layer EL emissor 4ª geração + garantia burn-in 3 anos MSI.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["MSI OLED Care 2.0", "Grafeno Fanless", "AI Care Sensor"],
        "power_sdr_w": 40, "power_hdr_max_w": 96, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1 (48 Gbps)", "dp_ports": "1x DP 2.1a UHBR20 (80 Gbps)", "usbc_pd_w": 98, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.1, "smart_os": "Não",
        "extra_features": ["DP 2.1a UHBR20 80Gbps", "27\" 4K 166 PPI", "USB-C 98W PD", "KVM", "Fanless Grafeno"],
        "reviews": [
            {"source": "RTINGS / TFTCentral", "status": "Publicado", "rating_tier": "Referência DP 2.1 4K", "summary": "Destaque por suportar 4K 240Hz nativo sem DSC via DP 2.1 UHBR20 e altíssima nitidez 166 PPI.", "url": "https://www.rtings.com/monitor/reviews/msi/mpg-272urx-qd-oled"},
        ],
    },
    "34R83Q": {
        "brand": "TCL", "line": "Professional / QD-Mini LED",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1500R", "refresh_hz": 170, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va_miniled", "is_miniled": True, "local_dimming_zones": 1152,
        "panel_tech_label": "Fast-HVA QD-Mini LED (1152 zonas)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 650, "sdr_min_nits": 45, "hdr_peak_nits": 1600, "hdr_10_nits": 1450, "hdr_100_nits": 750,
        "hdr_cert": "VESA DisplayHDR 1400", "abl_aggressiveness": "Nenhum (LCD Full-Array 1152 zonas)",
        "contrast_native": "~4000:1 (nativo) / >25000:1 (Mini-LED)", "contrast_ratio_num": 28000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 97.0, "gamut_adobe_rgb_pct": 92.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.7, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "1152 zonas Mini-LED com brilho HDR até 1600 nits superando qualquer OLED em cenas diurnas claras.",
        "motion_clarity_score": 7.6, "overshoot_level": "Baixo-Moderado (leve rastro VA em preto absoluto)", "input_lag_native_ms": 4.8, "input_lag_60hz_ms": 9.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + G-Sync Compatible (48–170Hz)", "vrr_min_hz": 48, "vrr_max_hz": 170, "lfc_support": True,
        "vrr_flicker": "Moderado (VA + Local Dimming em VRR)", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (Fast-HVA)", "text_fringing": "Nenhum (~110 PPI RGB nítido)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom (Matte + alto brilho combate qualquer janela)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.4, "viewing_angle_notes": "Painel VA perde contraste/saturação fora do centro horizontal (>25°).",
        "panel_quality_score": 88, "build_quality_score": 8.6, "cooling_type": "Convencional LCD",
        "qc_notes": "Leve blooming inevitável em legendas/cursores brancos sobre preto, mas contraste local em jogos HDR é incrível e zero burn-in.",
        "burn_in_risk": "Nulo (LCD QD-Mini LED)", "burn_in_risk_score": 100,
        "burn_in_history": "100% imune a burn-in por usar backlight Mini-LED + cristais líquidos Fast-HVA.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 48, "power_hdr_max_w": 135, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 3W", "speaker_quality_score": 4.5, "audio_notes": "Alto-falantes básicos integrados.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 90, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.5, "smart_os": "Não",
        "extra_features": ["1152 Zonas QD-Mini LED", "DisplayHDR 1400 (1600 nits)", "USB-C 90W PD", "KVM", "Zero Burn-In"],
        "reviews": [
            {"source": "Notebookcheck / TCL", "status": "Publicado", "rating_tier": "Monstro HDR LCD Sem Burn-In", "summary": "1152 zonas QD-Mini LED, 1600 nits HDR 1400 e USB-C 90W PD com ótimo texto RGB para trabalho + jogos.", "url": _rtings_search_url("TCL 34R83Q")},
        ],
    },
    "25G64": {
        "brand": "TCL", "line": "QD-Mini LED",
        "screen_inches": 24.5, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 300, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 180,
        "panel_tech_label": "QD-Mini LED (180 zonas 300Hz)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 350, "sdr_min_nits": 40, "hdr_peak_nits": 600, "hdr_10_nits": 550, "hdr_100_nits": 380,
        "hdr_cert": "VESA DisplayHDR 600", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1200:1 / ~6000:1 c/ dimming", "contrast_ratio_num": 5500,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 95.0, "gamut_adobe_rgb_pct": 85.0, "gamut_rec2020_pct": 68.0,
        "color_depth_bits": "10-bit até 240Hz / 8-bit em 300Hz", "factory_calibrated": True, "delta_e_srgb_avg": 2.1, "delta_e_max": 4.2, "srgb_clamp_mode": True,
        "calibration_notes": "10-bit requer baixar para 240Hz; a 300Hz opera em 8-bit. Foco em HDR600 acessível + 300Hz.",
        "motion_clarity_score": 8.4, "overshoot_level": "Leve", "input_lag_native_ms": 3.0, "input_lag_60hz_ms": 8.5,
        "vrr_support": True, "vrr_formats": "FreeSync + Adaptive-Sync (48–300Hz)", "vrr_min_hz": 48, "vrr_max_hz": 300, "lfc_support": True,
        "vrr_flicker": "Mínimo", "bfi_strobing": "Sim (MPRT)", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe", "text_fringing": "Nenhum (~90 PPI FHD)", "text_clarity_score": 7.6,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos de visão (alguns lotes regionais usam Fast HVA/Fast IPS).",
        "panel_quality_score": 83, "build_quality_score": 8.0, "cooling_type": "Convencional LCD",
        "qc_notes": "180 zonas dão preto bem melhor que IPS comum, porém com algum blooming em objetos pequenos escuros.",
        "burn_in_risk": "Nulo (LCD Mini-LED)", "burn_in_risk_score": 100,
        "burn_in_history": "Painel LCD com backlight QD-Mini LED — zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 28, "power_hdr_max_w": 55, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 4.9, "smart_os": "Não",
        "extra_features": ["180 Zonas QD-Mini LED", "300Hz", "DisplayHDR 600", "Ergonomia Completa"],
        "reviews": [
            {"source": "DisplaySpecs / TCL", "status": "Ficha Oficial", "rating_tier": "Custo-Benefício Mini-LED 300Hz", "summary": "Raro 24.5\" 300Hz com 180 zonas QD-Mini LED e HDR600 nesta faixa de preço no Brasil.", "url": _displayspec_search_url("TCL 25G64")},
        ],
    },
    "MG900": {
        "brand": "KBM!", "line": "KBM! Gaming",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1500R", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va_miniled", "is_miniled": True, "local_dimming_zones": 576,
        "panel_tech_label": "VA Mini-LED Ultrawide", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 450, "sdr_min_nits": 40, "hdr_peak_nits": 1000, "hdr_10_nits": 900, "hdr_100_nits": 480,
        "hdr_cert": "HDR1000", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3500:1 / ~18000:1 Mini-LED", "contrast_ratio_num": 18000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 95.0, "gamut_adobe_rgb_pct": 88.0, "gamut_rec2020_pct": 70.0,
        "color_depth_bits": "10-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.6, "delta_e_max": 5.0, "srgb_clamp_mode": True,
        "calibration_notes": "Baseado em célula CSOT VA Mini-LED 34\" 180Hz com USB-C.",
        "motion_clarity_score": 7.3, "overshoot_level": "Moderado (típico VA em transições escuras)", "input_lag_native_ms": 5.2, "input_lag_60hz_ms": 10.0,
        "vrr_support": True, "vrr_formats": "FreeSync / Adaptive-Sync", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Moderado (VA)", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~110 PPI)", "text_clarity_score": 8.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.2, "viewing_angle_notes": "Painel VA curvo exige visualização centralizada.",
        "panel_quality_score": 81, "build_quality_score": 7.9, "cooling_type": "Convencional",
        "qc_notes": "Opção Mini-LED ultrawide de entrada KaBuM! com HDR forte e USB-C.",
        "burn_in_risk": "Nulo (LCD Mini-LED)", "burn_in_risk_score": 100,
        "burn_in_history": "100% imune a burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 46, "power_hdr_max_w": 120, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 65, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.6, "smart_os": "Não",
        "extra_features": ["Mini-LED Ultrawide", "180Hz WQHD", "USB-C PD", "PiP/PbP", "Zero Burn-In"],
        "reviews": [
            {"source": "KaBuM! / CanalTech", "status": "Ficha BR", "rating_tier": "Mini-LED Nacional Custo-Benefício", "summary": "Traz backlight Mini-LED + USB-C e 180Hz em painel VA CSOT 34\".", "url": _rtings_search_url("KBM MG900")},
        ],
    },
    "U2725QE": {
        "brand": "Dell", "line": "UltraSharp",
        "screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 120, "response_gtg_ms": 5.0,
        "panel_family": "LCD", "panel_subtype": "ips_black", "is_miniled": False,
        "panel_tech_label": "IPS Black 120Hz", "coating": "Matte Anti-Reflexo Suave",
        "sdr_peak_nits": 450, "sdr_min_nits": 28, "hdr_peak_nits": 600, "hdr_10_nits": 550, "hdr_100_nits": 450,
        "hdr_cert": "VESA DisplayHDR 600", "abl_aggressiveness": "Nenhum (LCD)",
        "contrast_native": "~3000:1 (IPS Black Gen 2)", "contrast_ratio_num": 3000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 72.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.1, "delta_e_max": 2.0, "srgb_clamp_mode": True,
        "calibration_notes": "IPS Black 2ª geração entrega ~3000:1 (triplo do IPS comum) com precisão ΔE < 2 e 120Hz suaves.",
        "motion_clarity_score": 7.0, "overshoot_level": "Baixo", "input_lag_native_ms": 7.5, "input_lag_60hz_ms": 11.0,
        "vrr_support": True, "vrr_formats": "VRR 48–120Hz", "vrr_min_hz": 48, "vrr_max_hz": 120, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (163 PPI 4K)", "text_fringing": "Zero — Referência absoluta em nitidez de texto", "text_clarity_score": 9.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (ComfortView Plus + Anti-Glare)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.9, "viewing_angle_notes": "Ótima estabilidade lateral com menor IPS glow.",
        "panel_quality_score": 95, "build_quality_score": 9.4, "cooling_type": "Convencional Silencioso",
        "qc_notes": "O monitor definitivo para produtividade/código/Mac/Windows: zero burn-in, texto 163 PPI perfeito e Hub TB4 140W.",
        "burn_in_risk": "Nulo (LCD IPS Black)", "burn_in_risk_score": 100,
        "burn_in_history": "100% imune a burn-in; ideal para IDEs, planilhas e 10h+ diárias de texto estático.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)", "Garantia ProSupport/Premium Dell 3 Anos"],
        "power_sdr_w": 26, "power_hdr_max_w": 70, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui (Barra de Som Dell opcional)", "speaker_quality_score": 0, "audio_notes": "Sem alto-falantes; saída P2.",
        "hdmi_ports": "1x HDMI 2.1", "dp_ports": "1x DP 1.4 + Out MST", "usbc_pd_w": 140, "usb_hub_ports": 5,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.1, "smart_os": "Não",
        "extra_features": ["IPS Black ~3000:1", "120Hz VRR", "Thunderbolt 4 140W PD", "RJ45 2.5GbE", "KVM + Daisy-Chain", "163 PPI"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Rei Produtividade 27\" 4K", "summary": "Excepcional em texto (163 PPI RGB), hub Thunderbolt 4 140W + Ethernet 2.5Gb + KVM e novo contraste IPS Black 3000:1 a 120Hz.", "url": "https://www.rtings.com/monitor/reviews/dell/u2725qe"},
        ],
    },
    "U3225QE": {
        "brand": "Dell", "line": "UltraSharp",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 120, "response_gtg_ms": 5.0,
        "panel_family": "LCD", "panel_subtype": "ips_black", "is_miniled": False,
        "panel_tech_label": "IPS Black 120Hz", "coating": "Matte Anti-Reflexo Suave",
        "sdr_peak_nits": 450, "sdr_min_nits": 28, "hdr_peak_nits": 600, "hdr_10_nits": 550, "hdr_100_nits": 450,
        "hdr_cert": "VESA DisplayHDR 600", "abl_aggressiveness": "Nenhum (LCD)",
        "contrast_native": "~3000:1 (IPS Black Gen 2)", "contrast_ratio_num": 3000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 72.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.1, "delta_e_max": 2.0, "srgb_clamp_mode": True,
        "calibration_notes": "Irmão 31.5\" do U2725QE com IPS Black ~3000:1, 120Hz e Thunderbolt 4 de 140W.",
        "motion_clarity_score": 7.0, "overshoot_level": "Baixo", "input_lag_native_ms": 7.8, "input_lag_60hz_ms": 11.2,
        "vrr_support": True, "vrr_formats": "VRR 48–120Hz", "vrr_min_hz": 48, "vrr_max_hz": 120, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (140 PPI 4K)", "text_fringing": "Zero (~140 PPI perfeito sem escala agressiva)", "text_clarity_score": 9.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (ComfortView Plus)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.9, "viewing_angle_notes": "Ótima uniformidade lateral.",
        "panel_quality_score": 95, "build_quality_score": 9.4, "cooling_type": "Convencional Silencioso",
        "qc_notes": "Melhor equilíbrio de espaço útil e PPI para quem trabalha horas em 4K 32\" sem medo de burn-in.",
        "burn_in_risk": "Nulo (LCD IPS Black)", "burn_in_risk_score": 100,
        "burn_in_history": "100% imune a burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)", "Garantia Dell 3 Anos"],
        "power_sdr_w": 31, "power_hdr_max_w": 80, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.1", "dp_ports": "1x DP 1.4 + Out MST", "usbc_pd_w": 140, "usb_hub_ports": 5,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 9.3, "smart_os": "Não",
        "extra_features": ["IPS Black ~3000:1", "120Hz VRR", "Thunderbolt 4 140W PD", "RJ45 2.5GbE", "KVM + Daisy-Chain"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Rei Produtividade 32\" 4K", "summary": "Mesmos ganhos do U2725QE (IPS Black 3000:1, 120Hz, TB4 140W, KVM e 2.5GbE) em tela maior de 31.5\".", "url": "https://www.rtings.com/monitor/reviews/dell/u3225qe"},
        ],
    },
    "XG27ACS": {
        "brand": "ASUS", "line": "ROG Strix",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "Fast IPS 180Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 45, "hdr_peak_nits": 420, "hdr_10_nits": 420, "hdr_100_nits": 400,
        "hdr_cert": "VESA DisplayHDR 400 (Sem dimming real)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1150:1", "contrast_ratio_num": 1150,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 95.0, "gamut_adobe_rgb_pct": 87.0, "gamut_rec2020_pct": 69.0,
        "color_depth_bits": "8-bit + FRC", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Um dos melhores Fast IPS 1440p 180Hz em resposta + overdrive variável (ELMB Sync).",
        "motion_clarity_score": 8.6, "overshoot_level": "Baixo (Variable Overdrive excelente)", "input_lag_native_ms": 3.4, "input_lag_60hz_ms": 8.2,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible + ELMB Sync (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "ELMB Sync (VRR + BFI)", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (Fast IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 7.9, "viewing_angle_notes": "Bons ângulos IPS com leve glow em preto em sala escura.",
        "panel_quality_score": 85, "build_quality_score": 8.4, "cooling_type": "Convencional",
        "qc_notes": "Baixo contraste nativo (~1150:1) em sala totalmente escura, mas imbatível custo-benefício Fast IPS 1440p.",
        "burn_in_risk": "Nulo (LCD Fast IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 24, "power_hdr_max_w": 36, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 + suporte smartphone na base.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 7.5, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.6, "smart_os": "Não",
        "extra_features": ["ELMB Sync (BFI + VRR)", "Variable Overdrive", "USB-C Vídeo 7.5W", "Suporte de celular na base"],
        "reviews": [
            {"source": "RTINGS / Monitors Unboxed", "status": "Publicado", "rating_tier": "Top Budget QHD 180Hz IPS", "summary": "Movimento limpo em toda a faixa VRR, calibração sRGB precisa e ótima ergonomia na categoria.", "url": "https://www.rtings.com/monitor/reviews/asus/rog-strix-xg27acs"},
        ],
    },
    "XL2546X": {
        "brand": "BenQ", "line": "ZOWIE Esports",
        "screen_inches": 24.1, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.5,
        "panel_family": "LCD", "panel_subtype": "tn", "is_miniled": False,
        "panel_tech_label": "Fast TN (DyAc 2)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 320, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 320,
        "hdr_cert": "Sem HDR", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~950:1", "contrast_ratio_num": 950,
        "gamut_srgb_pct": 98.0, "gamut_dci_p3_pct": 78.0, "gamut_adobe_rgb_pct": 75.0, "gamut_rec2020_pct": 55.0,
        "color_depth_bits": "8-bit (6-bit + FRC)", "factory_calibrated": False, "delta_e_srgb_avg": 3.5, "delta_e_max": 6.5, "srgb_clamp_mode": False,
        "calibration_notes": "Construído exclusivamente para clareza de movimento competitiva com DyAc 2 dual-backlight.",
        "motion_clarity_score": 9.3, "overshoot_level": "Leve-Moderado (foco BFI)", "input_lag_native_ms": 1.6, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync (desativa DyAc 2)", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "DyAc 2 (Dual Backlight — Referência FPS)", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (TN)", "text_fringing": "Nenhum (~91 PPI)", "text_clarity_score": 7.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente c/ Shielding Hood",
        "viewing_angle_h": 170, "viewing_angle_v": 160, "viewing_angle_score": 3.2, "viewing_angle_notes": "Ângulos TN estreitos — cor e brilho mudam ao olhar de baixo/cima.",
        "panel_quality_score": 78, "build_quality_score": 9.2, "cooling_type": "Convencional",
        "qc_notes": "Padrão de torneios CS2/Valorant; qualidade de imagem/HDR/ângulos é fraca comparada a IPS/OLED.",
        "burn_in_risk": "Nulo (LCD Fast TN)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 24, "power_hdr_max_w": 26, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "3x HDMI 2.0", "dp_ports": "1x DisplayPort 1.2", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["DyAc 2 Dual-Backlight", "S-Switch / XL Setting to Share", "Abas Laterais (Hoods)", "280Hz Fast TN"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Especialista CS2 / DyAc 2", "summary": "Clareza de movimento de elite via DyAc 2 para FPS competitivos; fraco fora de jogos competitivos.", "url": "https://www.rtings.com/monitor/reviews/benq/zowie-xl2546x"},
        ],
    },
    "XL2566X": {
        "brand": "BenQ", "line": "ZOWIE Esports",
        "screen_inches": 24.1, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 400, "response_gtg_ms": 0.5,
        "panel_family": "LCD", "panel_subtype": "tn", "is_miniled": False,
        "panel_tech_label": "Fast TN 400Hz (DyAc 2)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 320, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 320,
        "hdr_cert": "Sem HDR", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~950:1", "contrast_ratio_num": 950,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 82.0, "gamut_adobe_rgb_pct": 76.0, "gamut_rec2020_pct": 56.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 3.2, "delta_e_max": 6.0, "srgb_clamp_mode": False,
        "calibration_notes": "Painel Fast TN 400Hz voltado puramente a campeonatos de tiro tático.",
        "motion_clarity_score": 9.6, "overshoot_level": "Leve-Moderado", "input_lag_native_ms": 1.3, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync", "vrr_min_hz": 48, "vrr_max_hz": 400, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "DyAc 2 (400Hz Strobe)", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (TN)", "text_fringing": "Nenhum (~91 PPI)", "text_clarity_score": 7.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente c/ Hoods",
        "viewing_angle_h": 170, "viewing_angle_v": 160, "viewing_angle_score": 3.2, "viewing_angle_notes": "Ângulos TN estreitos.",
        "panel_quality_score": 80, "build_quality_score": 9.3, "cooling_type": "Convencional",
        "qc_notes": "OLEDs 360-500Hz oferecem cores muito superiores, mas ZOWIE mantém DyAc 2 preferido por pró-players de CS2.",
        "burn_in_risk": "Nulo (LCD Fast TN)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 26, "power_hdr_max_w": 28, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "3x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.2, "smart_os": "Não",
        "extra_features": ["400Hz Fast TN", "DyAc 2", "S-Switch + Abas Hood", "Base com trava numérica"],
        "reviews": [
            {"source": "Monitors Unboxed / ProSettings", "status": "Publicado", "rating_tier": "Padrão Torneios 400Hz", "summary": "DyAc 2 a 400Hz mantém clareza excepcional de mira em spray/flicks.", "url": _rtings_search_url("XL2566X+")},
        ],
    },
    "CQ32G4E": {
        "brand": "AOC", "line": "AOC Gaming G4",
        "screen_inches": 31.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "1500R", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_va", "is_miniled": False,
        "panel_tech_label": "Fast VA Curvo 180Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 300,
        "hdr_cert": "HDR10 (Sem dimming local)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3500:1", "contrast_ratio_num": 3500,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 91.0, "gamut_adobe_rgb_pct": 83.0, "gamut_rec2020_pct": 66.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.7, "delta_e_max": 5.2, "srgb_clamp_mode": True,
        "calibration_notes": "Muito popular em promoções BR (~R$ 880-1.300) entregando 31.5\" QHD 180Hz com contraste VA alto.",
        "motion_clarity_score": 7.1, "overshoot_level": "Moderado (leve black smearing em tons escuros)", "input_lag_native_ms": 4.2, "input_lag_60hz_ms": 9.0,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado (típico VA)", "bfi_strobing": "MBR (0.5ms MPRT)", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~93 PPI QHD 32\")", "text_clarity_score": 7.9,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.1, "viewing_angle_notes": "Curvatura 1500R ajuda quando sentado ao centro.",
        "panel_quality_score": 79, "build_quality_score": 7.6, "cooling_type": "Convencional",
        "qc_notes": "Base costuma oferecer apenas inclinação; ótimo contraste (~3500:1) em sala escura sem gastar com OLED.",
        "burn_in_risk": "Nulo (LCD Fast VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 32, "power_hdr_max_w": 45, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 6.0, "smart_os": "Não",
        "extra_features": ["31.5\" QHD 180Hz Custo-Benefício", "Contraste ~3500:1", "MBR 0.5ms MPRT", "Curvo 1500R"],
        "reviews": [
            {"source": "AOC BR / Comunidade", "status": "Ficha Oficial BR", "rating_tier": "Campeão Custo-Benefício 32\" QHD", "summary": "Fast VA 31.5\" QHD 180Hz com alto contraste nativo e frequência de promoções abaixo de R$ 1.100.", "url": _displayspec_search_url("AOC CQ32G4E")},
        ],
    },
    "27GS60F": {
        "brand": "LG", "line": "UltraGear",
        "screen_inches": 27.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "IPS 180Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 300,
        "hdr_cert": "HDR10 (Sem dimming local)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1000:1", "contrast_ratio_num": 1000,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 82.0, "gamut_adobe_rgb_pct": 76.0, "gamut_rec2020_pct": 58.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.4, "delta_e_max": 4.8, "srgb_clamp_mode": True,
        "calibration_notes": "IPS 180Hz popular no Brasil com 99% sRGB.",
        "motion_clarity_score": 8.3, "overshoot_level": "Baixo", "input_lag_native_ms": 3.9, "input_lag_60hz_ms": 8.8,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~82 PPI FHD 27\")", "text_clarity_score": 7.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.1, "viewing_angle_notes": "Ótimos ângulos IPS.",
        "panel_quality_score": 79, "build_quality_score": 7.7, "cooling_type": "Convencional",
        "qc_notes": "Full HD em 27\" tem menor PPI (82) se ficar muito perto; excelente para quem prioriza FPS altos em GPU intermediária.",
        "burn_in_risk": "Nulo (LCD IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 24, "power_hdr_max_w": 30, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 5.3, "smart_os": "Não",
        "extra_features": ["99% sRGB IPS", "180Hz 1ms GtG", "G-Sync Compatible + FreeSync", "DAS + Black Stabilizer"],
        "reviews": [
            {"source": "LG / Comunidade BR", "status": "Ficha Oficial", "rating_tier": "Best-Seller Full HD 180Hz", "summary": "IPS 180Hz confiável de 1ms GtG com suporte oficial G-Sync Compatible e FreeSync.", "url": _rtings_search_url("LG 27GS60F")},
        ],
    },
    "24G4P": {
        "brand": "AOC", "line": "AOC Gaming G4",
        "screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "Fast IPS 180Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 300,
        "hdr_cert": "HDR10 Básico", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1250:1", "contrast_ratio_num": 1250,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 93.0, "gamut_adobe_rgb_pct": 85.0, "gamut_rec2020_pct": 66.0,
        "color_depth_bits": "8-bit (6-bit+FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 1.8, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "Sucessor do clássico 24G2 com 180Hz, base completa (altura + pivô) e bom contraste para IPS.",
        "motion_clarity_score": 8.4, "overshoot_level": "Baixo", "input_lag_native_ms": 3.5, "input_lag_60hz_ms": 8.3,
        "vrr_support": True, "vrr_formats": "G-Sync Compatible + Adaptive-Sync (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "MBR", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~93 PPI)", "text_clarity_score": 8.0,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.1, "viewing_angle_notes": "Ótimos ângulos IPS.",
        "panel_quality_score": 82, "build_quality_score": 8.2, "cooling_type": "Convencional",
        "qc_notes": "Excelente base ergonômica completa já na entrada (~R$ 750-1.000).",
        "burn_in_risk": "Nulo (LCD Fast IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 22, "power_hdr_max_w": 28, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 4.2, "smart_os": "Não",
        "extra_features": ["Fast IPS 180Hz", "Base Ajuste Altura/Pivô/Giro", "G-Sync Compatible"],
        "reviews": [
            {"source": "Monitors Unboxed / RTINGS", "status": "Publicado", "rating_tier": "Referência Budget 24\" 180Hz", "summary": "Série 24G4/27G4 elogiada pela calibração sRGB, contraste IPS sólido e base ergonômica completa.", "url": _rtings_search_url("AOC 24G4")},
        ],
    },
    "27G4P": {
        "brand": "AOC", "line": "AOC Gaming G4",
        "screen_inches": 27.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "Fast IPS 180Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 40, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 300,
        "hdr_cert": "HDR10 Básico", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1200:1", "contrast_ratio_num": 1200,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 93.0, "gamut_adobe_rgb_pct": 85.0, "gamut_rec2020_pct": 66.0,
        "color_depth_bits": "8-bit (6-bit+FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 1.9, "delta_e_max": 3.6, "srgb_clamp_mode": True,
        "calibration_notes": "Versão de 27\" Full HD do AOC 24G4 com base completa e 180Hz.",
        "motion_clarity_score": 8.4, "overshoot_level": "Baixo", "input_lag_native_ms": 3.6, "input_lag_60hz_ms": 8.4,
        "vrr_support": True, "vrr_formats": "G-Sync Compatible + Adaptive-Sync (48–180Hz)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "MBR", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~82 PPI FHD 27\")", "text_clarity_score": 7.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.1, "viewing_angle_notes": "Ótimos ângulos IPS.",
        "panel_quality_score": 81, "build_quality_score": 8.2, "cooling_type": "Convencional",
        "qc_notes": "Muito competitivo abaixo de R$ 950 com ajuste de altura e pivô.",
        "burn_in_risk": "Nulo (LCD Fast IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 24, "power_hdr_max_w": 30, "power_standby_w": 0.4,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 5.4, "smart_os": "Não",
        "extra_features": ["Fast IPS 180Hz", "Base Ergonomia Completa", "G-Sync Compatible"],
        "reviews": [
            {"source": "RTINGS / AOC BR", "status": "Publicado", "rating_tier": "Excelente Custo-Benefício", "summary": "Família G4 recomendada pela ergonomia de série, resposta Fast IPS rápida e cores acima da média FHD.", "url": _rtings_search_url("AOC 27G4")},
        ],
    },
    "PA279CRV": {
        "brand": "ASUS", "line": "ProArt",
        "screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 60, "response_gtg_ms": 5.0,
        "panel_family": "LCD", "panel_subtype": "ips", "is_miniled": False,
        "panel_tech_label": "IPS ProArt Calman 99% DCI-P3", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 350, "sdr_min_nits": 35, "hdr_peak_nits": 400, "hdr_10_nits": 400, "hdr_100_nits": 350,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1200:1", "contrast_ratio_num": 1200,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 99.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.0, "delta_e_max": 2.0, "srgb_clamp_mode": True,
        "calibration_notes": "Calman Verified ΔE < 2 com 99% DCI-P3 e 99% Adobe RGB para design/impressão.",
        "motion_clarity_score": 5.8, "overshoot_level": "Baixo", "input_lag_native_ms": 9.5, "input_lag_60hz_ms": 9.5,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync (40–60Hz)", "vrr_min_hz": 40, "vrr_max_hz": 60, "lfc_support": False,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (163 PPI 4K)", "text_fringing": "Zero (~163 PPI)", "text_clarity_score": 9.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.4, "viewing_angle_notes": "Ângulos amplos IPS.",
        "panel_quality_score": 90, "build_quality_score": 8.8, "cooling_type": "Convencional",
        "qc_notes": "60Hz limita fluidez frente ao Dell U2725QE (120Hz), mas cobre Adobe RGB de elite com 96W PD.",
        "burn_in_risk": "Nulo (LCD IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 26, "power_hdr_max_w": 45, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.5, "audio_notes": "Som básico integrado.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DP 1.4 + Out Daisy-Chain", "usbc_pd_w": 96, "usb_hub_ports": 4,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 5.8, "smart_os": "Não",
        "extra_features": ["Calman Verified ΔE < 2", "99% AdobeRGB + 99% DCI-P3", "USB-C 96W PD", "Daisy-Chain DP"],
        "reviews": [
            {"source": "RTINGS / ASUS", "status": "Publicado", "rating_tier": "Top Edição/Design", "summary": "Excelente cobertura AdobeRGB e DCI-P3 out-of-box com 96W USB-C PD.", "url": "https://www.rtings.com/monitor/reviews/asus/proart-display-pa279crv"},
        ],
    },
    "M27QX": {
        "brand": "Gigabyte", "line": "Gigabyte M-Series",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "SS IPS 240Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 350, "sdr_min_nits": 40, "hdr_peak_nits": 400, "hdr_10_nits": 400, "hdr_100_nits": 350,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1100:1", "contrast_ratio_num": 1100,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 92.0, "gamut_adobe_rgb_pct": 85.0, "gamut_rec2020_pct": 66.0,
        "color_depth_bits": "10-bit (8-bit + FRC)", "factory_calibrated": False, "delta_e_srgb_avg": 2.1, "delta_e_max": 4.2, "srgb_clamp_mode": True,
        "calibration_notes": "Versão 240Hz corrigiu o subpixel BGR do antigo M27Q — agora usa RGB Stripe limpo + KVM.",
        "motion_clarity_score": 8.9, "overshoot_level": "Baixo", "input_lag_native_ms": 2.9, "input_lag_60hz_ms": 8.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Aim Stabilizer Sync", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (M27Q X Rev)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 85, "build_quality_score": 8.3, "cooling_type": "Convencional",
        "qc_notes": "Famoso por incluir KVM integrado em 1440p 240Hz IPS.",
        "burn_in_risk": "Nulo (LCD SS IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 29, "power_hdr_max_w": 42, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 18, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["240Hz SS IPS", "KVM Integrado", "USB-C Vídeo 18W", "Aim Stabilizer Sync"],
        "reviews": [
            {"source": "RTINGS / Hardware Unboxed", "status": "Publicado", "rating_tier": "Top 1440p 240Hz IPS c/ KVM", "summary": "Movimento 240Hz muito rápido, texto RGB nítido (melhor que M27Q antigo) e KVM integrado.", "url": "https://www.rtings.com/monitor/reviews/gigabyte/m27q-x"},
        ],
    },
    "MO27Q2A": {
        "brand": "Gigabyte", "line": "Gaming QD-OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 280Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.4, "delta_e_max": 2.9, "srgb_clamp_mode": True,
        "calibration_notes": "Variante QD-OLED 280Hz (não confundir com MO27Q28G que é Tandem WOLED).",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.7, "input_lag_60hz_ms": 7.7,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–280Hz)", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Opcional em HDMI 2.1",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 91, "build_quality_score": 8.6, "cooling_type": "Grafeno / Passivo",
        "qc_notes": "Atenção na sigla Gigabyte: MO27Q2/MO27Q2A = QD-OLED 240/280Hz; MO27Q28G = Tandem WOLED.",
        "burn_in_risk": "Baixo-Moderado (AI OLED Care + 3a)", "burn_in_risk_score": 77,
        "burn_in_history": "Proteções de cuidado por IA Gigabyte e garantia de 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Gigabyte AI OLED Care", "Pixel Shift", "APL Stabilize"],
        "power_sdr_w": 36, "power_hdr_max_w": 84, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 18, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.3, "smart_os": "Não",
        "extra_features": ["QD-OLED 280Hz", "KVM Integrado", "HDMI 2.1", "USB-C 18W"],
        "reviews": [
            {"source": "Gigabyte Oficial", "status": "Ficha Oficial", "rating_tier": "QD-OLED Custo-Benefício 280Hz", "summary": "Equilibra painel QD-OLED 280Hz com KVM e AI OLED Care por preço mais competitivo no BR.", "url": _rtings_search_url("Gigabyte MO27Q2A")},
        ],
    },
    "MO27Q2": {
        "brand": "Gigabyte", "line": "Gaming QD-OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 240Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.4, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "Modelo QD-OLED 240Hz mais acessível da Gigabyte (cuidado: MO27Q28G é Tandem WOLED).",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 90, "build_quality_score": 8.5, "cooling_type": "Grafeno / Passivo",
        "qc_notes": "Ótimo valor de entrada na linha QD-OLED 240Hz no mercado BR (~R$ 4.000).",
        "burn_in_risk": "Baixo-Moderado (AI OLED Care + 3a)", "burn_in_risk_score": 76,
        "burn_in_history": "Inclui suíte AI OLED Care Gigabyte e garantia 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Gigabyte AI OLED Care", "Pixel Shift"],
        "power_sdr_w": 35, "power_hdr_max_w": 80, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.0, "audio_notes": "Caixas básicas integradas + P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 18, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.3, "smart_os": "Não",
        "extra_features": ["QD-OLED 240Hz", "KVM Integrado", "USB-C 18W", "Som 2x 5W", "HDMI 2.1"],
        "reviews": [
            {"source": "RTINGS / Gigabyte", "status": "Publicado", "rating_tier": "Custo-Benefício QD-OLED", "summary": "Entrega experiência QD-OLED 240Hz autêntica com KVM e HDMI 2.1 por preço bem agressivo.", "url": "https://www.rtings.com/monitor/reviews/gigabyte/mo27q2"},
        ],
    },
    "MAG272QPW": {
        "brand": "MSI", "line": "MAG QD-OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 280, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 280Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.4, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "Variante 280Hz branca/preta da série MAG com grafeno fanless e OLED Care 2.0.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.7, "input_lag_60hz_ms": 7.6,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 280, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 91, "build_quality_score": 8.6, "cooling_type": "Grafeno Fanless",
        "qc_notes": "Ótimo valor QD-OLED 280Hz sem ventoinha.",
        "burn_in_risk": "Baixo-Moderado (OLED Care 2.0 + 3a)", "burn_in_risk_score": 77,
        "burn_in_history": "MSI OLED Care 2.0 + garantia 3 anos burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["MSI OLED Care 2.0", "Grafeno Fanless"],
        "power_sdr_w": 36, "power_hdr_max_w": 84, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4a", "usbc_pd_w": 15, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.5, "smart_os": "Não",
        "extra_features": ["QD-OLED 280Hz", "Fanless Grafeno", "OLED Care 2.0", "HDMI 2.1"],
        "reviews": [
            {"source": "MSI Oficial", "status": "Ficha Oficial", "rating_tier": "QD-OLED 280Hz Custo-Benefício", "summary": "Série MAG traz painel QD-OLED 280Hz com grafeno silencioso e 3 anos de cobertura burn-in.", "url": _rtings_search_url("MSI MAG 272QPW")},
        ],
    },
    "Q27G4ZDR": {
        "brand": "AOC", "line": "AGON",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 240Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "HDR10 / True Black", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.1, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "Painel QD-OLED 240Hz de entrada da linha AOC Agon no Brasil.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.9,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 90, "build_quality_score": 8.4, "cooling_type": "Heatsink Passivo",
        "qc_notes": "Forte concorrente custo-benefício QD-OLED 240Hz em lojas BR.",
        "burn_in_risk": "Baixo-Moderado (OLED Care 3a)", "burn_in_risk_score": 76,
        "burn_in_history": "Garantia AOC de 3 anos para linha Agon OLED + rotinas Pixel Orbit.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Orbit", "Pixel Refresh", "Logo Dimming"],
        "power_sdr_w": 36, "power_hdr_max_w": 82, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.5, "smart_os": "Não",
        "extra_features": ["QD-OLED 240Hz", "99.1% DCI-P3", "HDMI 2.1", "Garantia Agon OLED"],
        "reviews": [
            {"source": "DisplaySpecs / AOC", "status": "Ficha Oficial", "rating_tier": "QD-OLED Agon 240Hz", "summary": "26.5\" QHD QD-OLED 240Hz 0.03ms com 99.1% DCI-P3 e HDMI 2.1.", "url": _displayspec_search_url("Q27G4ZDR")},
        ],
    },
    "42M2N8900": {
        "brand": "Philips", "line": "Evnia OLED",
        "screen_inches": 41.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 138, "response_gtg_ms": 0.1,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "WOLED 42\" 138Hz (Ambiglow)", "coating": "Anti-Glare Matte Suave",
        "sdr_peak_nits": 210, "sdr_min_nits": 20, "hdr_peak_nits": 750, "hdr_10_nits": 550, "hdr_100_nits": 150,
        "hdr_cert": "HDR10 / True Black", "abl_aggressiveness": "Moderado-Alto em tela branca",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Painel LG WOLED 42\" adaptado como monitor com USB-C 90W, KVM e som 20W DTS.",
        "motion_clarity_score": 9.5, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.9, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–138Hz)", "vrr_min_hz": 48, "vrr_max_hz": 138, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED (42\" 106 PPI)", "text_fringing": "Moderado (~106 PPI)", "text_clarity_score": 7.1,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 89, "build_quality_score": 8.8, "cooling_type": "Dissipador Passivo Grande",
        "qc_notes": "Traz som DTS 2x 10W raro em monitores, porém painel 42\" tem ABL maior em planilhas cheias.",
        "burn_in_risk": "Moderado (WOLED 42\")", "burn_in_risk_score": 71,
        "burn_in_history": "Proteções Pixel Orbiting Philips + garantia Evnia OLED.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Orbiting", "Pixel Refresh", "Logo Dimming"],
        "power_sdr_w": 55, "power_hdr_max_w": 130, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 10W DTS Sound", "speaker_quality_score": 7.8, "audio_notes": "Um dos melhores sons integrados em monitores desktop.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 90, "usb_hub_ports": 4,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 17.5, "smart_os": "Não",
        "extra_features": ["42\" 4K OLED", "Ambiglow RGB", "Som 2x 10W DTS", "USB-C 90W PD", "KVM"],
        "reviews": [
            {"source": "RTINGS / TFTCentral", "status": "Publicado", "rating_tier": "42\" Desktop OLED Completo", "summary": "Excelente alternativa à TV C-series 42\" com DisplayPort, USB-C 90W, KVM e som 20W.", "url": _rtings_search_url("Philips 42M2N8900")},
        ],
    },
    "45GS95QE": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 44.5, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "800R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "mla_woled", "is_tandem": False,
        "panel_tech_label": "MLA+ WOLED 45\" 240Hz", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 275, "sdr_min_nits": 18, "hdr_peak_nits": 1300, "hdr_10_nits": 600, "hdr_100_nits": 265,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.8, "delta_e_max": 3.6, "srgb_clamp_mode": True,
        "calibration_notes": "Versão MLA+ mais brilhante do 45GR95QE; focado 100% em jogos/simuladores de corrida/voo (baixa PPI p/ texto).",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 7.9,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Opcional",
        "subpixel_layout": "RWBG WOLED (~84 PPI)", "text_fringing": "Forte em 45\" 1440p (~84 PPI)", "text_clarity_score": 4.9,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.1, "viewing_angle_notes": "Curvo 800R agressivo.",
        "panel_quality_score": 89, "build_quality_score": 8.9, "cooling_type": "Passivo + OLED Care",
        "qc_notes": "Incrível para jogos imersivos/sim-racing, mas ~84 PPI deixa texto bem pixelado para trabalho.",
        "burn_in_risk": "Moderado (MLA+ WOLED)", "burn_in_risk_score": 71,
        "burn_in_history": "Melhorou brilho e eficiência em relação ao 45GR95QE.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move"],
        "power_sdr_w": 55, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 10.9, "smart_os": "Não",
        "extra_features": ["Curvo 800R Imersivo", "MLA+ WOLED", "240Hz 0.03ms", "HDMI 2.1"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Top Sim-Racing 240Hz", "summary": "Imersão e movimento 240Hz espetaculares; baixa PPI (~84) prejudica produtividade/texto.", "url": "https://www.rtings.com/monitor/reviews/lg/45gs95qe-b"},
        ],
    },
    "45GR95QE": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 44.5, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "800R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "WOLED 45\" 240Hz (1ª Ger.)", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 185, "sdr_min_nits": 18, "hdr_peak_nits": 950, "hdr_10_nits": 420, "hdr_100_nits": 170,
        "hdr_cert": "HDR10 (Baixo brilho SDR)", "abl_aggressiveness": "Moderado-Alto",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 2.0, "delta_e_max": 4.0, "srgb_clamp_mode": True,
        "calibration_notes": "Geração anterior ao 45GS95QE (bem menos brilho SDR: ~185 nits vs 275 nits) e ~84 PPI.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.0, "input_lag_60hz_ms": 8.2,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED (~84 PPI)", "text_fringing": "Forte (~84 PPI)", "text_clarity_score": 4.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.0, "viewing_angle_notes": "800R intenso.",
        "panel_quality_score": 84, "build_quality_score": 8.7, "cooling_type": "Ativo + OLED Care",
        "qc_notes": "Prefira o 45GS95QE (mais brilho) ou 45GX950A (5K2K) se os preços forem próximos.",
        "burn_in_risk": "Moderado (WOLED 1ª Ger.)", "burn_in_risk_score": 66,
        "burn_in_history": "Mesma família WOLED inicial (atenção a uso estático; menor headroom SDR).",
        "warranty_years": 2, "burn_in_warranty_years": 1,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move"],
        "power_sdr_w": 50, "power_hdr_max_w": 98, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 10.9, "smart_os": "Não",
        "extra_features": ["Curvo 800R", "240Hz OLED", "Controle Remoto LG"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "1ª Ger. Ultrawide OLED", "summary": "Imersão ótima em jogos escuros, porém brilho SDR modesto (~185 nits) e baixa clareza de texto.", "url": "https://www.rtings.com/monitor/reviews/lg/45gr95qe-b"},
        ],
    },
    "G93SD": {
        "brand": "Samsung", "line": "Odyssey OLED G9",
        "screen_inches": 49.0, "resolution_w": 5120, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "32:9", "curvature": "1800R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED Super Ultrawide 32:9", "coating": "Glare Free Matte / Semi",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 450, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.5, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "Equivale a dois monitores 27\" 1440p lado a lado sem borda central.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.0, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Sim em 5120x1440 240Hz",
        "subpixel_layout": "Triangular QD-OLED (~109 PPI)", "text_fringing": "Moderado (~109 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.4, "viewing_angle_notes": "Ótima imersão panorâmica 32:9.",
        "panel_quality_score": 92, "build_quality_score": 8.9, "cooling_type": "Safeguard Passivo",
        "qc_notes": "Substitui setup dual-monitor QHD com 0.03ms.",
        "burn_in_risk": "Baixo-Moderado (Samsung Safeguard)", "burn_in_risk_score": 76,
        "burn_in_history": "Proteções Safeguard + cuidado extra se dividir tela fixa em PbP.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Thermal Modulation", "Logo Detection", "Pixel Refresh"],
        "power_sdr_w": 68, "power_hdr_max_w": 145, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.5, "audio_notes": "Som estéreo básico.",
        "hdmi_ports": "1x HDMI 2.1 + 1x Micro HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 3,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 12.6, "smart_os": "Não",
        "extra_features": ["49\" Super Ultrawide 32:9", "240Hz QD-OLED", "PiP/PbP Dual PC", "Som 10W"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Referência 32:9 OLED", "summary": "Movimento 240Hz ultrarrápido e contraste QD-OLED em escala gigante 49\"; sem Smart OS (vantagem para PC).", "url": "https://www.rtings.com/monitor/reviews/samsung/odyssey-oled-g9-g95sc"},
        ],
    },
    "AG276QZD2": {
        "brand": "AOC", "line": "AGON Pro",
        "screen_inches": 26.7, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED 240Hz (AGON Pro)", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 460, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.7, "srgb_clamp_mode": True,
        "calibration_notes": "Upgrade do AG276QZD (WOLED) para painel QD-OLED mais vibrante e sem grão matte.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "Triangular QD-OLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz forte",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos.",
        "panel_quality_score": 91, "build_quality_score": 8.6, "cooling_type": "Heatsink Passivo",
        "qc_notes": "Traz som estéreo 2x5W integrado + garantia Agon OLED.",
        "burn_in_risk": "Baixo-Moderado (OLED Care 3a)", "burn_in_risk_score": 76,
        "burn_in_history": "Proteções Agon OLED Care com garantia de 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Orbiting", "Pixel Refresh", "Logo Extraction"],
        "power_sdr_w": 36, "power_hdr_max_w": 82, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.0, "audio_notes": "Caixas básicas integradas + P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "2x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.7, "smart_os": "Não",
        "extra_features": ["QD-OLED 240Hz", "2x DP 1.4", "Som 2x 5W", "LightFX RGB", "Garantia 3a OLED"],
        "reviews": [
            {"source": "Monitors Unboxed / AOC", "status": "Publicado", "rating_tier": "Ótimo QD-OLED 240Hz", "summary": "Troca do WOLED anterior pelo QD-OLED trouxe cores superiores e precisão excelente.", "url": _rtings_search_url("AG276QZD2")},
        ],
    },
    "LG34G600A": {
        "brand": "LG", "line": "UltraGear",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1800R", "refresh_hz": 160, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va", "is_miniled": False,
        "panel_tech_label": "VA Ultrawide 160Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 35, "hdr_peak_nits": 320, "hdr_10_nits": 320, "hdr_100_nits": 300,
        "hdr_cert": "HDR10 Básico", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3000:1", "contrast_ratio_num": 3000,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 90.0, "gamut_adobe_rgb_pct": 80.0, "gamut_rec2020_pct": 62.0,
        "color_depth_bits": "8-bit + FRC", "factory_calibrated": True, "delta_e_srgb_avg": 2.3, "delta_e_max": 4.4, "srgb_clamp_mode": True,
        "calibration_notes": "Ultrawide 34\" WQHD 160Hz bom para trabalho + sim-racing/jogos casuais com contraste ~3000:1.",
        "motion_clarity_score": 7.0, "overshoot_level": "Moderado (VA black smearing em tons escuros)", "input_lag_native_ms": 4.5, "input_lag_60hz_ms": 9.2,
        "vrr_support": True, "vrr_formats": "FreeSync Premium (48–160Hz)", "vrr_min_hz": 48, "vrr_max_hz": 160, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado (VA)", "bfi_strobing": "1ms MBR", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~110 PPI)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.3, "viewing_angle_notes": "Curvatura auxilia visão frontal.",
        "panel_quality_score": 80, "build_quality_score": 8.2, "cooling_type": "Convencional",
        "qc_notes": "Bom equilíbrio para produtividade 21:9 + games em ~R$ 2.000.",
        "burn_in_risk": "Nulo (LCD VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 36, "power_hdr_max_w": 52, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W MaxxAudio", "speaker_quality_score": 5.5, "audio_notes": "Som integrado utilizável para reuniões/YouTube.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 7.6, "smart_os": "Não",
        "extra_features": ["21:9 34\" 160Hz", "Som 2x 5W MaxxAudio", "Ajuste de Altura", "PbP/PiP"],
        "reviews": [
            {"source": "LG / Zoom BR", "status": "Ficha Oficial BR", "rating_tier": "Ultrawide 160Hz Custo-Benefício", "summary": "Entregador sólido de 34\" 3440x1440 160Hz com som integrado MaxxAudio e ajuste de altura.", "url": _rtings_search_url("LG 34G600A")},
        ],
    },
    "LS32CG552": {
        "brand": "Samsung", "line": "Odyssey G5",
        "screen_inches": 31.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "1000R", "refresh_hz": 165, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va", "is_miniled": False,
        "panel_tech_label": "VA Curvo 1000R 165Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 300, "sdr_min_nits": 38, "hdr_peak_nits": 300, "hdr_10_nits": 300, "hdr_100_nits": 290,
        "hdr_cert": "HDR10 (Sem dimming local)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~2800:1", "contrast_ratio_num": 2800,
        "gamut_srgb_pct": 98.0, "gamut_dci_p3_pct": 85.0, "gamut_adobe_rgb_pct": 78.0, "gamut_rec2020_pct": 60.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.9, "delta_e_max": 5.5, "srgb_clamp_mode": False,
        "calibration_notes": "Frequentemente aparece em promoções abaixo de R$ 1.000; ótimo contraste para jogos casuais, mas tem black smearing notável.",
        "motion_clarity_score": 6.3, "overshoot_level": "Alto em preto (VA black smearing perceptível)", "input_lag_native_ms": 4.9, "input_lag_60hz_ms": 9.8,
        "vrr_support": True, "vrr_formats": "FreeSync (48–165Hz)", "vrr_min_hz": 48, "vrr_max_hz": 165, "lfc_support": True,
        "vrr_flicker": "Moderado (VA)", "bfi_strobing": "MBR", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~93 PPI)", "text_clarity_score": 7.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 5.9, "viewing_angle_notes": "Curva acentuada 1000R.",
        "panel_quality_score": 75, "build_quality_score": 7.6, "cooling_type": "Convencional",
        "qc_notes": "Ótima imersão 32\" QHD barata em promoção; se joga FPS escuro competitivo prefira Fast IPS ou Fast VA.",
        "burn_in_risk": "Nulo (LCD VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 34, "power_hdr_max_w": 48, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.2", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "75x75 mm", "weight_kg": 5.6, "smart_os": "Não",
        "extra_features": ["Curvo 1000R", "31.5\" QHD 165Hz", "FreeSync"],
        "reviews": [
            {"source": "RTINGS (Odyssey G5)", "status": "Publicado", "rating_tier": "Custo-Benefício 32\" Curvo", "summary": "Bom contraste nativo para filmes e RPGs, mas resposta escura VA lenta em jogos rápidos.", "url": _rtings_search_url("Samsung Odyssey G5 32")},
        ],
    },
    "LG32UR500": {
        "brand": "LG", "line": "UHD 4K",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 60, "response_gtg_ms": 4.0,
        "panel_family": "LCD", "panel_subtype": "va", "is_miniled": False,
        "panel_tech_label": "VA 4K 60Hz (90% DCI-P3)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 35, "hdr_peak_nits": 280, "hdr_10_nits": 270, "hdr_100_nits": 250,
        "hdr_cert": "HDR10 Básico", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3000:1", "contrast_ratio_num": 3000,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 90.0, "gamut_adobe_rgb_pct": 81.0, "gamut_rec2020_pct": 62.0,
        "color_depth_bits": "10-bit (8-bit + FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 2.2, "delta_e_max": 4.3, "srgb_clamp_mode": True,
        "calibration_notes": "Entrada 4K de 32\" com ótimo contraste VA e som estéreo 10W MaxxAudio.",
        "motion_clarity_score": 5.5, "overshoot_level": "Moderado (60Hz)", "input_lag_native_ms": 9.8, "input_lag_60hz_ms": 9.8,
        "vrr_support": True, "vrr_formats": "FreeSync (48–60Hz)", "vrr_min_hz": 48, "vrr_max_hz": 60, "lfc_support": False,
        "vrr_flicker": "Mínimo", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Zero (~140 PPI 4K)", "text_clarity_score": 9.3,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.4, "viewing_angle_notes": "Painel VA perde saturação se visto muito de lado.",
        "panel_quality_score": 79, "build_quality_score": 7.8, "cooling_type": "Convencional",
        "qc_notes": "Campeão de entrada 4K 32\" (~R$ 1.550) para produtividade/vídeo (60Hz apenas).",
        "burn_in_risk": "Nulo (LCD VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 36, "power_hdr_max_w": 55, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W MaxxAudio", "speaker_quality_score": 5.5, "audio_notes": "Som integrado competente para chamadas/filmes.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 6.0, "smart_os": "Não",
        "extra_features": ["4K 31.5\" Acessível", "Som 2x 5W MaxxAudio", "90% DCI-P3", "PiP/PbP"],
        "reviews": [
            {"source": "RTINGS (32UR500/32UL500)", "status": "Publicado", "rating_tier": "Entrada 4K 32\" Produtividade", "summary": "Alto contraste nativo e ótima densidade 140 PPI pelo preço; limitado a 60Hz e sem ajuste de altura.", "url": _rtings_search_url("LG 32UR500")},
        ],
    },
    "LG24MS500": {
        "brand": "LG", "line": "MyView / Office",
        "screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 100, "response_gtg_ms": 5.0,
        "panel_family": "LCD", "panel_subtype": "ips", "is_miniled": False,
        "panel_tech_label": "IPS 100Hz (Office/Casual)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 38, "hdr_peak_nits": 250, "hdr_10_nits": 250, "hdr_100_nits": 250,
        "hdr_cert": "Sem HDR", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1000:1", "contrast_ratio_num": 1000,
        "gamut_srgb_pct": 95.0, "gamut_dci_p3_pct": 72.0, "gamut_adobe_rgb_pct": 70.0, "gamut_rec2020_pct": 52.0,
        "color_depth_bits": "8-bit (6-bit+FRC)", "factory_calibrated": False, "delta_e_srgb_avg": 2.9, "delta_e_max": 5.8, "srgb_clamp_mode": False,
        "calibration_notes": "IPS 24\" 100Hz barato (~R$ 530) que substitui monitores 60-75Hz de escritório.",
        "motion_clarity_score": 6.6, "overshoot_level": "Baixo", "input_lag_native_ms": 6.8, "input_lag_60hz_ms": 9.8,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync via HDMI (48–100Hz)", "vrr_min_hz": 48, "vrr_max_hz": 100, "lfc_support": False,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~93 PPI)", "text_clarity_score": 8.0,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.1, "viewing_angle_notes": "Ângulos amplos IPS.",
        "panel_quality_score": 74, "build_quality_score": 7.2, "cooling_type": "Convencional",
        "qc_notes": "Atenção: possui apenas entradas HDMI (sem DisplayPort), bom para escritório e secundário.",
        "burn_in_risk": "Nulo (LCD IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 18, "power_hdr_max_w": 22, "power_standby_w": 0.3,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 1.4", "dp_ports": "Não possui", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 3.0, "smart_os": "Não",
        "extra_features": ["IPS 100Hz Custo-Benefício", "Baixo Consumo (18W)", "Modo Leitura"],
        "reviews": [
            {"source": "LG / Zoom BR", "status": "Ficha Oficial BR", "rating_tier": "Entrada 100Hz IPS", "summary": "Excelente monitor secundário ou de home office 100Hz na faixa de R$ 530.", "url": _displayspec_search_url("LG 24MS500")},
        ],
    },
    "ASUSTUF34WQHD": {
        "brand": "ASUS", "line": "TUF Gaming",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1500R", "refresh_hz": 250, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_va", "is_miniled": False,
        "panel_tech_label": "Fast VA 250Hz Ultrawide", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 40, "hdr_peak_nits": 420, "hdr_10_nits": 400, "hdr_100_nits": 380,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3500:1", "contrast_ratio_num": 3500,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 95.0, "gamut_adobe_rgb_pct": 87.0, "gamut_rec2020_pct": 68.0,
        "color_depth_bits": "8-bit + FRC", "factory_calibrated": True, "delta_e_srgb_avg": 2.0, "delta_e_max": 4.0, "srgb_clamp_mode": True,
        "calibration_notes": "Fast VA ultrawide 250Hz com ELMB Sync e 95% DCI-P3.",
        "motion_clarity_score": 8.0, "overshoot_level": "Moderado (Fast VA bem mais limpo que VA comum)", "input_lag_native_ms": 3.4, "input_lag_60hz_ms": 8.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + ELMB Sync (48–250Hz)", "vrr_min_hz": 48, "vrr_max_hz": 250, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado (VA)", "bfi_strobing": "ELMB Sync", "dsc_required": "Opcional",
        "subpixel_layout": "RGB Stripe (Fast VA)", "text_fringing": "Nenhum (~110 PPI)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.4, "viewing_angle_notes": "Melhor visto de frente.",
        "panel_quality_score": 84, "build_quality_score": 8.5, "cooling_type": "Convencional",
        "qc_notes": "250Hz + contraste ~3500:1 + ELMB Sync sem risco de burn-in.",
        "burn_in_risk": "Nulo (LCD Fast VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 38, "power_hdr_max_w": 58, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.5, "audio_notes": "Som básico integrado.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "2x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.8, "smart_os": "Não",
        "extra_features": ["250Hz Fast VA 21:9", "ELMB Sync", "HDMI 2.1", "95% DCI-P3", "Zero Burn-In"],
        "reviews": [
            {"source": "ASUS TUF", "status": "Ficha Oficial", "rating_tier": "Fast VA 250Hz Ultrawide", "summary": "Alto contraste nativo com resposta Fast VA e ELMB Sync até 250Hz.", "url": _rtings_search_url("VG34WQML5A")},
        ],
    },
    "HUSKY_OLED": {
        "brand": "Husky", "line": "Husky Boreal OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "OLED 240Hz (WOLED)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 20, "hdr_peak_nits": 800, "hdr_10_nits": 420, "hdr_100_nits": 210,
        "hdr_cert": "HDR10 / 10-bit", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 88.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit (1.07B cores)", "factory_calibrated": False, "delta_e_srgb_avg": 2.2, "delta_e_max": 4.5, "srgb_clamp_mode": True,
        "calibration_notes": "Painel OLED 240Hz QHD white-label vendido no BR a preço bem menor que rivais de marca premium.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.2, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "Adaptive-Sync (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 6.7,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.2, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 85, "build_quality_score": 7.8, "cooling_type": "Dissipador Passivo",
        "qc_notes": "Atenção aos termos de garantia de burn-in (1 ano padrão KaBuM/Husky vs 3 anos em Alienware/MSI/Gigabyte).",
        "burn_in_risk": "Moderado (Garantia menor de 1 ano)", "burn_in_risk_score": 66,
        "burn_in_history": "Usa célula OLED 240Hz legítima, porém garantia nacional costuma ser de 12 meses.",
        "warranty_years": 1, "burn_in_warranty_years": 1,
        "burn_in_protections": ["Pixel Refresh", "Screen Saver"],
        "power_sdr_w": 36, "power_hdr_max_w": 75, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "2x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.0, "smart_os": "Não",
        "extra_features": ["OLED 240Hz Acessível BR", "2x HDMI 2.1 + 2x DP", "Ajuste Completo", "RGB Traseiro"],
        "reviews": [
            {"source": "KaBuM! / CanalTech", "status": "Ficha Oficial BR", "rating_tier": "OLED 240Hz Entrada BR", "summary": "Traz painel OLED 240Hz 0.03ms para faixa próxima de R$ 4.000-4.400 no Brasil.", "url": _rtings_search_url("OLED 27 QHD 240Hz")},
        ],
    },
    "LC34G55T": {
        "brand": "Samsung", "line": "Odyssey G5 Ultrawide",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1000R", "refresh_hz": 165, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va", "is_miniled": False,
        "panel_tech_label": "VA Curvo 1000R 165Hz Ultrawide", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 35, "hdr_peak_nits": 280, "hdr_10_nits": 270, "hdr_100_nits": 250,
        "hdr_cert": "HDR10 Básico", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~2500–3000:1", "contrast_ratio_num": 2800,
        "gamut_srgb_pct": 98.0, "gamut_dci_p3_pct": 85.0, "gamut_adobe_rgb_pct": 78.0, "gamut_rec2020_pct": 60.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.9, "delta_e_max": 5.5, "srgb_clamp_mode": False,
        "calibration_notes": "Modelo VA curvo 1000R (NÃO é OLED apesar de eventuais erros em títulos de marketplace).",
        "motion_clarity_score": 6.4, "overshoot_level": "Alto (VA black smearing em cenas escuras)", "input_lag_native_ms": 4.9, "input_lag_60hz_ms": 9.8,
        "vrr_support": True, "vrr_formats": "FreeSync Premium (48–165Hz)", "vrr_min_hz": 48, "vrr_max_hz": 165, "lfc_support": True,
        "vrr_flicker": "Moderado (VA)", "bfi_strobing": "MBR", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~110 PPI)", "text_clarity_score": 8.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 5.9, "viewing_angle_notes": "Curva 1000R agressiva.",
        "panel_quality_score": 75, "build_quality_score": 7.6, "cooling_type": "Convencional",
        "qc_notes": "Ultrawide VA acessível, mas tem black smearing visível em FPS rápido escuro.",
        "burn_in_risk": "Nulo (LCD VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 42, "power_hdr_max_w": 55, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "1x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "75x75 mm", "weight_kg": 5.6, "smart_os": "Não",
        "extra_features": ["Ultrawide 34\" Curvo 1000R", "165Hz FreeSync Premium"],
        "reviews": [
            {"source": "RTINGS / Samsung", "status": "Publicado", "rating_tier": "Ultrawide VA Curvo 1000R", "summary": "Imersão 34\" 1000R acessível com bom contraste VA, mas tempo de resposta escuro lento.", "url": "https://www.rtings.com/monitor/reviews/samsung/odyssey-g5-c34g55t"},
        ],
    },
    "PG27QFT1B": {
        "brand": "ASRock", "line": "Phantom Gaming",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips", "is_miniled": False,
        "panel_tech_label": "IPS 180Hz (DisplayHDR 400)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 42, "hdr_peak_nits": 420, "hdr_10_nits": 400, "hdr_100_nits": 380,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1000:1", "contrast_ratio_num": 1000,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 90.0, "gamut_adobe_rgb_pct": 82.0, "gamut_rec2020_pct": 64.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.3, "delta_e_max": 4.4, "srgb_clamp_mode": True,
        "calibration_notes": "IPS 27\" QHD 180Hz popular no Brasil pelo ótimo equilíbrio QHD + 180Hz; base simples com inclinação apenas.",
        "motion_clarity_score": 8.0, "overshoot_level": "Baixo", "input_lag_native_ms": 4.2, "input_lag_60hz_ms": 8.8,
        "vrr_support": True, "vrr_formats": "AMD FreeSync Premium (48–180Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 81, "build_quality_score": 7.6, "cooling_type": "Convencional",
        "qc_notes": "Sem ajuste de altura na base (usa VESA 100x100 para braço articulado); mesma célula QHD 180Hz IPS do PG27QFT2A.",
        "burn_in_risk": "Nulo (LCD IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 28, "power_hdr_max_w": 45, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.0, "audio_notes": "Alto-falantes básicos integrados + P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 4.9, "smart_os": "Não",
        "extra_features": ["QHD 180Hz IPS", "DisplayHDR 400", "FreeSync Premium", "Som 2x 2W"],
        "reviews": [
            {"source": "ASRock Oficial", "status": "Ficha Oficial", "rating_tier": "Custo-Benefício QHD 180Hz", "summary": "Painel IPS QHD 180Hz com DisplayHDR 400, FreeSync Premium e 2x HDMI 2.0 + DP 1.4.", "url": _displayspec_search_url("ASRock PG27QFT1B")},
        ],
    },
    "PG27QFT2A": {
        "brand": "ASRock", "line": "Phantom Gaming",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips", "is_miniled": False,
        "panel_tech_label": "IPS 180Hz (Antena Wi-Fi)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 42, "hdr_peak_nits": 420, "hdr_10_nits": 400, "hdr_100_nits": 380,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1000:1", "contrast_ratio_num": 1000,
        "gamut_srgb_pct": 99.0, "gamut_dci_p3_pct": 90.0, "gamut_adobe_rgb_pct": 82.0, "gamut_rec2020_pct": 64.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.2, "delta_e_max": 4.2, "srgb_clamp_mode": True,
        "calibration_notes": "Versão completa do PG27QFT1B: adiciona base ergonômica completa (altura/pivô/giro) e antena Wi-Fi integrada na base.",
        "motion_clarity_score": 8.0, "overshoot_level": "Baixo", "input_lag_native_ms": 4.2, "input_lag_60hz_ms": 8.8,
        "vrr_support": True, "vrr_formats": "AMD FreeSync Premium (48–180Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 82, "build_quality_score": 8.2, "cooling_type": "Convencional",
        "qc_notes": "Diferencial exclusivo da base com antena Wi-Fi integrada (RP-SMA) além do ajuste ergonômico completo.",
        "burn_in_risk": "Nulo (LCD IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 28, "power_hdr_max_w": 45, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.0, "audio_notes": "Alto-falantes básicos 2x 2W + P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["Antena Wi-Fi na Base", "QHD 180Hz IPS", "DisplayHDR 400", "Ergonomia Completa"],
        "reviews": [
            {"source": "ASRock / TechPowerUp", "status": "Ficha Oficial", "rating_tier": "QHD 180Hz Ergonomia + Wi-Fi", "summary": "IPS QHD 180Hz com DisplayHDR 400, suporte completo e antena Wi-Fi embutida na haste.", "url": _displayspec_search_url("ASRock PG27QFT2A")},
        ],
    },
    "PG27Q15R2A": {
        "brand": "ASRock", "line": "Phantom Gaming",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "1500R", "refresh_hz": 165, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "va", "is_miniled": False,
        "panel_tech_label": "VA Curvo 1500R QHD 165Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 38, "hdr_peak_nits": 420, "hdr_10_nits": 400, "hdr_100_nits": 370,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~3500–4000:1", "contrast_ratio_num": 3800,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 85.0, "gamut_adobe_rgb_pct": 78.0, "gamut_rec2020_pct": 60.0,
        "color_depth_bits": "8-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.4, "delta_e_max": 4.8, "srgb_clamp_mode": True,
        "calibration_notes": "Versão VA curva 1500R QHD 165Hz com alto contraste nativo e antena Wi-Fi integrada.",
        "motion_clarity_score": 6.6, "overshoot_level": "Moderado (VA)", "input_lag_native_ms": 4.9, "input_lag_60hz_ms": 9.5,
        "vrr_support": True, "vrr_formats": "AMD FreeSync Premium (48–165Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 165, "lfc_support": True,
        "vrr_flicker": "Leve-Moderado (VA)", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (VA)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.2,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 6.2, "viewing_angle_notes": "Curva 1500R compensa o ângulo estreito VA.",
        "panel_quality_score": 78, "build_quality_score": 8.0, "cooling_type": "Convencional",
        "qc_notes": "Bom contraste para quarto escuro, mas VA tem black smearing perceptível vs PG27QFT1B IPS.",
        "burn_in_risk": "Nulo (LCD VA)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 29, "power_hdr_max_w": 46, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.0, "audio_notes": "Som básico 2x 2W + P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.0, "smart_os": "Não",
        "extra_features": ["VA Curvo 1500R", "Antena Wi-Fi na Base", "QHD 165Hz", "DisplayHDR 400"],
        "reviews": [
            {"source": "ASRock Oficial", "status": "Ficha Oficial", "rating_tier": "VA Curvo QHD Acessível", "summary": "Alto contraste VA ~4000:1 curvo 1500R com HDR400 e antena Wi-Fi integrada.", "url": _displayspec_search_url("ASRock PG27Q15R2A")},
        ],
    },
    "PG27FFX1B": {
        "brand": "ASRock", "line": "Phantom Gaming",
        "screen_inches": 27.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 520, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "fast_ips", "is_miniled": False,
        "panel_tech_label": "Fast IPS 520Hz (eSports)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 400, "sdr_min_nits": 40, "hdr_peak_nits": 420, "hdr_10_nits": 400, "hdr_100_nits": 380,
        "hdr_cert": "VESA DisplayHDR 400", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1000:1", "contrast_ratio_num": 1000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 94.0, "gamut_adobe_rgb_pct": 84.0, "gamut_rec2020_pct": 66.0,
        "color_depth_bits": "8-bit + FRC", "factory_calibrated": True, "delta_e_srgb_avg": 2.0, "delta_e_max": 4.0, "srgb_clamp_mode": True,
        "calibration_notes": "Painel IPS ultrarrápido de 520Hz focado em FPS competitivo com 94% P3 e HDMI 2.1.",
        "motion_clarity_score": 9.1, "overshoot_level": "Baixo", "input_lag_native_ms": 1.8, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + Adaptive-Sync (48–520Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 520, "lfc_support": True,
        "vrr_flicker": "Nenhum", "bfi_strobing": "Sim (MPRT)", "dsc_required": "DSC em DP 1.4 para 520Hz",
        "subpixel_layout": "RGB Stripe (Fast IPS)", "text_fringing": "Nenhum (~82 PPI FHD 27\")", "text_clarity_score": 7.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Ângulos IPS amplos.",
        "panel_quality_score": 84, "build_quality_score": 7.8, "cooling_type": "Convencional",
        "qc_notes": "520Hz em IPS 27\" sem risco de burn-in, embora OLEDs 480-500Hz entreguem resposta pixel-a-pixel mais nítida.",
        "burn_in_risk": "Nulo (LCD Fast IPS)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 3, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 32, "power_hdr_max_w": 52, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 2W", "speaker_quality_score": 3.0, "audio_notes": "Som básico integrado + P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": False, "has_pivot": False, "has_swivel": False,
        "vesa_mount": "100x100 mm", "weight_kg": 5.2, "smart_os": "Não",
        "extra_features": ["520Hz Fast IPS", "DisplayHDR 400", "2x HDMI 2.1", "Zero Burn-In"],
        "reviews": [
            {"source": "ASRock / DisplaySpecs", "status": "Ficha Oficial", "rating_tier": "eSports 520Hz IPS", "summary": "520Hz FHD Fast IPS com 2x HDMI 2.1, FreeSync Premium e HDR400.", "url": _displayspec_search_url("ASRock PG27FFX1B")},
        ],
    },
    "PGO27QFS": {
        "brand": "ASRock", "line": "Phantom Gaming OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "WOLED 240Hz", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 275, "sdr_min_nits": 20, "hdr_peak_nits": 1000, "hdr_10_nits": 500, "hdr_100_nits": 265,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Monitor WOLED 240Hz QHD da ASRock com USB-C, som 2x 5W e base com ajuste completo.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.9,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~111 PPI)", "text_clarity_score": 7.0,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 89, "build_quality_score": 8.4, "cooling_type": "Heatsink Passivo + OLED Care",
        "qc_notes": "Um dos OLEDs 240Hz com melhor preço recorrente no BR via Terabyte.",
        "burn_in_risk": "Baixo-Moderado (WOLED + OLED Care 3a)", "burn_in_risk_score": 75,
        "burn_in_history": "Painel LG Display WOLED 240Hz 0.03ms com rotinas Pixel Care.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Shift", "Pixel Cleaning", "Logo Dimming"],
        "power_sdr_w": 36, "power_hdr_max_w": 80, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.0, "audio_notes": "Alto-falantes 2x 5W integrados + P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.4, "smart_os": "Não",
        "extra_features": ["WOLED 240Hz 0.03ms", "True Black 400", "2x HDMI 2.1", "Som 2x 5W", "Antena Wi-Fi"],
        "reviews": [
            {"source": "ASRock / DisplaySpecs", "status": "Ficha Oficial", "rating_tier": "WOLED 240Hz Custo-Benefício", "summary": "27\" QHD WOLED 240Hz 0.03ms com True Black 400, HDMI 2.1 e base completa.", "url": _rtings_search_url("ASRock PGO27QFS")},
        ],
    },
    "PGO32UFS": {
        "brand": "ASRock", "line": "Phantom Gaming OLED",
        "screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "dual_mode": "4K 240Hz / FHD 480Hz", "dual_mode_hz": 480,
        "response_gtg_ms": 0.03, "panel_family": "OLED", "panel_subtype": "mla_woled", "is_tandem": False,
        "panel_tech_label": "MLA+ WOLED Dual-Mode (4K/480Hz)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 275, "sdr_min_nits": 20, "hdr_peak_nits": 1300, "hdr_10_nits": 600, "hdr_100_nits": 275,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.5, "delta_e_max": 3.2, "srgb_clamp_mode": True,
        "calibration_notes": "Dual-mode WOLED 32\" 4K 240Hz / FHD 480Hz com USB-C 65W PD, KVM e antena Wi-Fi.",
        "motion_clarity_score": 9.9, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.6, "input_lag_60hz_ms": 7.5,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Opcional em DP 1.4 / HDMI 2.1",
        "subpixel_layout": "RGWB WOLED (4K 140 PPI)", "text_fringing": "Mínimo (~140 PPI 4K)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 92, "build_quality_score": 8.7, "cooling_type": "Heatsink Passivo + OLED Care",
        "qc_notes": "Mesma célula Dual-Mode LG do 32GX850A/32GS95UE com KVM + USB-C 65W PD.",
        "burn_in_risk": "Baixo-Moderado (WOLED 3a)", "burn_in_risk_score": 76,
        "burn_in_history": "Painel LG MLA+ WOLED com proteções térmicas e garantia ASRock.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Pixel Shift", "Pixel Cleaning", "Logo Dimming"],
        "power_sdr_w": 46, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.0, "audio_notes": "Som estéreo 2x 5W integrado + P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 65, "usb_hub_ports": 2,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.3, "smart_os": "Não",
        "extra_features": ["Dual-Mode 4K 240Hz / 480Hz", "USB-C 65W PD", "KVM Integrado", "True Black 400", "Antena Wi-Fi"],
        "reviews": [
            {"source": "ASRock / DisplaySpecs", "status": "Ficha Oficial", "rating_tier": "Dual-Mode 4K OLED Completo", "summary": "WOLED 32\" Dual-Mode 4K 240Hz / FHD 480Hz com KVM, USB-C 65W e True Black 400.", "url": _rtings_search_url("ASRock PGO32UFS")},
        ],
    },
    "CEPHEUS_P1_OLED": {
        "brand": "Pichau", "line": "Cepheus OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.1,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "OLED 240Hz (Pichau Cepheus)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 200, "sdr_min_nits": 18, "hdr_peak_nits": 400, "hdr_10_nits": 380, "hdr_100_nits": 195,
        "hdr_cert": "HDR10 / OLED", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 99.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.8, "delta_e_max": 3.5, "srgb_clamp_mode": True,
        "calibration_notes": "Monitor OLED white-label nacional da linha Pichau Cepheus (PG-CFVP1OLED-BL01) com 99% DCI-P3 e ΔE < 2.",
        "motion_clarity_score": 9.7, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.4, "input_lag_60hz_ms": 8.2,
        "vrr_support": True, "vrr_formats": "FreeSync (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~111 PPI)", "text_clarity_score": 6.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.2, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 84, "build_quality_score": 7.8, "cooling_type": "Dissipador Passivo",
        "qc_notes": "Cheque cobertura de burn-in na garantia nacional Pichau (padrão 12 meses vs 36 meses em marcas globais).",
        "burn_in_risk": "Moderado (Garantia padrão 1 ano)", "burn_in_risk_score": 66,
        "burn_in_history": "Primeiro OLED marca própria Pichau Gaming (27\" QHD 240Hz).",
        "warranty_years": 1, "burn_in_warranty_years": 1,
        "burn_in_protections": ["Pixel Refresh", "Screen Saver"],
        "power_sdr_w": 36, "power_hdr_max_w": 75, "power_standby_w": 0.5,
        "has_speakers": True, "speaker_watts": "2x 5W", "speaker_quality_score": 5.0, "audio_notes": "Caixas estéreo 2x 5W + saída P2.",
        "hdmi_ports": "2x HDMI 2.0/2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["OLED 240Hz Pichau", "99% DCI-P3 / AdobeRGB", "Som 2x 5W", "Delta E < 2"],
        "reviews": [
            {"source": "Pichau Gaming Oficial", "status": "Ficha Oficial", "rating_tier": "OLED White-Label BR", "summary": "27\" QHD OLED 240Hz 0.1ms com 99% DCI-P3, som 2x 5W e ΔE < 2.", "url": _rtings_search_url("Pichau Cepheus P1 OLED")},
        ],
    },
    "QUANTUM_X_360": {
        "brand": "Pichau", "line": "Quantum X Mini-LED",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 360, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 1152,
        "panel_tech_label": "IPS Mini-LED (1152 zonas 360Hz)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 450, "sdr_min_nits": 40, "hdr_peak_nits": 1000, "hdr_10_nits": 900, "hdr_100_nits": 450,
        "hdr_cert": "HDR1000 (1152 Zonas Mini-LED)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1100:1 / ~20000:1 c/ dimming", "contrast_ratio_num": 18000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.0, "gamut_adobe_rgb_pct": 92.0, "gamut_rec2020_pct": 72.0,
        "color_depth_bits": "10-bit (8-bit + FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 2.0, "delta_e_max": 4.0, "srgb_clamp_mode": True,
        "calibration_notes": "IPS Mini-LED nacional de 1152 zonas e 360Hz QHD sem risco de burn-in.",
        "motion_clarity_score": 8.6, "overshoot_level": "Leve-Moderado", "input_lag_native_ms": 2.8, "input_lag_60hz_ms": 8.2,
        "vrr_support": True, "vrr_formats": "FreeSync + Adaptive-Sync (48–360Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 360, "lfc_support": True,
        "vrr_flicker": "Mínimo", "bfi_strobing": "Não", "dsc_required": "Opcional",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 85, "build_quality_score": 8.0, "cooling_type": "Convencional LCD",
        "qc_notes": "1152 zonas reduzem blooming frente a Mini-LEDs de entrada com zero preocupação com burn-in.",
        "burn_in_risk": "Nulo (LCD Mini-LED)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 42, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.2, "smart_os": "Não",
        "extra_features": ["1152 Zonas Mini-LED", "QHD 360Hz IPS", "HDR1000", "Zero Burn-In"],
        "reviews": [
            {"source": "Pichau / BenchPromos", "status": "Lançamento BR", "rating_tier": "Mini-LED Nacional 360Hz", "summary": "27\" QHD IPS Mini-LED 1152 zonas com 360Hz focado em HDR forte sem burn-in.", "url": _rtings_search_url("Pichau Quantum X 360Hz")},
        ],
    },
    "QUANTUM_X_200": {
        "brand": "Pichau", "line": "Quantum X Mini-LED",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 200, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 1152,
        "panel_tech_label": "IPS Mini-LED (1152 zonas 200Hz)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 450, "sdr_min_nits": 40, "hdr_peak_nits": 1000, "hdr_10_nits": 900, "hdr_100_nits": 450,
        "hdr_cert": "HDR1000 (1152 Zonas Mini-LED)", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1100:1 / ~20000:1 c/ dimming", "contrast_ratio_num": 18000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.0, "gamut_adobe_rgb_pct": 92.0, "gamut_rec2020_pct": 72.0,
        "color_depth_bits": "10-bit (8-bit + FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 2.0, "delta_e_max": 4.0, "srgb_clamp_mode": True,
        "calibration_notes": "Versão 200Hz mais barata do Quantum X mantendo 1152 zonas Mini-LED em painel IPS QHD.",
        "motion_clarity_score": 8.1, "overshoot_level": "Baixo", "input_lag_native_ms": 3.8, "input_lag_60hz_ms": 8.4,
        "vrr_support": True, "vrr_formats": "FreeSync + Adaptive-Sync (48–200Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 200, "lfc_support": True,
        "vrr_flicker": "Mínimo", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 8.0, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 84, "build_quality_score": 8.0, "cooling_type": "Convencional LCD",
        "qc_notes": "Custo-benefício Mini-LED 1152 zonas muito agressivo (~R$ 2.500 no lançamento BR).",
        "burn_in_risk": "Nulo (LCD Mini-LED)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 38, "power_hdr_max_w": 110, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.0, "smart_os": "Não",
        "extra_features": ["1152 Zonas Mini-LED", "QHD 200Hz IPS", "HDR1000", "Zero Burn-In"],
        "reviews": [
            {"source": "Pichau / BenchPromos", "status": "Lançamento BR", "rating_tier": "Mini-LED Nacional Custo-Benefício", "summary": "Mesmas 1152 zonas Mini-LED HDR1000 do Quantum X em versão QHD 200Hz bem mais em conta.", "url": _rtings_search_url("Pichau Quantum X 200Hz")},
        ],
    },
    "SUPERFRAME_CYBER_OLED": {
        "brand": "SuperFrame", "line": "Cyber OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "OLED 240Hz (SuperFrame Cyber)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 20, "hdr_peak_nits": 850, "hdr_10_nits": 440, "hdr_100_nits": 220,
        "hdr_cert": "HDR10 / OLED", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 89.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": False, "delta_e_srgb_avg": 2.1, "delta_e_max": 4.2, "srgb_clamp_mode": True,
        "calibration_notes": "Monitor OLED marca própria da Terabyte (SFCFB-27240-QHD): entrega painel OLED 240Hz 0.03ms em faixa de entrada.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.1, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~111 PPI)", "text_clarity_score": 6.8,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.2, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 85, "build_quality_score": 7.8, "cooling_type": "Dissipador Passivo",
        "qc_notes": "Garantia nacional padrão Terabyte (1 ano vs 3 anos em marcas internacionais); excelente preço em promoções.",
        "burn_in_risk": "Moderado (Garantia menor de 1 ano)", "burn_in_risk_score": 66,
        "burn_in_history": "OLED white-label 27\" QHD 240Hz com célula de alta velocidade 0.03ms.",
        "warranty_years": 1, "burn_in_warranty_years": 1,
        "burn_in_protections": ["Pixel Refresh", "Screen Saver"],
        "power_sdr_w": 36, "power_hdr_max_w": 75, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 6.1, "smart_os": "Não",
        "extra_features": ["OLED 240Hz 0.03ms", "SuperFrame White-Label BR", "RGB Traseiro", "HDMI 2.1"],
        "reviews": [
            {"source": "Terabyte / BenchPromos", "status": "Ficha Oficial BR", "rating_tier": "OLED White-Label Entrada BR", "summary": "27\" QHD OLED 240Hz 0.03ms da linha própria Terabyte (~R$ 3.299–3.899).", "url": _rtings_search_url("OLED 27 QHD 240Hz")},
        ],
    },
    "27GX790B": {
        "brand": "LG", "line": "UltraGear OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 540, "dual_mode": "QHD 540Hz / HD 720Hz", "dual_mode_hz": 720,
        "response_gtg_ms": 0.02, "panel_family": "OLED", "panel_subtype": "tandem_woled", "is_tandem": True,
        "panel_tech_label": "Tandem WOLED Dual-Mode (540/720Hz)", "coating": "Matte Anti-Glare",
        "sdr_peak_nits": 345, "sdr_min_nits": 20, "hdr_peak_nits": 1500, "hdr_10_nits": 790, "hdr_100_nits": 340,
        "hdr_cert": "VESA DisplayHDR True Black 500", "abl_aggressiveness": "Leve-Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.5, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 81.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.4, "delta_e_max": 3.0, "srgb_clamp_mode": True,
        "calibration_notes": "4ª Ger. Primary RGB Tandem WOLED da LG (não confundir com 27GX790A 480Hz MLA+) com Dual-Mode 540Hz QHD / 720Hz HD.",
        "motion_clarity_score": 10.0, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.0, "input_lag_60hz_ms": 7.1,
        "vrr_support": True, "vrr_formats": "FreeSync Premium Pro + G-Sync Compatible (48–540Hz)", "vrr_min_hz": 48, "vrr_max_hz": 540, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "DP 2.1 / HDMI 2.1",
        "subpixel_layout": "RGWB Tandem WOLED (4ª Ger.)", "text_fringing": "Leve-Moderado (~111 PPI)", "text_clarity_score": 7.5,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte Anti-Glare)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 96, "build_quality_score": 9.0, "cooling_type": "Heatsink + LG OLED Care",
        "qc_notes": "Sucessor Tandem do 27GX790A com True Black 500 e Dual-Mode 720Hz.",
        "burn_in_risk": "Baixo (Tandem 4ª Ger.)", "burn_in_risk_score": 83,
        "burn_in_history": "Arquitetura Primary RGB Tandem de 4ª geração suporta 540Hz com maior vida útil e brilho.",
        "warranty_years": 2, "burn_in_warranty_years": 2,
        "burn_in_protections": ["Pixel Cleaning", "Screen Move", "LG OLED Care"],
        "power_sdr_w": 42, "power_hdr_max_w": 92, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2 DTS Headphone:X.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 2.1", "usbc_pd_w": 0, "usb_hub_ports": 2,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.1, "smart_os": "Não",
        "extra_features": ["4ª Ger. Tandem WOLED", "Dual-Mode QHD 540Hz / 720Hz", "True Black 500", "DisplayPort 2.1"],
        "reviews": [
            {"source": "LG / RTINGS Busca", "status": "Lançamento Oficial BR", "rating_tier": "Topo eSports Tandem 540Hz", "summary": "Painel 4ª Ger. Tandem WOLED QHD 540Hz com Dual-Mode HD 720Hz e DisplayHDR True Black 500.", "url": _rtings_search_url("LG 27GX790B")},
        ],
    },
    "XIAOMI_GPRO27QI": {
        "brand": "Xiaomi", "line": "G Pro Mini-LED",
        "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 180, "response_gtg_ms": 1.0,
        "panel_family": "LCD", "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 1152,
        "panel_tech_label": "IPS QD-Mini LED (1152 zonas HDR1000)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 420, "sdr_min_nits": 38, "hdr_peak_nits": 1000, "hdr_10_nits": 920, "hdr_100_nits": 480,
        "hdr_cert": "VESA DisplayHDR 1000", "abl_aggressiveness": "Nenhum",
        "contrast_native": "~1100:1 / ~22000:1 c/ dimming", "contrast_ratio_num": 20000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 97.0, "gamut_rec2020_pct": 75.0,
        "color_depth_bits": "10-bit (8-bit + FRC)", "factory_calibrated": True, "delta_e_srgb_avg": 1.6, "delta_e_max": 3.4, "srgb_clamp_mode": True,
        "calibration_notes": "Famoso HDR1000 real com 1152 zonas Mini-LED e 99% DCI-P3 / 97% AdobeRGB.",
        "motion_clarity_score": 8.0, "overshoot_level": "Leve-Moderado", "input_lag_native_ms": 4.2, "input_lag_60hz_ms": 8.9,
        "vrr_support": True, "vrr_formats": "FreeSync (48–180Hz + LFC)", "vrr_min_hz": 48, "vrr_max_hz": 180, "lfc_support": True,
        "vrr_flicker": "Leve", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RGB Stripe (IPS)", "text_fringing": "Nenhum (~109 PPI RGB)", "text_clarity_score": 8.4,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Bom",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 7.9, "viewing_angle_notes": "Bons ângulos IPS.",
        "panel_quality_score": 86, "build_quality_score": 8.2, "cooling_type": "Convencional LCD",
        "qc_notes": "Lotes iniciais tinham leve tint avermelhado em SDR que é resolvido atualizando firmware/perfil sRGB.",
        "burn_in_risk": "Nulo (LCD Mini-LED)", "burn_in_risk_score": 100,
        "burn_in_history": "Zero risco de burn-in.",
        "warranty_years": 1, "burn_in_warranty_years": 0,
        "burn_in_protections": ["Imune a Burn-In (LCD)"],
        "power_sdr_w": 36, "power_hdr_max_w": 110, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.0", "dp_ports": "2x DisplayPort 1.4", "usbc_pd_w": 0, "usb_hub_ports": 0,
        "has_kvm": False, "has_pip_pbp": False, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "75x75 mm", "weight_kg": 6.8, "smart_os": "Não",
        "extra_features": ["1152 Zonas Mini-LED", "DisplayHDR 1000", "99% P3 / 97% AdobeRGB", "Zero Burn-In"],
        "reviews": [
            {"source": "RTINGS (G Pro 27i)", "status": "Publicado", "rating_tier": "Melhor HDR Mini-LED Custo-Benefício", "summary": "1152 zonas QD-Mini LED com HDR1000 real por menos que rivais premium.", "url": "https://www.rtings.com/monitor/reviews/xiaomi/g-pro-27i"},
        ],
    },
    "27QHD240": {
        "brand": "Corsair", "line": "Xeneon OLED",
        "screen_inches": 26.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p",
        "aspect_ratio": "16:9", "curvature": "Plano", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "woled", "is_tandem": False,
        "panel_tech_label": "WOLED 240Hz (Garantia Zero Burn-In 3a)", "coating": "Matte Anti-Reflexo",
        "sdr_peak_nits": 205, "sdr_min_nits": 18, "hdr_peak_nits": 820, "hdr_10_nits": 440, "hdr_100_nits": 200,
        "hdr_cert": "HDR10 / OLED", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Pixel Auto-emissivo)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 98.5, "gamut_adobe_rgb_pct": 90.0, "gamut_rec2020_pct": 74.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.5, "delta_e_max": 3.2, "srgb_clamp_mode": True,
        "calibration_notes": "Painel LG WOLED 240Hz com foco de garantia estendida Zero Burn-In de 3 anos Corsair e hub USB-C.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 2.0, "input_lag_60hz_ms": 8.0,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Não",
        "subpixel_layout": "RWBG WOLED", "text_fringing": "Moderado (~111 PPI)", "text_clarity_score": 6.9,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Excelente (Matte)",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.3, "viewing_angle_notes": "Ângulos amplos OLED.",
        "panel_quality_score": 88, "build_quality_score": 8.9, "cooling_type": "Dissipador Passivo Custom",
        "qc_notes": "Brilho SDR mais conservador para priorizar longevidade; excelente construção e garantia Corsair Zero Burn-In.",
        "burn_in_risk": "Baixo-Moderado (Garantia 3a Zero Burn-In)", "burn_in_risk_score": 78,
        "burn_in_history": "Garantia dedicada Corsair de 3 anos contra Zero Dead Pixel e Zero Burn-In.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Orbit", "Image Retention Refresh", "Garantia Zero Burn-In 3a"],
        "power_sdr_w": 34, "power_hdr_max_w": 75, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 15, "usb_hub_ports": 4,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": True, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 7.6, "smart_os": "Não",
        "extra_features": ["Garantia 3a Zero Burn-In", "WOLED 240Hz", "2x HDMI 2.1", "Hub USB 4 Portas + KVM"],
        "reviews": [
            {"source": "RTINGS", "status": "Publicado", "rating_tier": "Garantia Zero Burn-In", "summary": "Movimento OLED instantâneo com construção robusta, 2x HDMI 2.1 e cobertura burn-in de 3 anos.", "url": "https://www.rtings.com/monitor/reviews/corsair/xeneon-27qhd240"},
        ],
    },
    "34WQHD240": {
        "brand": "Corsair", "line": "Xeneon QD-OLED",
        "screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p",
        "aspect_ratio": "21:9", "curvature": "1800R", "refresh_hz": 240, "response_gtg_ms": 0.03,
        "panel_family": "OLED", "panel_subtype": "qd_oled", "is_tandem": False,
        "panel_tech_label": "QD-OLED Ultrawide 240Hz", "coating": "Semi-Glossy Anti-Reflexo",
        "sdr_peak_nits": 250, "sdr_min_nits": 18, "hdr_peak_nits": 1000, "hdr_10_nits": 465, "hdr_100_nits": 250,
        "hdr_cert": "VESA DisplayHDR True Black 400", "abl_aggressiveness": "Moderado",
        "contrast_native": "∞ (Quarto escuro)", "contrast_ratio_num": 1000000,
        "gamut_srgb_pct": 100.0, "gamut_dci_p3_pct": 99.0, "gamut_adobe_rgb_pct": 94.0, "gamut_rec2020_pct": 80.0,
        "color_depth_bits": "10-bit", "factory_calibrated": True, "delta_e_srgb_avg": 1.3, "delta_e_max": 2.9, "srgb_clamp_mode": True,
        "calibration_notes": "Ultrawide QD-OLED 240Hz 1800R Corsair com USB-C 65W PD e garantia de 3 anos contra burn-in.",
        "motion_clarity_score": 9.8, "overshoot_level": "Mínimo (~0%)", "input_lag_native_ms": 1.9, "input_lag_60hz_ms": 7.8,
        "vrr_support": True, "vrr_formats": "FreeSync Premium + G-Sync Compatible (48–240Hz)", "vrr_min_hz": 48, "vrr_max_hz": 240, "lfc_support": True,
        "vrr_flicker": "Moderado", "bfi_strobing": "Não", "dsc_required": "Opcional",
        "subpixel_layout": "Triangular QD-OLED (2ª/3ª Ger.)", "text_fringing": "Moderado (~110 PPI)", "text_clarity_score": 7.0,
        "flicker_free": True, "low_blue_light": True, "reflection_handling": "Regular sob luz direta",
        "viewing_angle_h": 178, "viewing_angle_v": 178, "viewing_angle_score": 9.5, "viewing_angle_notes": "Ângulos amplos QD-OLED.",
        "panel_quality_score": 92, "build_quality_score": 9.0, "cooling_type": "Dissipador Passivo Custom",
        "qc_notes": "Excelente pacote ultrawide QD-OLED 240Hz com USB-C 65W e garantia 3 anos Corsair.",
        "burn_in_risk": "Baixo-Moderado (Garantia 3a Zero Burn-In)", "burn_in_risk_score": 78,
        "burn_in_history": "Painel Samsung QD-OLED 34\" 240Hz com garantia Zero Burn-In Corsair 3 anos.",
        "warranty_years": 3, "burn_in_warranty_years": 3,
        "burn_in_protections": ["Orbit", "Image Retention Refresh", "Garantia Zero Burn-In 3a"],
        "power_sdr_w": 45, "power_hdr_max_w": 115, "power_standby_w": 0.5,
        "has_speakers": False, "speaker_watts": "Não possui", "speaker_quality_score": 0, "audio_notes": "Saída P2.",
        "hdmi_ports": "2x HDMI 2.1", "dp_ports": "1x DisplayPort 1.4", "usbc_pd_w": 65, "usb_hub_ports": 4,
        "has_kvm": True, "has_pip_pbp": True, "has_height_adjust": True, "has_pivot": False, "has_swivel": True,
        "vesa_mount": "100x100 mm", "weight_kg": 8.9, "smart_os": "Não",
        "extra_features": ["QD-OLED Ultrawide 240Hz", "USB-C 65W PD", "KVM Integrado", "Garantia 3a Zero Burn-In"],
        "reviews": [
            {"source": "RTINGS / Corsair", "status": "Publicado", "rating_tier": "Ultrawide QD-OLED 240Hz", "summary": "34\" QD-OLED 240Hz 0.03ms com USB-C 65W PD e garantia 3 anos Zero Burn-In.", "url": _rtings_search_url("Corsair Xeneon 34WQHD240")},
        ],
    },
}

# Map canonical code patterns to MONITOR_CURATED_SPECS keys + canonical code normalization
CANONICAL_CODE_RULES = [
    ("MO27Q28G", r"\bmo27q28g(?:r)?\b"),
    ("MO34WQC36", r"\bmo34wqc36\b"),
    ("XG27AQWMG", r"\bxg27aqwmg\b"),
    ("PG27AQWP", r"\bpg27aqwp(?:-?[wg])?\b"),
    ("27GX700A", r"\b27gx700a(?:-?b)?\b"),
    ("39GX950B", r"\b39gx950[ab](?:-?b)?\b"),
    ("32GX850A", r"\b32gx850a(?:-?b)?\b"),
    ("45GX950A", r"\b45gx950a(?:-?b)?\b"),
    ("27GX790B", r"\b27gx790b(?:-?b)?\b|540\s*hz\s*/\s*(?:hd\s*)?720\s*hz"),
    ("27GX790A", r"\b27gx790a(?:-?b)?\b"),
    ("AW3225QF", r"\baw3225qf\b"),
    ("AW2725DF", r"\baw2725df\b"),
    ("AW2725Q", r"\baw2725q\b(?!f|df)"),
    ("AW3425DW", r"\baw3425dw\b"),
    ("XG27AQDMG", r"\bxg27aqdmg\b"),
    ("XG27ACDMS", r"\bxg27acdms\b"),
    ("XG27ACDNG", r"\bxg27acdng\b"),
    ("PA329CDV", r"\bpa329cdv\b"),
    ("PA279CRV", r"\bpa279crv\b"),
    ("G60SF", r"\b(?:g60sf|ls27fg60|odyssey\s*oled\s*g6[^\n]{0,30}500\s*hz)\b"),
    ("LS27FG500", r"\b(?:ls27fg500[a-z0-9]*|odyssey\s*oled\s*g5|odyssey[^\n]{0,20}g5[^\n]{0,25}oled)\b"),
    ("LC34G55T", r"\blc34g55t[a-z0-9]*\b"),
    ("MPG321URX", r"\bmpg\s*321urx\b"),
    ("MPG321CURX", r"\bmpg\s*321curx\b"),
    ("MPG271QRX", r"\bmpg\s*271qrx\b"),
    ("MPG272URX", r"\bmpg\s*272urx\b"),
    ("MAG272QPW", r"\bmag\s*272qpw\b"),
    ("MAG272QP", r"\bmag\s*272qp\b(?!w)"),
    ("MAG271QPX", r"\bmag\s*271qpx\b"),
    ("MO27Q2A", r"\bmo27q2a\b"),
    ("MO27Q2", r"\bmo27q2\b(?![a8])"),
    ("GO27Q24", r"\bgo?27q24\b|gigabyte[^\n]{0,20}qd-?oled[^\n]{0,20}27[^\n]{0,35}240\s*hz[^\n]{0,20}0[.,]03\s*ms[^\n]{0,15}\bia\b"),
    ("27GX704A", r"\b27gx704[a-z0-9\-]*\b"),
    ("GZ2711", r"\bgz2711\b"),
    ("X49", r"\bpredator\s*x49\b"),
    ("Q27G4ZDR", r"\bq27g4zdr\b"),
    ("42M2N8900", r"\b42m2n8900\b|philips\s*evnia\s*oled\s*42"),
    ("45GR95QE", r"\b45gr95qe(?:-?b)?\b"),
    ("45GS95QE", r"\b45gs95qe(?:-?b)?\b|(?!.*\b45gr95)ultragear\s*oled[^\n]{0,20}45[^\n]{0,25}(?:wqhd|hdr400)"),
    ("XG27ACDMS", r"\bxg27acdms\b|rog\s*strix\s*oled\s*27[^\n]{0,30}280\s*hz"),
    ("G93SD", r"\b(?:g93sd|ls49dg9[0-9]{2}[a-z0-9]*|odyssey\s*oled\s*g9)\b"),
    ("AG276QZD2", r"\bag276qzd2\b"),
    ("34R83Q", r"\b34r83q\b|\br83q\b[^\n]{0,20}34"),
    ("25G64", r"\b25g64\b|tcl[^\n]{0,25}25[^\n]{0,30}300\s*hz"),
    ("MG900", r"\bmg900\b|\bkgmg900"),
    ("U2725QE", r"\bu2725qe\b"),
    ("U3225QE", r"\bu3225qe\b"),
    ("XG27ACS", r"\bxg27acs\b"),
    ("XL2546X", r"\bxl2546x\+?\b"),
    ("XL2566X", r"\bxl2566[xk]\+?|\bxl2566\b"),
    ("XL2586X", r"\bxl2586x\+?\b"),
    ("CQ32G4E", r"\bcq32g4e\b"),
    ("27GS60F", r"\b27gs60f(?:-?b)?\b"),
    ("24G4P", r"\b24g4/?p\b|aoc[^\n]{0,25}\b24[^\n]{0,15}\bg4/p\b"),
    ("27G4P", r"\b27g4/?p\b|(?!.*\b24\s*(?:\"|pol))aoc[^\n]{0,25}\bg4/p\b"),
    ("M27QX", r"\bm27q\s*x\b|\bm27qx\b"),
    ("LG34G600A", r"\b34g600a(?:-?b)?\b"),
    ("LS32CG552", r"\bls32cg552[a-z0-9]*\b"),
    ("LG32UR500", r"\b32ur500[a-z0-9\-]*\b"),
    ("LG24MS500", r"\b24ms500(?:-?b)?\b"),
    ("ASUSTUF34WQHD", r"\bvg34wqml5a\b"),
    ("24G54", r"\b24g54\b"),
    ("57R94", r"\b57r94\b"),
    ("HUSKY_OLED", r"\bhusky\s*boreal\s*oled\b|\bhmg00727\b"),
    ("LU32J590", r"\b(?:lu32j590[a-z0-9]*|uj590)\b"),
    ("LS34C500", r"\bls34c500[a-z0-9]*\b|viewfinity\s*s5[^\n]{0,20}34\b"),
    ("G32QCA", r"\bg32qc(?:\s*-?\s*a)?\b"),
    ("XV270F5B", r"\bxv270\s*f5[a-z0-9]*\b"),
    ("24G42HE", r"\b24g42he\b"),
    ("25G4S", r"\b25g4s\b"),
    ("27M2N3200FQ", r"\b27m2n3200fq\b"),
    ("28MQ780", r"\b28mq780(?:-?[a-z])?\b"),
    ("34WP550", r"\b34wp550(?:-?[a-z])?\b"),
    ("29WQ500B", r"\b29wq500b(?:-?[a-z])?\b"),
    ("29WQ600B", r"\b29wq600b(?:-?[a-z])?\b"),
    ("P2725QE", r"\bp2725qe\b"),
    ("P2425DE", r"\bp2425de\b"),
    ("27US500", r"\b27us500(?:-?[a-z])?\b"),
    ("34SR60QC", r"\b34sr60qc(?:-?[a-z])?\b"),
    ("MAG274QP", r"\bmag\s*274qp\b"),
    ("G34WQC2", r"\bg34wqc2\b"),
    ("S2725QS", r"\bs2725qs\b"),
    ("U2724DE", r"\bu2724de\b"),
    ("U3824DW", r"\bu3824dw\b"),
    ("U4025QW", r"\bu4025qw\b"),
    ("PA249CGV", r"\bpa249cgv\b"),
    ("PA329CRV", r"\bpa329crv\b"),
    ("27U731SB", r"\b27u731sb\b"),
    ("GMX32C165Q", r"\bgmx32c165q\b"),
    ("S22E18", r"\bs22e-?18\b"),
    # ASRock Phantom & Challenger series (place PG27QFT2A before PG27QFT1B!)
    ("PG27QFT2A", r"\bpg27qft2a\b"),
    ("PG27QFT1B", r"\bpg27qft1b\b|(?!.*curv)asrock\s*phantom[^\n]{0,20}27[^\n]{0,16}qhd[^\n]{0,16}180\s*hz"),
    ("PG27Q15R2A", r"\bpg27q15r2a\b|asrock\s*phantom[^\n]{0,20}27[^\n]{0,16}curv[oa][^\n]{0,16}qhd"),
    ("PG27FFX1B", r"\bpg27ffx[12][ab]\b|asrock\s*phantom[^\n]{0,20}27[^\n]{0,16}(?:fhd|full\s*hd)[^\n]{0,16}520\s*hz"),
    ("PG27FRS1A", r"\bpg27frs1a\b|asrock\s*phantom[^\n]{0,20}27[^\n]{0,16}(?:fhd|full\s*hd)[^\n]{0,16}280\s*hz"),
    ("PG27FFS1A", r"\bpg27ffs1a\b"),
    ("PG27FFS2E", r"\bpg27ffs2e(?:-?w)?\b"),
    ("PG27FFT1B", r"\bpg27fft1b\b|asrock\s*phantom[^\n]{0,20}27[^\n]{0,16}(?:fhd|full\s*hd)[^\n]{0,16}180\s*hz"),
    ("PG25FFT", r"\bpg25fft\b|asrock\s*phantom[^\n]{0,20}25[^\n]{0,16}(?:fhd|full\s*hd)[^\n]{0,16}180\s*hz"),
    ("PG32QFT", r"\bpg32qft\b"),
    ("PG32QF2B", r"\bpg32qf2b\b|asrock[^\n]{0,20}phantom[^\n]{0,20}31[.,]5[^\n]{0,25}(?:2560|qhd)[^\n]{0,20}165\s*hz"),
    ("PG34QRT3A", r"\bpg34qrt3a\b"),
    ("CL27FFA", r"\bcl27ffa\b"),
    ("CL27FFB", r"\bcl27ffb\b"),
    ("PGO27QFS", r"\bpgo27qfs\b"),
    ("PGO32UFS", r"\bpgo32ufs\b"),
    # Pichau & Mancer & SuperFrame lines
    ("CEPHEUS_P1_OLED", r"\bpg-?cfvp1oled\b|pichau\s*cepheus\s*p1\s*oled"),
    ("QUANTUM_X_360", r"pichau\s*quantum(?:\s*x)?[^\n]{0,40}360\s*hz"),
    ("QUANTUM_X_200", r"pichau\s*quantum\s*x[^\n]{0,40}200\s*hz"),
    ("QUANTUM_180", r"\bpg-?qutm01\b|pichau\s*quantum[^\n]{0,40}(?:180\s*hz|miniled,\s*27\s*pol,\s*ips,\s*qhd)"),
    ("ATHEN_V3H", r"pichau\s*athen\s*v3h"),
    ("CEPHEUS_V4S", r"\bpg-?cfv4s\b|pichau\s*cepheus\s*v4s"),
    ("PERSEUS_V2", r"pichau\s*perseus\s*v2"),
    ("CENTAURI_PULSE27", r"pichau\s*centauri\s*pulse\s*27"),
    ("SUPERFRAME_CYBER_OLED", r"\bsfcfb-?27240\b|superframe\s*cyber[^\n]{0,25}oled"),
    ("SUPERFRAME_WING_4K", r"superframe\s*wing[^\n]{0,45}dual\s*mode"),
    ("SUPERFRAME_WING_180", r"\bsfwgfb-?27180\b|superframe\s*wing[^\n]{0,50}(?:180\s*hz|miniled)"),
    ("SUPERFRAME_ACE_27", r"superframe\s*ace[^\n]{0,20}27"),
    ("SUPERFRAME_EPIC_27", r"superframe\s*epic[^\n]{0,20}27"),
    ("SUPERFRAME_UW29", r"superframe[^\n]{0,20}29[^\n]{0,20}ultrawide"),
    ("SUPERFRAME_VIEW_27", r"superframe\s*view|27\s*superframe\s*view|superframe[^\n]{0,20}27[^\n]{0,20}view"),
    ("SUPERFRAME_PRECISION_24", r"superframe\s*precision"),
    ("SUPERFRAME_VISION_24", r"superframe\s*vision"),
    ("VALAK_Z3HS", r"mancer\s*valak\s*z3hs"),
    ("VALAK_UZ3", r"mancer\s*valak\s*uz3"),
    ("VALAK_ZX240H", r"\bmcr-?vzx240h\b|mancer\s*valak\s*zx240h"),
    ("HORIZON_Z4PRO", r"\bmcr-?hz4pro27\b|mancer\s*horizon\s*z4\s*pro"),
    ("HORIZON_ZX201", r"mancer\s*horizon\s*zx201"),
    ("HORIZON_GT3", r"mancer\s*horizon\s*gt3"),
    ("HORIZON_ZPRO", r"mancer\s*horizon\s*z\s*pro"),
    ("HORIZON_Z3B", r"mancer\s*horizon\s*z3b"),
    ("HORIZON_Z2", r"\bmcr-?hzn27\b|mancer\s*horizon\s*z2\b"),
    # Xiaomi, Corsair, Dell Alienware & BenQ/MSI models on KaBuM/Zoom
    ("XIAOMI_GPRO27QI", r"\bxiaomi\s*g\s*pro\s*27q?i\b"),
    ("G34WQI", r"\bg34wqi\b|xiaomi[^\n]{0,30}(?:86[.,]4\s*cm[^\n]{0,25}180\s*hz|curv[oa][^\n]{0,25}34[^\n]{0,25}180\s*hz)"),
    ("27QHD240", r"\bxeneon\s*27qhd240\b|\b27qhd240\b"),
    ("34WQHD240", r"\bxeneon[^\n]{0,25}34[^\n]{0,20}240\s*hz|\b34wqhd240\b"),
    ("315QHD165", r"\b315qhd165\b|corsair\s*xeneon\s*31[.,]5\s*qhd\s*165\s*hz"),
    ("32UHD144A", r"\b32uhd144(?:-?a)?\b"),
    ("HQ34C16", r"\bhq34c16\b|34[^\n]{0,12}curv[oa][^\n]{0,15}165\s*hz[^\n]{0,20}ultrawide[^\n]{0,20}\bhq\b"),
    ("HQ32C180", r"\bhq32c180\b|hq\s*ultra[^\n]{0,15}32[^\n]{0,25}2560x1440[^\n]{0,15}180\s*hz"),
    ("AW2525HM", r"\baw2525hm\b"),
    ("AW2726DL", r"\baw2726dl\b"),
    ("EX271Q", r"\bex271q(?:-?[a-z])?\b"),
    ("MAG272PF", r"\bmag\s*272pf\b"),
    ("MAG245F", r"\bmag\s*245f\b"),
]

# Aliases mapping near-identical sub-models to curated baselines when not separately listed
CURATED_FALLBACK_ALIAS = {
    "MAG271QPX": "MPG271QRX",
    "MAG272QP": "MO27Q2",
    "MAG274QP": "MO27Q2",
    "MPG321CURX": "MPG321URX",
    "GO27Q24": "MO27Q2",
    "GZ2711": "HUSKY_OLED",
    "27GX704A": "XG27AQDMG",
    "X49": "G93SD",
}

CURATED_ALIAS_OVERRIDES = {
    "MAG272QP": {
        "brand": "MSI",
        "line": "MAG",
        "refresh_hz": 240,
        "vrr_max_hz": 240,
        "vrr_formats": "Adaptive-Sync / FreeSync / G-Sync Compatible (48–240Hz)",
        "panel_tech_label": "QD-OLED 240Hz",
        "hdr_cert": "VESA DisplayHDR True Black 400",
        "has_speakers": False,
        "speaker_watts": "Não possui",
        "speaker_quality_score": 0.0,
        "reviews": [],
    },
    "MAG274QP": {
        "brand": "MSI",
        "line": "MAG",
        "refresh_hz": 240,
        "vrr_max_hz": 240,
        "vrr_formats": "Adaptive-Sync / FreeSync / G-Sync Compatible (48–240Hz)",
        "panel_tech_label": "QD-OLED 240Hz",
        "hdr_cert": "VESA DisplayHDR True Black 400",
        "has_speakers": False,
        "speaker_watts": "Não possui",
        "speaker_quality_score": 0.0,
        "reviews": [],
    },
    "27GX704A": {
        "brand": "LG",
        "line": "UltraGear OLED",
        "panel_subtype": "mla_woled",
        "panel_tech_label": "MLA+ WOLED (3ª Ger. Glossy)",
        "coating": "Glossy",
        "sdr_peak_nits": 275,
        "hdr_peak_nits": 1300,
        "gamut_dci_p3_pct": 98.5,
        "hdr_cert": "VESA DisplayHDR True Black 400",
        "hdmi_ports": "2x HDMI 2.1",
        "dp_ports": "1x DisplayPort 1.4",
        "has_speakers": False,
        "speaker_watts": "Não possui",
        "speaker_quality_score": 0.0,
        "reviews": [],
    },
    "GZ2711": {
        "brand": "Cooler Master",
        "line": "Tempest OLED",
        "has_speakers": True,
        "speaker_watts": "2x 3W (6W)",
        "speaker_quality_score": 4.5,
        "audio_notes": "Alto-falantes estéreo 2x 3W integrados + saída P2.",
        "reviews": [],
    },
    "GO27Q24": {
        "brand": "Gigabyte",
        "line": "Gaming OLED",
        "has_speakers": False,
        "speaker_watts": "Não possui",
        "speaker_quality_score": 0.0,
        "audio_notes": "Sem alto-falantes integrados (saída P2 3.5mm).",
        "reviews": [],
    },
    "MAG271QPX": {"brand": "MSI", "line": "MAG", "reviews": []},
    "MPG321CURX": {"brand": "MSI", "line": "MPG", "curvature": "1700R", "reviews": []},
    "X49": {"brand": "Acer", "line": "Predator", "reviews": []},
}

VERIFIED_BASIC_SPECS = {
    "28MQ780": {"screen_inches": 27.6, "resolution_w": 2560, "resolution_h": 2880, "resolution_label": "SDQHD", "aspect_ratio": "16:18", "refresh_hz": 60, "panel_subtype": "fast_ips", "panel_tech_label": "Nano IPS (DualUp)", "usbc_pd_w": 90},
    "57R94": {"screen_inches": 57.0, "resolution_w": 7680, "resolution_h": 2160, "resolution_label": "5K2K+", "aspect_ratio": "32:9", "curvature": "1000R", "refresh_hz": 120, "panel_subtype": "va_miniled", "is_miniled": True, "local_dimming_zones": 2304, "hdr_peak_nits": 1000, "hdr_cert": "VESA DisplayHDR 1000"},
    "G32QCA": {"screen_inches": 31.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "aspect_ratio": "16:9", "curvature": "1500R", "refresh_hz": 165, "panel_subtype": "va"},
    "34WP550": {"screen_inches": 34.0, "resolution_w": 2560, "resolution_h": 1080, "resolution_label": "UW 1080p", "aspect_ratio": "21:9", "refresh_hz": 75, "panel_subtype": "ips"},
    "29WQ500B": {"resolution_w": 2560, "resolution_h": 1080, "resolution_label": "UW 1080p", "aspect_ratio": "21:9", "refresh_hz": 100, "panel_subtype": "ips"},
    "29WQ600B": {"resolution_w": 2560, "resolution_h": 1080, "resolution_label": "UW 1080p", "aspect_ratio": "21:9", "refresh_hz": 100, "panel_subtype": "ips"},
    "XV270F5B": {"screen_inches": 27.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 500, "panel_subtype": "fast_ips"},
    "24G42HE": {"screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 200, "panel_subtype": "fast_ips"},
    "25G4S": {"screen_inches": 24.5, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 310, "panel_subtype": "fast_ips"},
    "27M2N3200FQ": {"screen_inches": 27.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 200, "panel_subtype": "fast_ips"},
    "P2725QE": {"screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 100, "panel_subtype": "ips"},
    "P2425DE": {"screen_inches": 23.8, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 100, "panel_subtype": "ips"},
    "27US500": {"screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 60, "panel_subtype": "ips"},
    "34SR60QC": {"screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p", "aspect_ratio": "21:9", "refresh_hz": 100, "panel_subtype": "va"},
    "LU32J590": {"screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 60, "panel_subtype": "va"},
    "LS34C500": {"screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p", "aspect_ratio": "21:9", "refresh_hz": 100, "panel_subtype": "va"},
    "G34WQC2": {"screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p", "aspect_ratio": "21:9", "curvature": "1500R", "refresh_hz": 200, "panel_subtype": "va"},
    "S2725QS": {"screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 120, "panel_subtype": "ips"},
    "U2724DE": {"screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 120, "panel_subtype": "ips_black", "panel_tech_label": "IPS Black (120Hz)", "usbc_pd_w": 90},
    "U3824DW": {"screen_inches": 37.5, "resolution_w": 3840, "resolution_h": 1600, "resolution_label": "UW 1440p", "aspect_ratio": "21:9", "curvature": "2300R", "refresh_hz": 60, "panel_subtype": "ips_black", "panel_tech_label": "IPS Black (WQHD+)", "usbc_pd_w": 90},
    "U4025QW": {"screen_inches": 39.7, "resolution_w": 5120, "resolution_h": 2160, "resolution_label": "5K2K+", "aspect_ratio": "21:9", "curvature": "2500R", "refresh_hz": 120, "panel_subtype": "ips_black", "panel_tech_label": "IPS Black (5K2K 120Hz)", "usbc_pd_w": 140},
    "PA249CGV": {"screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 144, "panel_subtype": "ips", "usbc_pd_w": 96},
    "PA329CRV": {"screen_inches": 31.5, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 60, "panel_subtype": "ips", "usbc_pd_w": 96},
    "27U731SB": {"screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 60, "panel_subtype": "ips", "usbc_pd_w": 65},
    "GMX32C165Q": {"screen_inches": 31.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "aspect_ratio": "16:9", "curvature": "1500R", "refresh_hz": 165, "panel_subtype": "va"},
    "XL2586X": {"screen_inches": 24.1, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 600, "panel_subtype": "tn", "panel_tech_label": "Fast TN (600Hz + DyAc 2)", "bfi_strobing": "DyAc 2", "response_gtg_ms": 0.4, "motion_clarity_score": 9.9, "overshoot_level": "Baixo"},
    "G24I": {"screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 180, "panel_subtype": "fast_ips"},
    "G34WQI": {"screen_inches": 34.0, "resolution_w": 3440, "resolution_h": 1440, "resolution_label": "UW 1440p", "aspect_ratio": "21:9", "curvature": "1500R", "refresh_hz": 180, "panel_subtype": "fast_va"},
    "32UHD144A": {"screen_inches": 32.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 144, "panel_subtype": "fast_ips", "hdr_peak_nits": 600, "hdr_cert": "VESA DisplayHDR 600", "usbc_pd_w": 30},
    "PG32QF2B": {"screen_inches": 31.5, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 165, "panel_subtype": "ips", "hdr_peak_nits": 400, "hdr_cert": "VESA DisplayHDR 400", "has_speakers": True, "speaker_watts": "2x 2W"},
    "QUANTUM_180": {"brand": "Pichau", "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 180, "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 576, "hdr_peak_nits": 1000, "hdr_cert": "VESA DisplayHDR 1000"},
    "SUPERFRAME_WING_180": {"brand": "SuperFrame", "screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 180, "panel_subtype": "va_miniled", "is_miniled": True, "local_dimming_zones": 1152, "sdr_peak_nits": 400, "hdr_peak_nits": 1400, "hdr_cert": "HDR 1400"},
    "SUPERFRAME_WING_4K": {"brand": "SuperFrame", "screen_inches": 27.0, "resolution_w": 3840, "resolution_h": 2160, "resolution_label": "4K", "refresh_hz": 160, "panel_subtype": "ips_miniled", "is_miniled": True, "local_dimming_zones": 1152, "sdr_peak_nits": 400, "hdr_peak_nits": 1400, "hdr_cert": "HDR 1400"},
    "AG275QX": {"screen_inches": 27.0, "resolution_w": 2560, "resolution_h": 1440, "resolution_label": "1440p", "refresh_hz": 165, "panel_subtype": "fast_ips", "hdr_peak_nits": 400, "hdr_cert": "VESA DisplayHDR 400"},
    "24B35HM2": {"screen_inches": 23.8, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 100, "panel_subtype": "va"},
    "LS24D300GALM": {"screen_inches": 24.0, "resolution_w": 1920, "resolution_h": 1080, "resolution_label": "1080p", "refresh_hz": 100, "panel_subtype": "ips"},
}


def _flatten_zoom_attributes(attr_groups):
    out = {}
    for g in (attr_groups or []):
        for item in (g.get("values") or []):
            key = (item.get("name") or "").strip()
            vals = item.get("values") or []
            if key and vals:
                out[key] = vals
    return out


def fetch_zoom_12m_history(pid):
    clean_pid = re.sub(r"\D+", "", str(pid or ""))
    if not clean_pid:
        return []
    for amount in (12, 6, 3):
        url = (
            "https://api-v1.zoom.com.br/restql/run-query/sherlock/"
            f"product_price_history/1?tenant=DEFAULT&product_id={clean_pid}&period=months&amount={amount}"
        )
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers=ZOOM_RESTQL_HEADERS)
                with urllib.request.urlopen(req, timeout=10) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
                res = (payload.get("product_price_history") or {}).get("result") or []
                if res:
                    return res
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(1.2 * (attempt + 1))
                    continue
                if e.code in (400, 404):
                    break
                if attempt < 2:
                    time.sleep(1.0)
                    continue
                break
            except Exception:
                if attempt < 2:
                    time.sleep(1.0)
                    continue
                break
    return []


def _extract_canonical_code(name, url=""):
    clean_url = ""
    if url and (url.startswith("/") or re.search(r"zoom\.com\.br|kabum\.com\.br|pichau\.com\.br|terabyteshop\.com\.br", url, re.I)):
        clean_url = url
    txt = html.unescape(f"{name} {clean_url}").lower()
    for code, pat in CANONICAL_CODE_RULES:
        if re.search(pat, txt, re.I):
            return code
    # Generic SKU fallback ONLY on product title (never on redirect/shortlink URLs)
    name_low = html.unescape(str(name or "")).lower()
    for m in re.finditer(
        r"\b((?:aw|pg|xg|pa|vg|mpg|mag|meg|fo|mo|ag|cq|xl|qg|kg|ek|ka|cb|rl|sa|ls|se|pd|cz|go|xv|hq|gmx|gs|ed|hgmt|hmg|[supmgbvc])\d{2,4}[a-z0-9]{0,12}|"
        r"\d{2,3}[a-z]{1,3}\d{1,4}[a-z0-9]{0,8})\b",
        name_low,
        re.I,
    ):
        cand = re.sub(r"[^A-Z0-9]", "", m.group(1).upper())
        if len(cand) >= 4 and not re.match(
            r"^(?:1080P|1440P|2160P|4320P|\d+HZ|\d+MS|\d+R|HDMI\d*|USB\d*|HDR\d*|SRGB\d*|VESA\d*|DP\d*|MP\d*|C24[A-Z]|100W|127V|220V)$",
            cand,
        ):
            return cand
    return ""


def _clean_monitor_title(raw_name):
    txt = html.unescape(str(raw_name or "")).strip()
    txt = txt.replace('""', '"')
    txt = re.sub(r"^\s*(?:[➡🆘⭐️🔥📣🇧🇷📍✅⚠️🚨💎🟣🎮📺🔴🟢🟣⚡🎁]+|#\w+\s*[-–—:]\s*)+", "", txt)
    txt = re.sub(r"\s+(?:por|a\s+partir\s+de)\s*[-–—:]?\s*$", "", txt, flags=re.I)
    txt = re.sub(r"\s*[-–—:]\s*$", "", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    # Fix duplicated Alienware/Lenovo strings from Zoom catalog (even with slight punctuation diffs)
    half = len(txt) // 2
    if len(txt) > 36 and txt[:half].strip().lower() == txt[half:].strip().lower():
        txt = txt[:half].strip()
    else:
        words = txt.split()
        if len(words) >= 6 and len(words) % 2 == 0:
            w_half = len(words) // 2
            n1 = re.sub(r"[^a-z0-9]+", "", " ".join(words[:w_half]).lower())
            n2 = re.sub(r"[^a-z0-9]+", "", " ".join(words[w_half:]).lower())
            if len(n1) >= 16 and n1 == n2:
                txt = " ".join(words[w_half:]).strip()
    # Fix known Zoom typo on AW2725DF ("60Hz" when it is 360Hz)
    if re.search(r"\baw2725df\b", txt, re.I) and re.search(r"\b60\s*hz\b", txt, re.I):
        txt = re.sub(r"\b60\s*hz\b", "360Hz", txt, flags=re.I)
    return txt[:135]


BRAND_CANON = {
    "asus": "ASUS", "aoc": "AOC", "asrock": "ASRock", "msi": "MSI", "lg": "LG",
    "hp": "HP", "tcl": "TCL", "concordia": "Concórdia", "concórdia": "Concórdia",
    "superframe": "SuperFrame", "kbm": "KBM!", "kbm!": "KBM!", "kbm! gaming": "KBM!",
    "kabum": "KBM!", "kabum!": "KBM!", "redragon": "Redragon", "gamemax": "GameMax",
    "viewsonic": "ViewSonic", "benq": "BenQ", "zowie": "BenQ", "pichau": "Pichau", "pichau gaming": "Pichau",
    "mancer": "Mancer", "husky": "Husky", "duex": "Duex", "xiaomi": "Xiaomi",
    "corsair": "Corsair", "dell": "Dell", "acer": "Acer", "samsung": "Samsung",
    "gigabyte": "Gigabyte", "philips": "Philips", "alienware": "Alienware",
    "cooler master": "Cooler Master", "aitek": "Aitek", "lenovo": "Lenovo",
    "ktc": "KTC", "ninja": "Ninja", "target": "Target",
}


def _detect_brand(name, attrs=None, manufacturer_name=""):
    low = name.lower()
    # Trust explicit brand in product title before KaBuM marketplace manufacturer field (often noisy/swapped)
    for label, pat in MONITOR_KNOWN_BRANDS:
        if re.search(pat, low, re.I):
            return label
    if manufacturer_name:
        mf = html.unescape(manufacturer_name).strip()
        if mf and mf.lower() not in ("outros", "generico", "genérico"):
            return BRAND_CANON.get(mf.lower(), mf)
    if attrs and attrs.get("Marca"):
        b = str(attrs["Marca"][0]).strip()
        if b:
            return BRAND_CANON.get(b.lower(), b)
    return "Monitor BR"


def _infer_panel_from_text(text, brand=""):
    low = text.lower()
    # Check Tandem / QD-OLED / WOLED / MLA explicitly first
    if re.search(r"tandem[^\n]{0,25}qd-?oled|qd-?oled[^\n]{0,25}tandem", low):
        return "OLED", "tandem_qd_oled", True, False
    if re.search(r"tandem[^\n]{0,25}woled|primary\s*rgb\s*tandem", low):
        return "OLED", "tandem_woled", True, False
    if re.search(r"tandem[^\n]{0,20}oled", low):
        return "OLED", "tandem_oled", True, False
    if re.search(r"qd-?oled|quantum\s*dot\s*oled", low):
        return "OLED", "qd_oled", False, False
    if re.search(r"mla\+?\s*woled", low):
        return "OLED", "mla_woled", False, False
    if re.search(r"\bwoled\b", low):
        return "OLED", "woled", False, False
    if re.search(r"\boled\b", low):
        return "OLED", "oled", False, False

    is_miniled = bool(re.search(r"\b(?:qd-?)?mini-?\s*led\b|miniled\b", low))
    if is_miniled:
        if re.search(r"\b(?:va|hva|fast\s*va|curv[oa]|1500r|1000r)\b", low):
            return "LCD", "va_miniled", False, True
        return "LCD", "ips_miniled", False, True

    if re.search(r"\bips\s*black\b", low):
        return "LCD", "ips_black", False, False
    if re.search(r"\b(?:fast[- ]?ips|rapid[- ]?ips|nano[- ]?ips|ss[- ]?ips)\b", low):
        return "LCD", "fast_ips", False, False
    if re.search(r"\bips\b", low):
        return "LCD", "ips", False, False
    if re.search(r"\b(?:fast[- ]?va|rapid[- ]?va|fast[- ]?hva|hva)\b", low):
        return "LCD", "fast_va", False, False
    if re.search(r"\bva\b", low):
        return "LCD", "va", False, False
    if re.search(r"\b(?:fast[- ]?tn|e-?tn|\btn\b)\b", low) or "zowie" in low:
        return "LCD", "tn", False, False

    # Heuristic by brand/hz when listing text omits panel type
    if re.search(r"\bcurv[oa]|1[058]00r|800r\b", low):
        return "LCD", "va", False, False
    if re.search(r"\b(?:240|260|280|300|360)\s*hz\b", low):
        return "LCD", "fast_ips", False, False
    return "LCD", "ips", False, False


def _parse_resolution_and_size(text, attrs=None):
    low = text.lower()
    attr_txt = json.dumps(attrs or {}, ensure_ascii=False).lower()
    combo = f"{low} {attr_txt}"

    # Inches
    inches = None
    if attrs and attrs.get("Tamanho da Tela"):
        m_a = re.search(r"([1-5][0-9](?:[.,]\d)?)", str(attrs["Tamanho da Tela"][0]))
        if m_a:
            inches = float(m_a.group(1).replace(",", "."))
    if not inches:
        m_sz = re.search(r"\b([2-5]\d(?:[.,][0-9])?)\s*(?:\"|''|pol(?:egada[s]?)?|(?=\s*(?:qhd|uhd|4k|fhd|wqhd|oled|curv)))", combo, re.I)
        if m_sz:
            v = float(m_sz.group(1).replace(",", "."))
            if 19.0 <= v <= 60.0:
                inches = v
    if not inches:
        m_cm = re.search(r"\b(\d{2,3}(?:[.,]\d)?)\s*cm\b", low)
        if m_cm:
            cm_val = float(m_cm.group(1).replace(",", "."))
            if 50.0 <= cm_val <= 145.0:
                inches = round(cm_val / 2.54, 1)
    if not inches:
        m_24 = re.search(r"\b(21[.,]5|23[.,]8|24[.,]5|24|26[.,]5|27|31[.,]5|32|34|39|42|44[.,]5|45|49|57)\b(?![a-z0-9])", low)
        inches = float(m_24.group(1).replace(",", ".")) if m_24 else 27.0

    # Resolution
    rw, rh, r_label, aspect = 1920, 1080, "1080p", "16:9"
    if re.search(r"\b5k2k\b|5120\s*x\s*2160|wu2k|5120x2160", combo):
        rw, rh, r_label, aspect = 5120, 2160, "5K2K+", "21:9"
    elif re.search(r"\bdual\s*4k\b|\bduhd\b|7680\s*x\s*2160", combo):
        rw, rh, r_label, aspect = 7680, 2160, "5K2K+", "32:9"
    elif re.search(r"\bsdqhd\b|2560\s*x\s*2880", combo):
        rw, rh, r_label, aspect = 2560, 2880, "SDQHD", "16:18"
    elif re.search(r"\bdqhd\b|5120\s*x\s*1440", combo):
        rw, rh, r_label, aspect = 5120, 1440, "UW 1440p", "32:9"
    elif re.search(r"3440\s*x\s*1440|\buwqhd\b", combo) or (
        re.search(r"\bwqhd\b", combo) and ("3440" in combo or "21:9" in combo or "ultrawide" in combo or inches >= 33.5)
    ) or (
        inches >= 33.5 and "ultrawide" in combo and "1080" not in combo and "full hd" not in combo and not re.search(r"\bfhd\b", combo)
    ):
        rw, rh, r_label, aspect = 3440, 1440, "UW 1440p", "21:9"
    elif re.search(r"\b4k\b|\buhd\b|3840\s*x\s*2160", combo):
        rw, rh, r_label, aspect = 3840, 2160, "4K", "16:9"
    elif re.search(r"\bqhd\b|\bwqhd\b|quad\s*hd|\b2k\b|2560\s*x\s*1440", combo):
        rw, rh, r_label, aspect = 2560, 1440, "1440p", "16:9"
    elif re.search(r"2560\s*x\s*1080", combo) or (inches >= 28.0 and "ultrawide" in combo):
        rw, rh, r_label, aspect = 2560, 1080, "UW 1080p", "21:9"
    elif re.search(r"1920\s*x\s*1080|\bfhd\b|full\s*hd", combo):
        rw, rh, r_label, aspect = 1920, 1080, "1080p", "16:9"

    ppi = int(round(math.sqrt(rw * rw + rh * rh) / max(10.0, inches)))
    return round(inches, 1), rw, rh, r_label, aspect, ppi


def _parse_hz_and_curve(text, attrs=None, url=""):
    attr_txt = json.dumps(attrs or {}, ensure_ascii=False)
    combo = f"{text} {attr_txt}".lower()
    hz_vals = [int(x) for x in re.findall(r"\b([6-9]\d|[1-7]\d{2})\s*hz\b", combo)]
    if not hz_vals and attrs and attrs.get("Frequência"):
        m = re.search(r"(\d{2,3})", str(attrs["Frequência"][0]))
        if m:
            hz_vals.append(int(m.group(1)))
    if not hz_vals and url and ("zoom.com.br/monitor/" in url or "kabum.com.br/produto/" in url):
        hz_vals.extend(int(x) for x in re.findall(r"(?:^|[^0-9])([6-9]\d|[1-7]\d{2})hz(?:[^a-z0-9]|$)", url.lower()))
    hz = max([v for v in hz_vals if 60 <= v <= 720], default=75)

    # Dual mode detection
    dual_mode = None
    dual_hz = 0
    if re.search(r"dual[- ]?mode|triple[- ]?mode", combo) and len(hz_vals) >= 2:
        hz_sorted = sorted(set(v for v in hz_vals if 60 <= v <= 720))
        if len(hz_sorted) >= 2:
            dual_hz = hz_sorted[-1]
            hz = hz_sorted[0] if hz_sorted[0] >= 120 else hz_sorted[-1]
            dual_mode = f"Dual-Mode ({hz_sorted[0]}Hz / {dual_hz}Hz)"

    curve = "Plano"
    mc = re.search(r"\b(800r|1000r|1500r|1700r|1800r)\b", combo, re.I)
    if mc:
        curve = mc.group(1).upper()
    elif re.search(r"\bcurv[oa]\b", combo):
        curve = "1500R"

    return hz, dual_mode, dual_hz, curve


def _recompute_monitor_price_stats(price_brl, history):
    prices = [float(h["price"]) for h in (history or []) if h.get("price") and float(h["price"]) >= 320]
    if price_brl > 0:
        prices.append(float(price_brl))
    if not prices:
        prices = [float(price_brl or 1000.0)]
    p30 = prices[-30:]
    p90 = prices[-90:]
    min_all = round(min(prices), 2)
    min_90d = round(min(p90), 2)
    avg_30d = round(statistics.mean(p30), 2)
    avg_90d = round(statistics.mean(p90), 2)
    median_180d = round(statistics.median(prices[-180:]), 2)
    sorted_r = sorted(p90)
    p20_idx = max(0, int(len(sorted_r) * 0.20) - 1)
    target_price = round(sorted_r[p20_idx], 2)
    vs_avg_90d_pct = round(((price_brl - avg_90d) / avg_90d) * 100, 1) if avg_90d > 0 else 0.0
    vs_min_90d_pct = round(((price_brl - min_90d) / min_90d) * 100, 1) if min_90d > 0 else 0.0
    vs_target_brl = round(price_brl - target_price, 2)
    if price_brl <= target_price * 1.03:
        p_status = "great"
    elif vs_avg_90d_pct <= 5.0:
        p_status = "normal"
    elif vs_avg_90d_pct <= 14.0:
        p_status = "rising"
    else:
        p_status = "inflated"
    return {
        "target_price": target_price,
        "min_all_time": min_all,
        "min_90d": min_90d,
        "avg_30d": avg_30d,
        "avg_90d": avg_90d,
        "median_180d": median_180d,
        "vs_avg_90d_pct": vs_avg_90d_pct,
        "vs_min_90d_pct": vs_min_90d_pct,
        "vs_target_brl": vs_target_brl,
        "status": p_status,
    }


def _baseline_profile_for_panel(panel_family, panel_subtype, hz, inches, rw, rh, ppi, is_miniled, is_tandem, name_low, attrs):
    """Conservative, honest panel-class baseline when a monitor isn't in MONITOR_CURATED_SPECS."""
    _, tech_label = PANEL_TECH_META.get(panel_subtype, (panel_family, panel_subtype.upper()))

    # Extract any explicitly announced brightness/sRGB/P3 from listing title or Zoom attrs
    combo = f"{name_low} {json.dumps(attrs or {}, ensure_ascii=False).lower()}"
    m_p3 = re.search(r"(\d{2,3}(?:[.,]\d)?)\s*%?\s*(?:dci-?p3|p3)", combo)
    m_srgb = re.search(r"(\d{2,3}(?:[.,]\d)?)\s*%?\s*srgb", combo)
    m_nits = re.search(r"(\d{3,4})\s*(?:nits|cd/m)", combo)
    m_hdr = re.search(r"hdr\s*(400|500|600|1000|1400)", combo)

    is_oled = panel_family == "OLED"
    is_qdoled = "qd_oled" in panel_subtype
    is_va = panel_subtype in ("va", "fast_va", "va_miniled")
    is_tn = panel_subtype == "tn"
    is_ips_black = panel_subtype == "ips_black"

    if is_oled:
        sdr_nits = 325 if is_tandem else (275 if panel_subtype == "mla_woled" else 250)
        hdr_nits = 1400 if is_tandem else (1200 if panel_subtype == "mla_woled" else 1000)
        hdr_cert = "True Black 500 (Est.)" if is_tandem else "True Black 400 / HDR10"
        contrast_s = "∞ (Pixel Auto-emissivo)"
        contrast_num = 1000000
        dci_p3 = 99.5 if (is_qdoled or is_tandem) else 98.5
        srgb_pct = 100.0
        adobe_pct = 94.0 if (is_qdoled or is_tandem) else 90.0
        rec2020_pct = 80.5 if is_qdoled else 76.0
        gtg = 0.03
        motion = min(10.0, 9.4 + (0.6 if hz >= 240 else 0.2))
        view_score = 9.4
        view_note = "Ângulos OLED excelentes (~178°) sem desbotamento."
        subpix = "Triangular QD-OLED" if is_qdoled else ("RGWB Tandem WOLED" if is_tandem else "RWBG WOLED")
        fringe = "Quase imperceptível (Alta PPI)" if ppi >= 135 else "Moderado (subpixel OLED em ~110 PPI)"
        text_sc = round(min(9.1, max(5.2, 6.2 + (ppi - 95) * 0.042)), 1)
        burn_risk = "Baixo-Moderado (Tandem 4ª Ger.)" if is_tandem else "Moderado (Requer cuidados OLED)"
        burn_sc = 80 if is_tandem else 72
        burn_hist = (
            "Painéis Tandem dividem carga em dupla camada com menor desgaste térmico."
            if is_tandem else
            "Tecnologia OLED moderna com rotinas Pixel Shift/Refresh; evite UI estática em 100% brilho."
        )
        p_sdr = 38 if inches <= 30 else 52
        p_hdr = int(p_sdr * 2.1)
        panel_q = 91 if is_tandem else 88
    elif is_miniled:
        sdr_nits = int(m_nits.group(1)) if m_nits else 450
        hdr_nits = int(m_hdr.group(1)) if m_hdr else 1000
        hdr_cert = f"HDR {hdr_nits}"
        contrast_s = "~15000:1 c/ Mini-LED Local Dimming"
        contrast_num = 15000
        dci_p3 = float(m_p3.group(1).replace(",", ".")) if m_p3 else 95.0
        srgb_pct = 100.0
        adobe_pct = 88.0
        rec2020_pct = 70.0
        gtg = 1.0
        motion = 8.4 if "ips" in panel_subtype else 7.4
        view_score = 8.0 if "ips" in panel_subtype else 6.3
        view_note = "IPS mantém cor aberta; VA perde contraste lateralmente." if is_va else "Ângulos amplos IPS."
        subpix = "RGB Stripe"
        fringe = "Nenhum (Subpixel RGB padrão)"
        text_sc = round(min(9.5, max(7.0, 7.6 + (ppi - 90) * 0.032)), 1)
        burn_risk = "Nulo (LCD Mini-LED)"
        burn_sc = 100
        burn_hist = "100% imune a burn-in por usar backlight Mini-LED."
        p_sdr = 42
        p_hdr = 115
        panel_q = 83
    elif is_ips_black:
        sdr_nits = 400
        hdr_nits = 450
        hdr_cert = "HDR400"
        contrast_s = "~2000–3000:1 (IPS Black)"
        contrast_num = 2400
        dci_p3 = 98.0
        srgb_pct = 100.0
        adobe_pct = 89.0
        rec2020_pct = 71.0
        gtg = 5.0
        motion = 6.8
        view_score = 8.8
        view_note = "IPS Black melhora pretos fora do eixo vs IPS comum."
        subpix = "RGB Stripe"
        fringe = "Nenhum (RGB nítido)"
        text_sc = round(min(9.8, max(7.8, 8.0 + (ppi - 95) * 0.028)), 1)
        burn_risk = "Nulo (LCD IPS Black)"
        burn_sc = 100
        burn_hist = "100% imune a burn-in."
        p_sdr = 28
        p_hdr = 45
        panel_q = 89
    elif is_va:
        sdr_nits = int(m_nits.group(1)) if m_nits else 300
        hdr_nits = int(m_hdr.group(1)) if m_hdr else sdr_nits
        hdr_cert = f"HDR {m_hdr.group(1)}" if m_hdr else ("HDR10 Básico" if "hdr" in combo else "Sem HDR real")
        contrast_s = "~3000:1 (VA Nativo)"
        contrast_num = 3000
        dci_p3 = float(m_p3.group(1).replace(",", ".")) if m_p3 else 88.0
        srgb_pct = float(m_srgb.group(1).replace(",", ".")) if m_srgb else 99.0
        adobe_pct = 80.0
        rec2020_pct = 60.0
        gtg = 1.0 if "fast" in panel_subtype else 4.0
        motion = 7.7 if "fast" in panel_subtype else 6.4
        view_score = 6.2
        view_note = "VA entrega ótimo contraste de frente, mas desbota ângulos laterais."
        subpix = "RGB Stripe (VA)"
        fringe = "Nenhum (RGB Stripe)"
        text_sc = round(min(9.3, max(7.0, 7.6 + (ppi - 90) * 0.03)), 1)
        burn_risk = "Nulo (LCD VA)"
        burn_sc = 100
        burn_hist = "100% imune a burn-in."
        p_sdr = 28 if inches <= 28 else 36
        p_hdr = int(p_sdr * 1.35)
        panel_q = 78 if "fast" in panel_subtype else 74
    elif is_tn:
        sdr_nits = int(m_nits.group(1)) if m_nits else 320
        hdr_nits = sdr_nits
        hdr_cert = "Sem HDR"
        contrast_s = "~950:1 (TN)"
        contrast_num = 950
        dci_p3 = 78.0
        srgb_pct = 96.0
        adobe_pct = 74.0
        rec2020_pct = 54.0
        gtg = 0.5
        motion = 8.9
        view_score = 3.4
        view_note = "Ângulos TN estreitos (170°/160°) mudam cor fora do centro."
        subpix = "RGB Stripe (TN)"
        fringe = "Nenhum (RGB Stripe)"
        text_sc = 7.4
        burn_risk = "Nulo (LCD TN)"
        burn_sc = 100
        burn_hist = "100% imune a burn-in."
        p_sdr = 24
        p_hdr = 26
        panel_q = 75
    else:
        # IPS / Fast IPS
        sdr_nits = int(m_nits.group(1)) if m_nits else (350 if hz >= 180 else 280)
        hdr_nits = int(m_hdr.group(1)) if m_hdr else (400 if "hdr400" in combo or "hdr 400" in combo else sdr_nits)
        hdr_cert = f"DisplayHDR {m_hdr.group(1)}" if m_hdr else ("HDR10 Básico" if "hdr" in combo else "Sem HDR real")
        contrast_s = "~1100:1 (IPS Nativo)"
        contrast_num = 1100
        dci_p3 = float(m_p3.group(1).replace(",", ".")) if m_p3 else (93.0 if hz >= 165 or rw >= 2560 else 80.0)
        srgb_pct = float(m_srgb.group(1).replace(",", ".")) if m_srgb else 99.0
        adobe_pct = round(dci_p3 * 0.90, 1)
        rec2020_pct = round(dci_p3 * 0.71, 1)
        gtg = 1.0 if "fast" in panel_subtype or hz >= 144 else 5.0
        motion = min(9.1, 6.4 + (hz / 120.0)) if gtg <= 1.0 else 6.2
        view_score = 8.1
        view_note = "Ângulos IPS amplos (~178°) com leve IPS glow no escuro."
        subpix = "RGB Stripe (IPS)"
        fringe = "Nenhum (RGB Stripe nítido)"
        text_sc = round(min(9.6, max(7.0, 7.6 + (ppi - 90) * 0.032)), 1)
        burn_risk = "Nulo (LCD IPS)"
        burn_sc = 100
        burn_hist = "100% imune a burn-in."
        p_sdr = 22 if inches <= 25 else (28 if inches <= 30 else 36)
        p_hdr = int(p_sdr * 1.3)
        panel_q = 82 if hz >= 180 or rw >= 2560 else 75

    has_usbc = bool(re.search(r"usb-?c", combo))
    usbc_w = 65 if (has_usbc and re.search(r"65\s*w|90\s*w|96\s*w|140\s*w", combo)) else (15 if has_usbc else 0)
    m_pd = re.search(r"(?:usb-?c|pd)[^\n]{0,15}\b(15|18|45|65|90|96|140)\s*w\b", combo)
    if m_pd:
        usbc_w = int(m_pd.group(1))
    has_spkr = bool(re.search(r"som\s*integrado|alto-?falante|speaker|maxxaudio|\d+\s*w\s*x\s*2", combo))
    has_hdmi21 = bool(re.search(r"hdmi\s*2\.1", combo)) or is_oled or (rw >= 3840 and hz >= 120)
    has_dp = not bool(re.search(r"vga", combo) and "displayport" not in combo and "dp" not in combo)
    has_height = bool(re.search(r"ajuste\s*de\s*altura|ergon[ôo]mic|pivot", combo)) or (is_oled or (hz >= 180 and rw >= 2560))

    extras = []
    if is_oled:
        extras.append(tech_label)
    if is_miniled:
        extras.append("Mini-LED Local Dimming")
    if has_usbc:
        extras.append(f"USB-C {usbc_w}W PD" if usbc_w >= 15 else "USB-C Vídeo")
    if re.search(r"\bkvm\b", combo):
        extras.append("KVM")
    if re.search(r"g-?sync", combo):
        extras.append("G-Sync Compatible")
    if re.search(r"freesync", combo):
        extras.append("FreeSync")
    if re.search(r"webos|tizen|smart", combo):
        extras.append("Smart OS + Controle")

    return {
        "coating": "Semi-Glossy Anti-Reflexo" if is_qdoled else "Matte Anti-Reflexo",
        "sdr_peak_nits": sdr_nits,
        "sdr_min_nits": 25 if is_oled else 38,
        "hdr_peak_nits": hdr_nits,
        "hdr_10_nits": int(hdr_nits * 0.55) if is_oled else hdr_nits,
        "hdr_100_nits": sdr_nits,
        "hdr_cert": hdr_cert,
        "abl_aggressiveness": "Moderado" if is_oled else "Nenhum (LCD)",
        "contrast_native": contrast_s,
        "contrast_ratio_num": contrast_num,
        "gamut_srgb_pct": srgb_pct,
        "gamut_dci_p3_pct": dci_p3,
        "gamut_adobe_rgb_pct": adobe_pct,
        "gamut_rec2020_pct": rec2020_pct,
        "color_depth_bits": "10-bit" if (is_oled or rw >= 2560) else "8-bit",
        "factory_calibrated": bool(is_oled or is_ips_black or "calman" in combo or "pantone" in combo),
        "delta_e_srgb_avg": 1.6 if is_oled else (1.9 if rw >= 2560 else 2.6),
        "delta_e_max": 3.4 if is_oled else 4.8,
        "srgb_clamp_mode": bool(is_oled or rw >= 2560 or hz >= 165),
        "calibration_notes": "Especificações derivadas da ficha oficial do modelo e classe do painel.",
        "motion_clarity_score": round(motion, 1),
        "overshoot_level": "Mínimo (~0%)" if is_oled else ("Moderado (VA)" if is_va else "Baixo"),
        "input_lag_native_ms": 1.9 if is_oled else round(max(2.0, min(11.0, 620.0 / max(60, hz))), 1),
        "input_lag_60hz_ms": 8.0 if is_oled else 9.5,
        "vrr_support": bool(hz >= 75 or is_oled or "sync" in combo),
        "vrr_formats": f"FreeSync / Adaptive-Sync (48–{hz}Hz)" if hz >= 75 else "Fixo / Básico",
        "vrr_min_hz": 48,
        "vrr_max_hz": hz,
        "lfc_support": bool(hz >= 120),
        "vrr_flicker": "Moderado (OLED)" if is_oled else ("Leve-Moderado (VA)" if is_va else "Nenhum"),
        "bfi_strobing": "Sim" if re.search(r"\b(elmb|mbr|dyac|mprt)\b", combo) else "Não",
        "dsc_required": "Sim em DP 1.4" if (rw >= 3840 and hz >= 160) or (rw >= 2560 and hz >= 300) else "Não",
        "subpixel_layout": subpix,
        "text_fringing": fringe,
        "text_clarity_score": text_sc,
        "flicker_free": True,
        "low_blue_light": True,
        "reflection_handling": "Regular sob luz forte" if is_qdoled else "Bom (Matte Anti-Reflexo)",
        "viewing_angle_h": 170 if is_tn else 178,
        "viewing_angle_v": 160 if is_tn else 178,
        "viewing_angle_score": view_score,
        "viewing_angle_notes": view_note,
        "panel_quality_score": panel_q,
        "build_quality_score": 8.4 if is_oled else 7.6,
        "cooling_type": "Dissipador OLED Passivo" if is_oled else "Convencional LCD",
        "qc_notes": "Painel auto-emissivo com pretos absolutos." if is_oled else (
            "Mini-LED combina ótimo HDR com imunidade a burn-in." if is_miniled else "Painel LCD confiável e livre de burn-in."
        ),
        "burn_in_risk": burn_risk,
        "burn_in_risk_score": burn_sc,
        "burn_in_history": burn_hist,
        "warranty_years": 2 if is_oled else 1,
        "burn_in_warranty_years": 2 if is_oled else 0,
        "burn_in_protections": ["Pixel Shift", "Pixel Refresh"] if is_oled else ["Imune a Burn-In (LCD)"],
        "power_sdr_w": p_sdr,
        "power_hdr_max_w": p_hdr,
        "power_standby_w": 0.5,
        "has_speakers": has_spkr,
        "speaker_watts": "Estéreo integrado" if has_spkr else "Não possui",
        "speaker_quality_score": 5.0 if has_spkr else 0.0,
        "audio_notes": "Caixas básicas integradas." if has_spkr else "Sem alto-falantes (saída P2 usual).",
        "hdmi_ports": "2x HDMI 2.1" if has_hdmi21 else "1–2x HDMI 2.0",
        "dp_ports": "1x DisplayPort 1.4" if has_dp else "Não / Verificar ficha",
        "usbc_pd_w": usbc_w,
        "usb_hub_ports": 2 if (is_oled or usbc_w >= 65) else 0,
        "has_kvm": bool(re.search(r"\bkvm\b", combo)),
        "has_pip_pbp": bool(is_oled or rw >= 3440),
        "has_height_adjust": has_height,
        "has_pivot": bool(has_height and (rw / max(1, rh)) < 2.0),
        "has_swivel": bool(has_height),
        "vesa_mount": "100x100 mm",
        "weight_kg": round(3.8 + max(0, inches - 24) * 0.28, 1),
        "smart_os": "webOS" if "webos" in combo else ("Tizen OS" if "tizen" in combo else "Não"),
        "extra_features": extras[:7] or ["VESA 100x100", "Anti-Reflexo"],
    }


def enrich_monitor(raw):
    name = _clean_monitor_title(raw.get("name") or raw.get("slug") or "")
    low = name.lower()
    attrs = raw.get("attrs") or {}
    price_brl = float(raw.get("price_brl") or 0)
    history = raw.get("history") or []
    c_code = raw.get("model_code") or _extract_canonical_code(name, raw.get("offer_url") or "")

    curated_key = c_code
    if curated_key not in MONITOR_CURATED_SPECS and curated_key in CURATED_FALLBACK_ALIAS:
        curated_key = CURATED_FALLBACK_ALIAS[curated_key]
    cur = MONITOR_CURATED_SPECS.get(curated_key)

    brand = (cur and cur.get("brand")) or _detect_brand(name, attrs=attrs, manufacturer_name=raw.get("manufacturer") or "")
    inches, rw, rh, res_lbl, aspect, ppi = _parse_resolution_and_size(name, attrs=attrs)
    hz, dual_mode, dual_hz, curve = _parse_hz_and_curve(name, attrs=attrs, url=raw.get("offer_url") or "")
    p_fam, p_sub, is_tandem, is_miniled = _infer_panel_from_text(name, brand=brand)

    if cur:
        spec_conf = "verified_curated"
        prof = dict(cur)
        if c_code in CURATED_ALIAS_OVERRIDES:
            prof.update(CURATED_ALIAS_OVERRIDES[c_code])
            brand = prof.get("brand") or brand
        inches = prof.get("screen_inches", inches)
        rw = prof.get("resolution_w", rw)
        rh = prof.get("resolution_h", rh)
        res_lbl = prof.get("resolution_label", res_lbl)
        aspect = prof.get("aspect_ratio", aspect)
        ppi = int(round(math.sqrt(rw * rw + rh * rh) / max(10.0, inches)))
        hz = prof.get("refresh_hz", hz)
        dual_mode = prof.get("dual_mode", dual_mode)
        dual_hz = prof.get("dual_mode_hz", dual_hz)
        curve = prof.get("curvature", curve)
        p_fam = prof.get("panel_family", p_fam)
        p_sub = prof.get("panel_subtype", p_sub)
        is_tandem = bool(prof.get("is_tandem", p_sub in ("tandem_woled", "tandem_oled", "tandem_qd_oled")))
        is_miniled = bool(prof.get("is_miniled", p_sub in ("ips_miniled", "va_miniled")))
    else:
        spec_conf = "official_estimated"
        v_ov = dict(VERIFIED_BASIC_SPECS.get(c_code) or {})
        if v_ov:
            inches = v_ov.get("screen_inches", inches)
            rw = v_ov.get("resolution_w", rw)
            rh = v_ov.get("resolution_h", rh)
            res_lbl = v_ov.get("resolution_label", res_lbl)
            aspect = v_ov.get("aspect_ratio", aspect)
            ppi = int(round(math.sqrt(rw * rw + rh * rh) / max(10.0, inches)))
            hz = v_ov.get("refresh_hz", hz)
            curve = v_ov.get("curvature", curve)
            p_sub = v_ov.get("panel_subtype", p_sub)
            is_miniled = bool(v_ov.get("is_miniled", p_sub in ("ips_miniled", "va_miniled")))
            if p_sub in ("tandem_woled", "tandem_oled", "tandem_qd_oled", "qd_oled", "mla_woled", "woled", "oled"):
                p_fam = "OLED"
            else:
                p_fam = "LCD"
        if not v_ov and not attrs and hz == 75 and not re.search(r"\b75\s*hz\b", low):
            prev_hz = int(raw.get("_prev_refresh_hz") or 0)
            if 60 <= prev_hz <= 720 and prev_hz != 75:
                hz = prev_hz
        prof = _baseline_profile_for_panel(p_fam, p_sub, hz, inches, rw, rh, ppi, is_miniled, is_tandem, low, attrs)
        if v_ov:
            prof.update(v_ov)
            prof["vrr_max_hz"] = hz
            prof["lfc_support"] = hz >= 120

    _, default_tech_lbl = PANEL_TECH_META.get(p_sub, (p_fam, p_sub.upper()))
    panel_tech_label = prof.get("panel_tech_label") or default_tech_lbl

    # Category classification for grouping
    if p_fam == "OLED" and (rw >= 3840 or inches >= 34):
        cat = "oled_flagship"
    elif p_fam == "OLED":
        cat = "oled_esports"
    elif is_miniled:
        cat = "miniled_hdr"
    elif (rw >= 3840 and hz <= 120) or p_sub == "ips_black" or "proart" in low or "ultrasharp" in low:
        cat = "office_pro"
    elif rw >= 2560 or hz >= 240:
        cat = "gamer_qhd_4k"
    else:
        cat = "gamer_fhd_budget"

    reviews = list(prof.get("reviews") or [])
    if not any("rtings.com" in (r.get("url") or "") for r in reviews):
        reviews.append({
            "source": "RTINGS (Busca)",
            "status": "Consultar",
            "rating_tier": "Banco de Reviews",
            "summary": "Consultar testes de laboratório completos no portal RTINGS.",
            "url": _rtings_search_url(f"{brand} {c_code or name[:32]}"),
        })
    if not any("displayspecifications.com" in (r.get("url") or "") for r in reviews):
        reviews.append({
            "source": "DisplaySpecs",
            "status": "Ficha Técnica",
            "rating_tier": "Banco de Painéis",
            "summary": "Consultar matriz do fabricante, subpixel e dimensões VESA no DisplaySpecifications.",
            "url": _displayspec_search_url(c_code or f"{brand} {inches} {hz}Hz"),
        })

    price_stats = _recompute_monitor_price_stats(price_brl, history)

    slug = raw.get("slug") or ""
    if not slug:
        slug_base = f"monitor-{brand}-{c_code or name[:48]}".lower()
        slug = re.sub(r"[^a-z0-9]+", "-", slug_base).strip("-")
    slug = re.sub(r"^(?:monitor-)+", "monitor-", slug.lower()).strip("-")[:72].rstrip("-")

    return {
        "slug": slug,
        "model_code": c_code,
        "zoom_product_id": str(raw.get("zoom_product_id") or ""),
        "kabum_code": str(raw.get("kabum_code") or ""),
        "name": name,
        "brand": brand,
        "line": prof.get("line") or ("UltraGear" if "ultragear" in low else ("Odyssey" if "odyssey" in low else "")),
        "category": cat,
        "source": raw.get("source") or "kabum",
        "spec_confidence": spec_conf,
        "price_brl": round(price_brl, 2),
        "regular_price_brl": round(float(raw.get("regular_price_brl") or price_brl), 2),
        "store_name": raw.get("store_name") or "Loja BR",
        "offer_url": raw.get("offer_url") or "",
        "image_url": raw.get("image_url") or "",
        "num_parcels": int(raw.get("num_parcels") or 10),
        "total_parceled_brl": round(max(price_brl, float(raw.get("total_parceled_brl") or price_brl)), 2),
        # Panel & Quality
        "panel_family": p_fam,
        "panel_subtype": p_sub,
        "panel_tech_label": panel_tech_label,
        "is_oled": p_fam == "OLED",
        "is_lcd": p_fam == "LCD",
        "is_miniled": is_miniled,
        "is_tandem": is_tandem,
        "local_dimming_zones": prof.get("local_dimming_zones", 0),
        "coating": prof.get("coating", "Matte Anti-Reflexo"),
        "panel_quality_score": prof.get("panel_quality_score", 80),
        "qc_notes": prof.get("qc_notes", ""),
        "build_quality_score": prof.get("build_quality_score", 8.0),
        "cooling_type": prof.get("cooling_type", "Convencional"),
        # Size & Resolution
        "screen_inches": float(inches),
        "aspect_ratio": aspect,
        "resolution_w": int(rw),
        "resolution_h": int(rh),
        "resolution_label": res_lbl,
        "ppi": int(ppi),
        "curvature": curve,
        # Motion, FPS & VRR
        "refresh_hz": int(hz),
        "dual_mode": dual_mode,
        "dual_mode_hz": int(dual_hz or 0),
        "response_gtg_ms": float(prof.get("response_gtg_ms", 1.0)),
        "motion_clarity_score": float(prof.get("motion_clarity_score", 7.8)),
        "overshoot_level": prof.get("overshoot_level", "Baixo"),
        "input_lag_native_ms": float(prof.get("input_lag_native_ms", 4.0)),
        "input_lag_60hz_ms": float(prof.get("input_lag_60hz_ms", 9.0)),
        "vrr_support": bool(prof.get("vrr_support", True)),
        "vrr_formats": prof.get("vrr_formats", "Adaptive-Sync"),
        "vrr_min_hz": int(prof.get("vrr_min_hz", 48)),
        "vrr_max_hz": int(prof.get("vrr_max_hz", hz)),
        "lfc_support": bool(prof.get("lfc_support", hz >= 120)),
        "vrr_flicker": prof.get("vrr_flicker", "Mínimo"),
        "bfi_strobing": prof.get("bfi_strobing", "Não"),
        "dsc_required": prof.get("dsc_required", "Não"),
        # Brightness & HDR
        "contrast_native": prof.get("contrast_native", "~1000:1"),
        "contrast_ratio_num": int(prof.get("contrast_ratio_num", 1000)),
        "sdr_peak_nits": int(prof.get("sdr_peak_nits", 300)),
        "sdr_min_nits": int(prof.get("sdr_min_nits", 35)),
        "hdr_peak_nits": int(prof.get("hdr_peak_nits", 350)),
        "hdr_10_nits": int(prof.get("hdr_10_nits", 350)),
        "hdr_100_nits": int(prof.get("hdr_100_nits", 300)),
        "hdr_cert": prof.get("hdr_cert", "HDR10"),
        "abl_aggressiveness": prof.get("abl_aggressiveness", "Nenhum"),
        # Color Gamut & Accuracy
        "gamut_srgb_pct": float(prof.get("gamut_srgb_pct", 99.0)),
        "gamut_dci_p3_pct": float(prof.get("gamut_dci_p3_pct", 90.0)),
        "gamut_adobe_rgb_pct": float(prof.get("gamut_adobe_rgb_pct", 82.0)),
        "gamut_rec2020_pct": float(prof.get("gamut_rec2020_pct", 65.0)),
        "color_depth_bits": prof.get("color_depth_bits", "8-bit"),
        "factory_calibrated": bool(prof.get("factory_calibrated", False)),
        "delta_e_srgb_avg": float(prof.get("delta_e_srgb_avg", 2.2)),
        "delta_e_max": float(prof.get("delta_e_max", 4.5)),
        "srgb_clamp_mode": bool(prof.get("srgb_clamp_mode", True)),
        "calibration_notes": prof.get("calibration_notes", ""),
        # Text Clarity & Eye Comfort
        "text_clarity_score": float(prof.get("text_clarity_score", 8.0)),
        "subpixel_layout": prof.get("subpixel_layout", "RGB Stripe"),
        "text_fringing": prof.get("text_fringing", "Nenhum"),
        "flicker_free": bool(prof.get("flicker_free", True)),
        "low_blue_light": bool(prof.get("low_blue_light", True)),
        "reflection_handling": prof.get("reflection_handling", "Bom"),
        # Viewing Angles
        "viewing_angle_h": int(prof.get("viewing_angle_h", 178)),
        "viewing_angle_v": int(prof.get("viewing_angle_v", 178)),
        "viewing_angle_score": float(prof.get("viewing_angle_score", 8.0)),
        "viewing_angle_notes": prof.get("viewing_angle_notes", ""),
        # Burn-in & Warranty
        "burn_in_risk": prof.get("burn_in_risk", "Nulo (LCD)"),
        "burn_in_risk_score": int(prof.get("burn_in_risk_score", 100)),
        "burn_in_history": prof.get("burn_in_history", ""),
        "warranty_years": int(prof.get("warranty_years", 1)),
        "burn_in_warranty_years": int(prof.get("burn_in_warranty_years", 0)),
        "burn_in_protections": prof.get("burn_in_protections", []),
        # Power
        "power_sdr_w": int(prof.get("power_sdr_w", 30)),
        "power_hdr_max_w": int(prof.get("power_hdr_max_w", 50)),
        "power_standby_w": float(prof.get("power_standby_w", 0.5)),
        # Audio / Speakers
        "has_speakers": bool(prof.get("has_speakers", False)),
        "speaker_watts": prof.get("speaker_watts", "Não possui"),
        "speaker_quality_score": float(prof.get("speaker_quality_score", 0.0)),
        "audio_notes": prof.get("audio_notes", ""),
        # Connectivity, Ergonomics & Extras
        "hdmi_ports": prof.get("hdmi_ports", "1x HDMI 2.0"),
        "dp_ports": prof.get("dp_ports", "1x DisplayPort 1.4"),
        "usbc_pd_w": int(prof.get("usbc_pd_w", 0)),
        "usb_hub_ports": int(prof.get("usb_hub_ports", 0)),
        "has_kvm": bool(prof.get("has_kvm", False)),
        "has_pip_pbp": bool(prof.get("has_pip_pbp", False)),
        "has_height_adjust": bool(prof.get("has_height_adjust", False)),
        "has_pivot": bool(prof.get("has_pivot", False)),
        "has_swivel": bool(prof.get("has_swivel", False)),
        "vesa_mount": prof.get("vesa_mount", "100x100 mm"),
        "weight_kg": float(prof.get("weight_kg", 5.5)),
        "smart_os": prof.get("smart_os", "Não"),
        "extra_features": prof.get("extra_features", []),
        # Reviews & History
        "reviews": reviews,
        "price_stats": price_stats,
        "history": history,
    }


def _is_valid_monitor_listing(name, price_f, url=""):
    if not name or price_f < 380 or price_f > 35000:
        return False
    low = html.unescape(name).lower().strip()
    if EXCLUDE_NON_MONITOR_RE.search(low):
        return False
    if TINY_MONITOR_RE.search(low):
        return False
    if re.match(r"^monitor\s+[a-z0-9!\s]+,\s*led,\s*\d{2}\s*polegadas$", low):
        return False
    url_low = (url or "").lower()
    if re.search(r"hotel-tv|videowall|smart-monitor-tv[^\n]*-hd-", url_low):
        return False
    # Reject 720p HD-only monitors/TVs (while keeping HDR and Full HD / QHD / UHD / 4K / SDQHD)
    if re.search(r"\bhd\b", low) and not re.search(r"full\s*hd|quad\s*hd|ultra\s*hd|sdqhd|\bfhd\b|\bqhd\b|\buhd\b|\bwqhd\b|\b4k\b|\b2k\b|1080|1440|2160", low):
        return False
    if "monitor" not in low and not url_low.startswith("/monitor"):
        # Allow well-known series even if title starts with ASUS/AOC/LG/BenQ
        if not re.search(r"\b(?:aw\d{4}|u\d{4}qe|p\d{4}[qh]e|xl\d{4}|pg\d{2}|xg\d{2}|mpg\s*\d{3}|mag\s*\d{3}|mo\d{2}q|fo\d{2}u|pa\d{3}|27g[xs]|32g[xs]|39g[xs]|45g[xs])\b", low):
            return False
    return True


def fetch_zoom_monitor_hits():
    def _fetch_shelf(path):
        url = ZOOM_BASE_URL + path
        for attempt in range(3):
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
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                return []
            except Exception:
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                return []
        return []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        all_lists = list(ex.map(_fetch_shelf, ZOOM_MONITOR_SHELVES))

    out = []
    seen_ids = set()
    for hlist in all_lists:
        for h in hlist:
            nm = _clean_monitor_title(h.get("name") or "")
            raw_url = h.get("url") or ""
            try:
                pr = float(h.get("price") or (h.get("bestOffer") or {}).get("price") or 0)
            except (TypeError, ValueError):
                pr = 0.0
            if not _is_valid_monitor_listing(nm, pr, raw_url):
                continue
            sid = str(h.get("sourceId") or "")
            uid = (h.get("seoUrl") or sid or nm).lower()
            if uid in seen_ids:
                continue
            seen_ids.add(uid)
            is_product_page = raw_url.startswith("/monitor/")
            out.append({
                "source": "zoom",
                "zoom_product_id": sid if is_product_page and sid.isdigit() else "",
                "zoom_slug": (h.get("seoUrl") or "").strip().lower(),
                "name": nm,
                "price_brl": round(pr, 2),
                "regular_price_brl": round(pr, 2),
                "offer_url": raw_url if raw_url.startswith("http") else f"{ZOOM_BASE_URL}{raw_url}",
                "image_url": h.get("image") or "",
                "store_name": ((h.get("bestOffer") or {}).get("sellerName") or "Zoom BR"),
                "manufacturer": "",
                "is_product_page": is_product_page,
                "model_code": _extract_canonical_code(nm, raw_url),
            })
    return out


def fetch_kabum_monitor_hits():
    def _fetch_shelf(path):
        url = KABUM_BASE_URL + path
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
        except Exception:
            return []

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        all_lists = list(ex.map(_fetch_shelf, KABUM_MONITOR_SHELVES))

    out = []
    seen_codes = set()
    for plist in all_lists:
        for p in plist:
            if not p or not p.get("available"):
                continue
            kcode = str(p.get("code") or "")
            if not kcode or kcode in seen_codes:
                continue
            nm = _clean_monitor_title(p.get("name") or "")
            try:
                pr = float(p.get("priceWithDiscount") or p.get("price") or 0)
            except (TypeError, ValueError):
                pr = 0.0
            if not _is_valid_monitor_listing(nm, pr, "/computadores/monitores"):
                continue
            seen_codes.add(kcode)
            try:
                old_pr = float(p.get("oldPrice") or p.get("price") or pr)
            except (TypeError, ValueError):
                old_pr = pr
            reg_pr = round(old_pr if old_pr > pr else pr, 2)
            fn = p.get("friendlyName") or ""
            offer_url = f"{KABUM_BASE_URL}/produto/{kcode}/{fn}" if fn else f"{KABUM_BASE_URL}/produto/{kcode}"
            mf = (p.get("manufacturer") or {}).get("name") or ""
            seller = p.get("sellerName") or "KaBuM!"
            m_inst = re.search(r"(\d{1,2})", str(p.get("maxInstallment") or "10"))
            max_inst = int(m_inst.group(1)) if m_inst else 10
            try:
                total_parc = float(p.get("price") or pr)
            except (TypeError, ValueError):
                total_parc = pr
            out.append({
                "source": "kabum",
                "kabum_code": kcode,
                "name": nm,
                "price_brl": round(pr, 2),
                "regular_price_brl": reg_pr,
                "offer_url": offer_url,
                "image_url": p.get("image") or p.get("thumbnail") or "",
                "store_name": "KaBuM!" if "kabum" in seller.lower() else f"{seller} (KaBuM!)",
                "manufacturer": mf,
                "num_parcels": max(1, min(12, max_inst)),
                "total_parceled_brl": round(total_parc, 2),
                "model_code": _extract_canonical_code(nm, offer_url),
            })
    return out


def _fetch_zoom_detail_and_history(cand):
    pid = cand.get("zoom_product_id") or ""
    url = cand.get("offer_url") or ""
    attrs = {}
    img_url = cand.get("image_url") or ""
    store_name = cand.get("store_name") or "Zoom BR"
    num_parcels = int(cand.get("num_parcels") or 10)
    total_parc = float(cand.get("total_parceled_brl") or cand.get("price_brl") or 0)
    ph_days = []

    if url and "zoom.com.br/monitor/" in url:
        for attempt in range(3):
            try:
                html_str = urllib.request.urlopen(urllib.request.Request(url, headers=SCRAPER_HEADERS), timeout=12).read().decode("utf-8", errors="ignore")
                m = re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', html_str, re.S)
                if m:
                    d = json.loads(m.group(1))
                    props = d.get("props", {})
                    redux = props.get("initialReduxState", {})
                    if not pid:
                        pid = str(props.get("pageProps", {}).get("page", {}).get("productID") or "")
                    prod_root = redux.get("products", {}).get("product", {}) or {}
                    attrs = _flatten_zoom_attributes(prod_root.get("attributes"))
                    best_offer = redux.get("offers", {}).get("bestOffer") or {}
                    if best_offer.get("sellerName") and not cand.get("prefer_kabum_offer"):
                        store_name = best_offer["sellerName"]
                    if best_offer.get("numParcels") and not cand.get("prefer_kabum_offer"):
                        num_parcels = int(best_offer["numParcels"])
                    if best_offer.get("totalParceledValue") and not cand.get("prefer_kabum_offer"):
                        total_parc = float(best_offer["totalParceledValue"])
                    if not img_url and prod_root.get("images"):
                        img_url = prod_root["images"][0]
                    ph_map = redux.get("priceHistory", {}).get("priceHistory", {})
                    ph_entry = ph_map.get(pid) or (list(ph_map.values())[0] if ph_map else {})
                    ph_days = ph_entry.get("days") or []
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                break
            except Exception:
                if attempt < 2:
                    time.sleep(1.0 * (attempt + 1))
                    continue
                break

    ph_12m = fetch_zoom_12m_history(pid) if pid else []
    cand["zoom_product_id"] = pid
    cand["attrs"] = attrs
    cand["image_url"] = img_url or cand.get("image_url") or ""
    cand["store_name"] = store_name
    cand["num_parcels"] = num_parcels
    cand["total_parceled_brl"] = round(max(float(cand.get("price_brl") or 0), total_parc), 2)
    cand["_raw_hist_rows"] = (ph_12m or []) + (ph_days or [])
    return cand


TELEGRAM_MONITOR_CHANNELS = [
    "benchpromos",
    "ofertasadrenaline",
    "peperaiohardware",
    "iskandarsouza",
    "nerdofertas",
]

TELEGRAM_MONITOR_QUERIES = [
    "monitor pichau",
    "monitor mancer",
    "monitor superframe",
    "pgo27qfs",
    "pgo32ufs",
    "superframe cyber",
    "cepheus oled",
    "27gx790b",
    "xiaomi g pro",
    "corsair xeneon",
    "pg27qft1b",
    "pg27qft2a",
    "quantum x",
    "athen v3h",
]


def _parse_brl_price_from_tg(text):
    for m in re.finditer(r"r\$\s*([\d.]{2,7}(?:,\d{1,2})?)", text, re.I):
        prefix = text[max(0, m.start() - 24):m.start()].lower()
        if re.search(r"(?:\d{1,2}\s*x\s*(?:de\s*)?|cupom\s*(?:de\s*)?|desconto\s*(?:de\s*)?|off\s*)$", prefix):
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
            if 380.0 <= pr <= 25000.0:
                return round(pr, 2)
        except ValueError:
            continue
    return 0.0


def fetch_telegram_monitor_hits():
    """Fetch public Telegram BR promo references for stores blocked by Cloudflare (Pichau/Terabyte/white-label)."""
    tasks = [(ch, q) for ch in TELEGRAM_MONITOR_CHANNELS for q in TELEGRAM_MONITOR_QUERIES]
    today_dt = datetime.now()

    def _fetch_one(arg):
        ch, q = arg
        url = f"https://t.me/s/{ch}?q={urllib.parse.quote_plus(q)}"
        req = urllib.request.Request(url, headers=SCRAPER_HEADERS)
        try:
            html_str = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")
        except Exception:
            return []
        blocks = re.split(r'data-post="', html_str)[1:]
        items = []
        for blk in blocks:
            pid = blk.split('"', 1)[0]
            m_dt = re.search(r'datetime="(\d{4}-\d{2}-\d{2})', blk)
            if not m_dt:
                continue
            seen_date = m_dt.group(1)
            try:
                age_days = (today_dt - datetime.strptime(seen_date, "%Y-%m-%d")).days
            except ValueError:
                continue
            if age_days < -1 or age_days > 480:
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
            body = re.sub(r"[ \t]+", " ", body)
            body = re.sub(r"\n{2,}", "\n", body).strip()
            low_body = body.lower()

            if "lista de op" in low_body or re.search(r"cupom\s+para\s+toda", low_body):
                continue

            # Title sits before the price / CTA markers
            head = re.split(
                r"(?:\br\$\s*\d|💰|💵|💸|\bcompre\s+aqui\b|\blink\s*(?:do\s*produto)?\b|#an[úu]ncio|\n)",
                body,
                maxsplit=1,
                flags=re.I,
            )[0]
            head = re.sub(r"[➡️➡🆘⭐⭐️🔥📣🇧🇷📍✅⚠️🚨💎🟣🎮📺]+", " ", head)
            head = re.sub(r"^\s*(?:lan[çc]amento!?|baixou!?|pre[çc]o!?|oferta!?|#\w+)\s*[:\-–]*\s*", "", head, flags=re.I)
            clean_title = _clean_monitor_title(head)
            if len(clean_title) < 14 or "monitor" not in clean_title.lower():
                continue

            pr = _parse_brl_price_from_tg(body[:400])
            if not pr or not _is_valid_monitor_listing(clean_title, pr, ""):
                continue
            if EXCLUDE_NON_MONITOR_RE.search(body[:220]) or TINY_MONITOR_RE.search(body[:220]):
                continue

            code = _extract_canonical_code(f"{clean_title} {body[:160]}", links[0] if links else "")
            has_target_brand = bool(re.search(r"\b(?:pichau|mancer|superframe)\b", clean_title, re.I))
            has_sz_hz = bool(re.search(r"\b(?:2[1-9]|[3-4]\d)\s*(?:\"|''|pol)", clean_title, re.I) and re.search(r"\b\d{2,3}\s*hz\b", clean_title, re.I))
            if not code and not (has_target_brand and has_sz_hz):
                continue

            is_special = (code in MONITOR_CURATED_SPECS) or bool(re.search(r"\b(?:oled|mini-?\s*led)\b", clean_title, re.I))
            if age_days > (480 if is_special else 240):
                continue

            probe_store = f"{clean_title} {links[0] if links else ''} {body[:200]}".lower()
            if "pichau" in probe_store or "mancer" in probe_store:
                st_lbl = "Pichau"
            elif "superframe" in probe_store or "terabyte" in probe_store:
                st_lbl = "Terabyte"
            elif "husky" in probe_store or "kbm" in probe_store or "kabum" in probe_store:
                st_lbl = "KaBuM!"
            else:
                st_lbl = "Promo BR"

            items.append({
                "source": "telegram_ref",
                "seen_date": seen_date,
                "name": clean_title,
                "price_brl": pr,
                "regular_price_brl": pr,
                "offer_url": links[0] if links else f"https://t.me/{pid}",
                "image_url": "",
                "store_name": f"{st_lbl} (ref. {seen_date[5:7]}/{seen_date[:4]})",
                "manufacturer": "",
                "is_product_page": False,
                "model_code": code,
            })
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        batches = list(ex.map(_fetch_one, tasks))

    # Deduplicate same (model_code/name, seen_date), keeping lowest valid price per day
    by_day = {}
    for batch in batches:
        for it in batch:
            k_id = it["model_code"] or re.sub(r"[^a-z0-9]+", "", it["name"].lower())[:38]
            k = (k_id, it["seen_date"])
            if k not in by_day or it["price_brl"] < by_day[k]["price_brl"]:
                by_day[k] = it
    return list(by_day.values())


def _merge_monitor_candidates(zoom_hits, kabum_hits, existing_monitors=None, tg_hits=None):
    groups = {}
    all_raw = zoom_hits + kabum_hits + (tg_hits or [])
    for h in all_raw:
        code = h.get("model_code") or ""
        if code:
            gkey = f"code:{code}"
        else:
            norm = re.sub(r"[^a-z0-9]+", "", h["name"].lower())[:38]
            gkey = f"name:{norm}"
        groups.setdefault(gkey, []).append(h)

    prev_hist_map = {}
    prev_code_hist = {}
    prev_hz_map = {}
    prev_code_hz = {}
    for pm in (existing_monitors or []):
        if pm.get("history"):
            if pm.get("slug"):
                prev_hist_map[pm["slug"]] = pm["history"]
            if pm.get("model_code"):
                prev_code_hist[pm["model_code"]] = pm["history"]
        try:
            phz = int(pm.get("refresh_hz") or 0)
        except (TypeError, ValueError):
            phz = 0
        if 60 <= phz <= 720:
            if pm.get("slug"):
                prev_hz_map[pm["slug"]] = phz
            if pm.get("model_code"):
                prev_code_hz[pm["model_code"]] = phz

    merged = []
    for gkey, items in groups.items():
        live_items = [it for it in items if it.get("source") != "telegram_ref"]
        tg_items = [it for it in items if it.get("source") == "telegram_ref"]
        if live_items:
            prices = sorted(it["price_brl"] for it in live_items if it.get("price_brl", 0) > 0)
            if not prices:
                continue
            low_p = prices[0]
            sane = [it for it in live_items if it["price_brl"] <= low_p * 2.1]
            best = sorted(sane or live_items, key=lambda x: (x["price_brl"], 0 if x["source"] == "zoom" else 1))[0]
        elif tg_items:
            best = sorted(tg_items, key=lambda x: x.get("seen_date") or "", reverse=True)[0]
            latest_dt = best.get("seen_date") or ""
            same_day = [it for it in tg_items if it.get("seen_date") == latest_dt]
            best = sorted(same_day, key=lambda x: x["price_brl"])[0]
        else:
            continue

        zoom_match = next((x for x in live_items if x.get("zoom_product_id")), None)
        kb_match = next((x for x in live_items if x.get("kabum_code")), None)

        cand = dict(best)
        cand["prefer_kabum_offer"] = best["source"] == "kabum"
        if zoom_match and best["source"] != "zoom":
            cand["zoom_product_id"] = zoom_match["zoom_product_id"]
            cand["zoom_url_for_hist"] = zoom_match["offer_url"]
            if not cand.get("image_url"):
                cand["image_url"] = zoom_match.get("image_url") or ""
        if zoom_match and kb_match:
            cand["source"] = "zoom+kabum"
        if kb_match and not cand.get("kabum_code"):
            cand["kabum_code"] = kb_match["kabum_code"]
        cand["_tg_hist_rows"] = [
            {"date": it["seen_date"], "price": it["price_brl"], "store": it.get("store_name") or "Promo BR"}
            for it in tg_items if it.get("seen_date")
        ]

        # Clean slug (ASCII accent-folded, prevent double monitor-monitor- prefix)
        code = cand.get("model_code") or ""
        brand_probe = _detect_brand(cand["name"], manufacturer_name=cand.get("manufacturer") or "")
        if code:
            slug_raw = f"monitor-{brand_probe}-{code}"
        else:
            slug_raw = cand.get("zoom_slug") or f"monitor-{cand['name'][:52]}"
        slug_ascii = unicodedata.normalize("NFKD", slug_raw).encode("ascii", "ignore").decode("ascii").lower()
        clean_slug = re.sub(r"[^a-z0-9]+", "-", slug_ascii).strip("-")
        clean_slug = re.sub(r"^(?:monitor-)+", "monitor-", clean_slug)
        if not clean_slug.startswith("monitor-"):
            clean_slug = f"monitor-{clean_slug}"
        cand["slug"] = clean_slug[:72].rstrip("-")
        cand["_prev_history"] = prev_hist_map.get(cand["slug"]) or (prev_code_hist.get(code) if code else None) or []
        cand["_prev_refresh_hz"] = int(prev_hz_map.get(cand["slug"]) or (prev_code_hz.get(code) if code else 0) or 0)
        merged.append(cand)

    # Prioritize curated, OLED, Mini-LED, live store listings, high-Hz/brand models up to 300
    def _rank_key(c):
        code = c.get("model_code") or ""
        is_cur = code in MONITOR_CURATED_SPECS or code in CURATED_FALLBACK_ALIAS or code in VERIFIED_BASIC_SPECS
        nm = c["name"].lower()
        is_ol = "oled" in nm
        is_ml = bool(re.search(r"mini-?\s*led", nm))
        is_live = c.get("source") != "telegram_ref"
        has_zoom_pid = bool(c.get("zoom_product_id"))
        b_lbl = _detect_brand(c["name"], manufacturer_name=c.get("manufacturer") or "")
        is_priority = b_lbl in ("Pichau", "Mancer", "SuperFrame", "ASRock") or bool(re.search(r"\b(?:1[468]0|2[0458]0|3[016]0|4[08]0|5[024]0|600)\s*hz|qhd|wqhd|4k|uhd|5k2k\b", nm))
        known_b = b_lbl != "Monitor BR"
        return (
            0 if is_cur else 1,
            0 if is_ol else (1 if is_ml else 2),
            0 if is_live else 1,
            0 if has_zoom_pid else 1,
            0 if is_priority else 1,
            0 if known_b else 1,
            -c["price_brl"],
        )

    merged.sort(key=_rank_key)
    return merged[:300]


def build_monitors_catalog(existing_monitors=None):
    print("Fetching live Brazilian monitor catalog from Zoom BR, Kabum BR & Telegram Refs...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        f_zoom = ex.submit(fetch_zoom_monitor_hits)
        f_kb = ex.submit(fetch_kabum_monitor_hits)
        f_tg = ex.submit(fetch_telegram_monitor_hits)
        zoom_hits = f_zoom.result()
        kabum_hits = f_kb.result()
        tg_hits = f_tg.result()

    print(f"Fetched {len(zoom_hits)} Zoom, {len(kabum_hits)} Kabum & {len(tg_hits)} Telegram ref monitor listings.")
    candidates = _merge_monitor_candidates(zoom_hits, kabum_hits, existing_monitors=existing_monitors, tg_hits=tg_hits)
    print(f"Deduplicated into {len(candidates)} unique monitor models. Fetching 12-month histories & details...")

    # Temporarily point detail URL if zoom hist URL comes from paired zoom listing
    def _worker(cand):
        fetch_cand = dict(cand)
        if cand.get("zoom_url_for_hist"):
            # Only fetch zoom attributes/history from zoom_url_for_hist, keep kabum best price/offer
            tmp = dict(cand)
            tmp["offer_url"] = cand["zoom_url_for_hist"]
            tmp = _fetch_zoom_detail_and_history(tmp)
            fetch_cand["zoom_product_id"] = tmp.get("zoom_product_id") or cand.get("zoom_product_id")
            fetch_cand["attrs"] = tmp.get("attrs") or {}
            fetch_cand["_raw_hist_rows"] = tmp.get("_raw_hist_rows") or []
            if not fetch_cand.get("image_url"):
                fetch_cand["image_url"] = tmp.get("image_url") or ""
        elif cand.get("zoom_product_id") or "zoom.com.br/monitor/" in (cand.get("offer_url") or ""):
            fetch_cand = _fetch_zoom_detail_and_history(fetch_cand)
        else:
            fetch_cand["attrs"] = {}
            fetch_cand["_raw_hist_rows"] = []

        price_brl = float(fetch_cand.get("price_brl") or 0)
        floor_valid = max(320.0, price_brl * 0.35) if price_brl > 0 else 320.0
        hist_by_date = {}
        for h in (fetch_cand.get("_prev_history") or []):
            d_str = str(h.get("date") or "")[:10]
            try:
                pv = float(h.get("price") or 0)
            except (TypeError, ValueError):
                pv = 0.0
            if d_str and pv >= floor_valid:
                hist_by_date[d_str] = {"date": d_str, "price": round(pv, 2), "store": h.get("store") or "zoom"}
        for h in (fetch_cand.get("_tg_hist_rows") or []):
            d_str = str(h.get("date") or "")[:10]
            try:
                pv = float(h.get("price") or 0)
            except (TypeError, ValueError):
                pv = 0.0
            if d_str and pv >= floor_valid:
                cur_pt = hist_by_date.get(d_str)
                if not cur_pt or pv < cur_pt["price"]:
                    hist_by_date[d_str] = {"date": d_str, "price": round(pv, 2), "store": h.get("store") or "Promo BR"}
        for h in (fetch_cand.get("_raw_hist_rows") or []):
            d_str = str(h.get("date") or "")[:10]
            try:
                pv = float(h.get("price") or 0)
            except (TypeError, ValueError):
                pv = 0.0
            if d_str and pv >= floor_valid:
                hist_by_date[d_str] = {"date": d_str, "price": round(pv, 2), "store": "zoom"}

        today_str = datetime.now().strftime("%Y-%m-%d")
        if fetch_cand.get("source") != "telegram_ref" and price_brl >= floor_valid:
            cur_pt = hist_by_date.get(today_str)
            if not cur_pt or price_brl < cur_pt["price"]:
                hist_by_date[today_str] = {"date": today_str, "price": round(price_brl, 2), "store": fetch_cand.get("store_name") or "Loja BR"}

        fetch_cand["history"] = sorted(hist_by_date.values(), key=lambda x: x["date"])[-600:]
        return enrich_monitor(fetch_cand)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        monitors = [m for m in ex.map(_worker, candidates) if m and m.get("price_brl", 0) >= 380]

    # Ensure unique model_code & slugs across final output (disambiguate distinct models if truncated slug collides)
    by_code_seen = {}
    deduped_monitors = []
    for m in monitors:
        mc = m.get("model_code") or ""
        if mc:
            if mc in by_code_seen:
                prev = by_code_seen[mc]
                if m["price_brl"] < prev["price_brl"]:
                    by_code_seen[mc] = m
                continue
            by_code_seen[mc] = m
        else:
            deduped_monitors.append(m)
    monitors = list(by_code_seen.values()) + deduped_monitors

    by_slug = {}
    for m in monitors:
        sl = m["slug"]
        if sl not in by_slug:
            by_slug[sl] = m
        elif (by_slug[sl].get("model_code") or "") == (m.get("model_code") or ""):
            if m["price_brl"] < by_slug[sl]["price_brl"]:
                by_slug[sl] = m
        else:
            idx_s = 2
            while f"{sl[:69]}-{idx_s}" in by_slug:
                idx_s += 1
            m["slug"] = f"{sl[:69]}-{idx_s}"
            by_slug[m["slug"]] = m
    final_list = sorted(by_slug.values(), key=lambda x: (0 if x["is_oled"] else (1 if x["is_miniled"] else 2), -x["refresh_hz"], x["price_brl"]))
    print(f"Built {len(final_list)} monitors successfully.")
    return final_list


def refresh_live_monitor_prices(db):
    """Fast live price refresh (~2-3s) using Zoom + Kabum shelf listings without re-fetching detail pages."""
    monitors = db.get("monitors") or []
    if not monitors:
        return 0, 0
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            fz = ex.submit(fetch_zoom_monitor_hits)
            fk = ex.submit(fetch_kabum_monitor_hits)
            all_hits = fz.result() + fk.result()
    except Exception:
        return 0, 0

    best_by_code = {}
    best_by_kcode = {}
    for h in all_hits:
        pr = float(h.get("price_brl") or 0)
        if pr < 380:
            continue
        c = h.get("model_code")
        if c and (c not in best_by_code or pr < best_by_code[c]["price_brl"]):
            best_by_code[c] = h
        kc = h.get("kabum_code")
        if kc and (kc not in best_by_kcode or pr < best_by_kcode[kc]["price_brl"]):
            best_by_kcode[kc] = h

    today_str = datetime.now().strftime("%Y-%m-%d")
    updated = 0
    dropped = 0
    for mon in monitors:
        hit = best_by_code.get(mon.get("model_code") or "") or best_by_kcode.get(mon.get("kabum_code") or "")
        if not hit:
            continue
        new_p = float(hit.get("price_brl") or 0)
        old_p = float(mon.get("price_brl") or 0)
        if new_p < 380 or (old_p > 0 and (new_p < old_p * 0.40 or new_p > old_p * 2.0)):
            continue
        if old_p > 0 and new_p < old_p * 0.99:
            dropped += 1
        mon["price_brl"] = round(new_p, 2)
        mon["total_parceled_brl"] = round(max(new_p, float(hit.get("total_parceled_brl") or mon.get("total_parceled_brl") or new_p)), 2)
        if hit.get("regular_price_brl"):
            mon["regular_price_brl"] = round(float(hit["regular_price_brl"]), 2)
        if hit.get("offer_url"):
            mon["offer_url"] = hit["offer_url"]
        if hit.get("store_name"):
            mon["store_name"] = hit["store_name"]
        hist = mon.get("history")
        if isinstance(hist, list):
            if hist and hist[-1].get("date") == today_str:
                if new_p < float(hist[-1].get("price") or 999999):
                    hist[-1]["price"] = round(new_p, 2)
            else:
                hist.append({"date": today_str, "price": round(new_p, 2), "store": mon.get("store_name") or "Loja BR"})
                if len(hist) > 600:
                    mon["history"] = hist[-600:]
            mon["price_stats"] = _recompute_monitor_price_stats(mon["price_brl"], mon["history"])
        updated += 1
    return updated, dropped


if __name__ == "__main__":
    db_path = os.path.join(BASE_DIR, "data", "hardware_db.json")
    db = {}
    if os.path.exists(db_path):
        with open(db_path, "r", encoding="utf-8") as f:
            db = json.load(f) or {}
    existing = db.get("monitors") or []
    mons = build_monitors_catalog(existing_monitors=existing)
    if mons:
        db["monitors"] = mons
        db["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tmp_path = f"{db_path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, db_path)
        print(f"Saved {len(mons)} monitors into {db_path}")
