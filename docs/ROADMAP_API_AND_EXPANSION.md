# Roadmap: API Integrations & Expansion (Brazil)

**Branch:** `feat/storage-coolers-cases-landed-price`  
**Base:** `main` (commit `52d30c40e`)

This document tracks what is **already implemented without API keys** on this branch, and the exact **API-dependent TODOs** ready to wire once credentials are configured.

---

## ✅ Completed on `feat/storage-coolers-cases-landed-price` (No API Required)

1. **Storage (SSD / NVMe / HDD) catalog & analysis** (`build_extras_scraper.py`)
   - Scrapes KaBuM! + Zoom BR (`90` items saved in `data/hardware_db.json["storages"]`).
   - Parses `interface` (`PCIe 5.0/4.0/3.0 NVMe`, `SATA III`, `HDD SATA`), `pcie_gen`, `form_factor`, `capacity_gb`, `read_mbs`, `nand_type` (`TLC` / `QLC / Variável` / `N/I`), `dram_cache` (`Sim (DRAM)` / `HMB` / `N/I`), `tbw_est`.
   - Flags known controller/NAND swap & low-end QLC drives (`controller_swap_warning`), e.g. Kingston NV2, Crucial P3, WD Green SN350, Kingston A400, ADATA SU630/SU650 (`12` drives currently flagged).
2. **CPU Coolers (Air & Water Coolers)** (`build_extras_scraper.py`)
   - `70` items in `data/hardware_db.json["coolers"]` with `cooler_type`, `radiator_mm`, `tdp_rating_w`, `sockets`, `tdp_w`.
3. **PC Cases (Gabinetes)** (`build_extras_scraper.py`)
   - `66` items in `data/hardware_db.json["cases"]` with `form_factor`, `mobo_support`, `max_gpu_mm`, `max_radiator_mm`, `airflow_type` (`Mesh (Alto Fluxo)` / `Aquário / Vidro` / `Padrão`).
4. **Remessa Conforme Final Landed-Price Estimator** (`mobo_scraper.py:estimate_remessa_conforme_brl`)
   - Attached `estimated_landed_brl`, `estimated_tax_brl`, and `estimated_tax_note` across `gpus`, `cpus`, `rams`, `motherboards`, `storages`, `coolers`, `cases` via `parts_origin_updater.py:enrich_parts_origin_and_trust`.
   - Automatically skips BR stock (`AliExpress (Estoque BR)` confirmed via `estoque br` in `LOCAL_OVERRIDE_RE`) and listings already tagged `Impostos inclusos`.
   - Shown inside `renderMoboOriginInfoHtml()` in `app.js` and exported in CSV/TXT via `app_features.js`.
5. **In-Store / 3P Marketplace Seller Trust Engine (Foundation)** (`mobo_scraper.py:classify_marketplace_seller_trust`)
   - Promotes known vetted BR stores selling *inside* marketplaces (e.g. `Gigantec (KaBuM!)` → `5/5`).
   - Already accepts optional `api_metrics` dict (`positive_pct`, `orders`, `is_official`, `ml_level`, `power_seller_status`, `ship_from_br`) for zero-refactor API wiring later.
6. **PC Builder UI & Compatibility Warnings** (`app.js`)
   - Added searchable catalog selectors & origin/trust boxes for **SSD / Armazenamento**, **Cooler (CPU)**, and **Gabinete** inside `#tab-builder`.
   - Extended `#builder-compat-banner` with:
     - Intel 14th-gen CPU ↔ 600-series chipset (`Z690`/`B660`/`H610`) BIOS update warning.
     - Storage PCIe Gen 5/4 downgrade note + QLC/controller-swap warning.
     - CPU ↔ Cooler TDP headroom (`tdp_rating_w < cpu.tdp * 1.35`).
     - Case ↔ Mobo form factor (`ATX` vs `mATX`-only) and radiator size fit (`radiator_mm > max_radiator_mm`).
     - PSU ↔ peak transient wattage headroom alert.
   - Added `storage`, `cooler`, `case` categories and `estimated_landed_brl` / `estimated_tax_brl` columns to CSV/TXT exports in `app_features.js`.
7. **Scraper Pipeline Integration** (`scraper.py`)
   - Added `build_extras_scraper.build_build_extras_catalog()` with `prev_storages`/`prev_coolers`/`prev_cases` fallback preservation.

---

## ⏳ TODO — Requires Affiliate / Developer API Keys (All Free to Register)

> **Never commit API keys or secrets to git.** Store them in GitHub Actions Secrets and local environment variables only.

### 1. AliExpress Open Platform + Portals (Highest Priority — Free)
- **Status:** ✅ Connector implemented (`sources/aliexpress_api.py`) and wired into `parts_origin_updater.py` (with automatic SSR scraper fallback when keys are unset) and `.github/workflows/update_data.yml`. Just add the 3 credentials below to your local `.env` (see `.env.example`) and GitHub Actions Secrets.
- **Why:** Plain HTTP scraping of `pt.aliexpress.com/w/wholesale-*.html` triggers an anti-bot challenge (`_____tmd_____/punish?x5secdata=...`) after ~12–18 requests, blocking full direct GPU and RAM catalog pulls.
- **Signup:** `portals.aliexpress.com` (Affiliate) + `openservice.aliexpress.com` (Developer App).
- **Env vars / GitHub Secrets to add:**
  - `ALIEXPRESS_APP_KEY`
  - `ALIEXPRESS_APP_SECRET`
  - `ALIEXPRESS_TRACKING_ID`
- **Where integrated:** `sources/aliexpress_api.py` → `parts_origin_updater.py:fetch_aliexpress_direct_parts()` + `_direct_ali_origin_and_trust()`.
- **Seller-trust fields passed into `classify_marketplace_seller_trust(..., api_metrics=...)`:**
  - `positive_pct` ← seller positive feedback % (`evaluate_rate`)
  - `orders` ← `lastest_volume` / completed order count
  - `is_official` ← Official Store / Choice flag
  - `ship_from_br` ← `ship_to_country` / warehouse country == `BR`
- **Data benefit:** Clean JSON for GPUs, CPUs, RAM, Motherboards, and NVMe SSDs in BRL with no anti-bot blocks.

### 2. Mercado Livre Developers + Affiliate Program (Second Priority — Free)
- **Why:** Stable API search & live seller reputation instead of relying only on Telegram promo posts.
- **Signup:** `developers.mercadolivre.com.br` (OAuth app).
- **Env vars / GitHub Secrets to add:**
  - `ML_CLIENT_ID`
  - `ML_CLIENT_SECRET`
  - `ML_REFRESH_TOKEN` (if using user-scoped endpoints)
- **Where to integrate:** New `mercadolivre_api.py` (or inside `parts_origin_updater.py`), merged into `gpus`, `cpus`, `rams`, `motherboards`, `storages`, `coolers`, `cases`.
- **Seller-trust fields to pass into `classify_marketplace_seller_trust(..., api_metrics=...)`:**
  - `ml_level` ← `seller.seller_reputation.level_id` (e.g. `5_green`, `4_light_green`)
  - `power_seller_status` ← `seller.seller_reputation.power_seller_status` (`platinum` / `gold` / `silver`)
  - `orders` ← `seller.seller_reputation.transactions.completed`
  - `is_official` ← presence of `official_store_id`
  - `ship_from_br` ← `international_delivery_mode == "none"` (or non-CBT listing)

### 3. Amazon Associados + PA-API 5.0 (Optional — Free, Sales Gate)
- **Signup:** `associados.amazon.com.br` (requires **3 qualifying sales in 180 days** to unlock/keep PA-API access).
- **Env vars:** `AMAZON_ACCESS_KEY`, `AMAZON_SECRET_KEY`, `AMAZON_PARTNER_TAG` (`region="us-east-1"`, `host="webservices.amazon.com.br"`).
- **Goal:** Pull direct Amazon BR prices & distinguish `"Vendido e entregue por Amazon.com.br"` (`local`, `5/5`) vs 3P international sellers (`Compra Internacional`).

### 4. Shopee Brasil Affiliate GraphQL API (Optional — Free)
- **Signup:** `affiliate.shopee.com.br`.
- **Env vars:** `SHOPEE_APP_ID`, `SHOPEE_SECRET`.
- **Goal:** Pull domestic BR vs international Shopee offers with verified seller rating and sales count.

### 5. Awin / Lomadee (Optional — Monetization Only)
- KaBuM! SSR already works without keys; only needed for affiliate referral links or CSV/XML feeds.

---

## 📋 Future Non-API Enhancements (Nice-to-Have)
- **PSU `12VHPWR` / `12V-2x6` native connector parsing** in `scraper.py` + cross-check with RTX 40/50-series GPUs in `#builder-compat-banner`.
- **GPU length (`mm`) parsing** cross-checked against `case.max_gpu_mm`.
- **Air cooler height (`mm`) parsing** cross-checked against case clearance.
- **Standalone Custo-Benefício tabs / 1v1 comparisons** for **Storage (SSD/NVMe)** (R\$/GB, TLC vs QLC, DRAM vs HMB, TBW).
- **Use `estimated_landed_brl` in Custo-Benefício ranking** (toggle: Preço anunciado vs. Preço estimado c/ Remessa Conforme).

---

## How to Merge This Branch Into `main`
1. Review changes: `git diff main...feat/storage-coolers-cases-landed-price --stat`
2. Ensure `data/alert_config.json` and `data/alert_config_eu.json` stay untouched.
3. Rebase or merge into `main`:
   ```powershell
   git checkout main
   git pull --rebase --autostash origin main
   git merge feat/storage-coolers-cases-landed-price
   git push origin main
   ```
4. Once merged, GitHub Actions will keep refreshing `storages`, `coolers`, and `cases` automatically via `scraper.py`.
