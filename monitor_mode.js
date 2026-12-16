// ============================================================================
// MONITOR_MODE.JS — Deep Monitor Mode for PC & Tech Analyzer
// Covers OLED (Tandem WOLED 4a Ger, MLA+ WOLED, Glossy WOLED, QD-OLED),
// Mini-LED (IPS / Fast-HVA / VA), IPS Black, Fast IPS, Fast VA & TN.
// Tracks Color Gamut, SDR/HDR Nits, Motion/VRR, Subpixel Text Fringing,
// Burn-In History & Warranty, Viewing Angles, Power, Audio & Reviews.
// ============================================================================

const MON_PANEL_CHIPS = [
  { key: 'ALL', label: 'Todos' },
  { key: 'LCD', label: 'LCD (Todos)' },
  { key: 'OLED', label: 'OLED (Todos)' },
  { key: 'MINI_LED', label: 'Mini-LED (Todos)' },
  { key: 'TANDEM', label: 'Tandem (Todos)' },
  { key: 'tandem_woled', label: 'Tandem WOLED' },
  { key: 'qd_oled', label: 'QD-OLED' },
  { key: 'mla_woled', label: 'MLA+ WOLED' },
  { key: 'woled', label: 'WOLED' },
  { key: 'oled', label: 'OLED Genérico' },
  { key: 'tandem_oled', label: 'Tandem OLED' },
  { key: 'tandem_qd_oled', label: 'Tandem QD-OLED' },
  { key: 'ips_miniled', label: 'IPS Mini-LED' },
  { key: 'va_miniled', label: 'VA Mini-LED' },
  { key: 'ips_black', label: 'IPS Black' },
  { key: 'fast_ips', label: 'Fast IPS' },
  { key: 'ips', label: 'IPS' },
  { key: 'fast_va', label: 'Fast VA' },
  { key: 'va', label: 'VA' },
  { key: 'tn', label: 'TN' }
];

const MON_USAGE_PROFILES = {
  mixed: {
    label: 'Equilibrado (Uso Misto)',
    desc: 'Equilibra movimento, HDR, precisão de cor, nitidez de texto, ergonomia e custo.',
    weights: { motion: 0.17, hdr: 0.16, color: 0.14, text: 0.15, contrast: 0.14, angles: 0.08, longevity: 0.09, features: 0.07 }
  },
  competitive_fps: {
    label: 'FPS Competitivo & E-Sports',
    desc: 'Prioriza Hz altíssimos, clareza de movimento, GtG, input lag mínimo e VRR/BFI.',
    weights: { motion: 0.42, hdr: 0.06, color: 0.07, text: 0.08, contrast: 0.08, angles: 0.05, longevity: 0.14, features: 0.10 }
  },
  hdr_gaming: {
    label: 'HDR, Filmes & Single-Player',
    desc: 'Foca em brilho real HDR, contraste infinito/Mini-LED, True Black e DCI-P3/Rec.2020.',
    weights: { motion: 0.16, hdr: 0.30, color: 0.17, text: 0.05, contrast: 0.21, angles: 0.05, longevity: 0.03, features: 0.03 }
  },
  office_text: {
    label: 'Texto, Código & Home Office',
    desc: 'Prioriza layout de subpixel RGB limpo, PPI alto, conforto visual, USB-C PD/KVM e zero risco de burn-in.',
    weights: { motion: 0.05, hdr: 0.04, color: 0.10, text: 0.34, contrast: 0.09, angles: 0.11, longevity: 0.17, features: 0.10 }
  },
  creator_color: {
    label: 'Edição, Foto & Criação de Cor',
    desc: 'Exige cobertura P3/AdobeRGB/Rec.2020, ΔE < 2 de fábrica, sRGB clamp, ângulos e USB-C PD.',
    weights: { motion: 0.06, hdr: 0.14, color: 0.35, text: 0.16, contrast: 0.10, angles: 0.10, longevity: 0.04, features: 0.05 }
  }
};

const _monCharts = {};
let _monCbSortCol = 'my_cb';
let _monCbSortDir = 'desc';
let _monCbChartMetric = 'benefit';
let _monActiveDuelPreset = 'custom';
let _monPanelFilter = 'ALL';
let _monUsageProfile = 'mixed';
const _monCbFeatures = { vrr: false, usbc: false, kvm: false, burninWarranty: false, speakers: false };

function _escMonHtml(v) {
  return String(v == null ? '' : v)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function _safeMonUrl(u) {
  const s = String(u || '').trim();
  return /^https?:\/\/[^\s"'<>]+$/i.test(s) ? s : '';
}

function _destroyMonChartSafe(key) {
  if (_monCharts[key] && typeof _monCharts[key].destroy === 'function') {
    try { _monCharts[key].destroy(); } catch (_) {}
    delete _monCharts[key];
  }
}

function _monThemeColors() {
  const cs = getComputedStyle(document.documentElement);
  const val = (k, fb) => (cs.getPropertyValue(k) || '').trim() || fb;
  const isLight = document.documentElement.getAttribute('data-theme') === 'light';
  return {
    isLight,
    cmpA: val('--ui-compare-a', '#38bdf8'),
    cmpAText: val('--ui-compare-a-text', '#7dd3fc'),
    cmpAFill: isLight ? 'rgba(2, 132, 199, 0.22)' : 'rgba(56, 189, 248, 0.22)',
    cmpB: val('--ui-compare-b', '#a855f7'),
    cmpBText: val('--ui-compare-b-text', '#d8b4fe'),
    cmpBFill: isLight ? 'rgba(124, 58, 237, 0.20)' : 'rgba(168, 85, 247, 0.22)',
    brand: val('--ui-brand', '#ffcc00'),
    good: val('--ui-good-text', '#34d399'),
    warn: val('--ui-warn-text', '#fbbf24'),
    bad: val('--ui-bad-text', '#f87171'),
    text: val('--ui-text', '#f1f5f9'),
    muted: val('--ui-text-muted', '#94a3b8'),
    grid: val('--ui-border', 'rgba(148,163,184,0.18)')
  };
}

function _fmtMonMoney(v, allowZero = false) {
  const n = Number(v);
  if (!Number.isFinite(n) || (allowZero ? n < 0 : n <= 0)) return '--';
  if (Math.abs(n) < 0.5 && allowZero) {
    return typeof fmtBRLShort === 'function' ? fmtBRLShort(0) : 'R$ 0';
  }
  if (typeof fmtBRLShort === 'function') return fmtBRLShort(n);
  return 'R$ ' + Math.round(n).toLocaleString('pt-BR');
}

function _fmtMonDelta(v) {
  const n = Number(v);
  if (!Number.isFinite(n)) return '--';
  if (Math.abs(n) < 0.5) return _fmtMonMoney(0, true);
  return `${n > 0 ? '+' : '-'}${_fmtMonMoney(Math.abs(n), true)}`;
}

function _fmtMonNum(v, suffix = '', decimals = null) {
  if (v == null || v === '') return '--';
  const n = Number(v);
  if (!Number.isFinite(n)) return _escMonHtml(String(v));
  const txt = decimals !== null ? n.toFixed(decimals) : String(n);
  return suffix ? `${txt}${suffix}` : txt;
}

function _fmtMonPct(v) {
  const n = Number(v);
  return Number.isFinite(n) && n > 0 ? `${Math.round(n * 10) / 10}%` : '--';
}

const MON_BUILDER_STORAGE_KEY = 'gca_monitor_builder_v1';

function _saveMonitorBuilderPrefs(b) {
  if (!b) return;
  try {
    localStorage.setItem(MON_BUILDER_STORAGE_KEY, JSON.stringify({
      budget: Number(b.budget) || 4800,
      useCase: b.useCase || 'mixed',
      roomLight: b.roomLight || 'mixed',
      deskDepth: b.deskDepth || 'normal',
      burnInComfort: b.burnInComfort || 'balanced',
      pcSource: ['both', 'current', 'build', 'off'].includes(b.pcSource) ? b.pcSource : 'both'
    }));
  } catch (_) {}
}

function _ensureMonState() {
  if (typeof STATE !== 'undefined') {
    if (!STATE.monitorBuilder) {
      let saved = null;
      try {
        saved = JSON.parse(localStorage.getItem(MON_BUILDER_STORAGE_KEY) || 'null');
      } catch (_) {}
      const rawBudget = saved && Number(saved.budget);
      const validBudget = Number.isFinite(rawBudget) && rawBudget >= 400 ? rawBudget : 4800;
      const validUse = (saved && MON_USAGE_PROFILES[saved.useCase]) ? saved.useCase : 'mixed';
      const validLight = (saved && ['bright', 'mixed', 'dark'].includes(saved.roomLight)) ? saved.roomLight : 'mixed';
      const validDesk = (saved && ['compact', 'normal', 'deep'].includes(saved.deskDepth)) ? saved.deskDepth : 'normal';
      const validBurn = (saved && ['strict', 'balanced', 'carefree'].includes(saved.burnInComfort)) ? saved.burnInComfort : 'balanced';
      const validPc = (saved && ['both', 'current', 'build', 'off'].includes(saved.pcSource)) ? saved.pcSource : 'both';
      STATE.monitorBuilder = {
        budget: validBudget,
        useCase: validUse,
        roomLight: validLight,
        deskDepth: validDesk,
        burnInComfort: validBurn,
        pcSource: validPc
      };
      _monUsageProfile = validUse;
      STATE.monitorUsageProfile = validUse;
    }
    if (!STATE.monitorUsageProfile) STATE.monitorUsageProfile = _monUsageProfile || 'mixed';
    if (!STATE.monitorRefSlug) {
      try { STATE.monitorRefSlug = localStorage.getItem('gca_monitor_ref_slug') || ''; } catch (_) {}
    }
    if (!STATE.monitorSim) {
      STATE.monitorSim = {
        aSlug: STATE.monitorDuelBaseSlug || '',
        bSlug: STATE.monitorDuelCandSlug || '',
        distanceCm: 65,
        sdrHoursDay: 6,
        hdrHoursDay: 2,
        kwhPrice: 0.85,
        cableMode: 'dp14'
      };
    }
    return STATE;
  }
  return {};
}

function _evalMonitorAgainstTargets(m, profileOverride = null) {
  if (!m || typeof getMonitorCrossRefTargetPCs !== 'function' || typeof evaluateMonitorPcFit !== 'function') return [];
  const prof = profileOverride || _monUsageProfile || 'mixed';
  return getMonitorCrossRefTargetPCs().map(t => ({
    target: t,
    fit: evaluateMonitorPcFit(m, t.gpu, t.cpu, { profile: prof, perspective: 'monitor', mobo: t.mobo })
  })).filter(x => !!x.fit);
}

function _renderMonitorPcFitBadgesCompact(fits) {
  if (!fits || !fits.length || typeof renderMonitorFitPillHtml !== 'function') return '';
  if (fits.length === 1) return renderMonitorFitPillHtml(fits[0].fit, '');
  if (fits[0].fit.tier === fits[1].fit.tier) return renderMonitorFitPillHtml(fits[0].fit, '');
  return fits.map(x => renderMonitorFitPillHtml(x.fit, `${x.target.shortLabel}: `)).join(' ');
}

function _renderMonitorPcCrossRefBarHTML(b, idPrefix) {
  const pfx = _escMonHtml(idPrefix || 'mon-pc');
  const pcSrc = ['both', 'current', 'build', 'off'].includes(b?.pcSource) ? b.pcSource : 'both';
  const targets = typeof getMonitorCrossRefTargetPCs === 'function' ? getMonitorCrossRefTargetPCs(pcSrc) : [];
  const chipsHtml = pcSrc === 'off'
    ? '<span class="text-slate-400">Cruzamento com GPU/CPU desativado</span>'
    : (targets.length
        ? targets.map(t => {
            const cpuTxt = t.cpu ? (typeof shortCpuLabel === 'function' ? shortCpuLabel(t.cpu) : t.cpu.name) : '';
            const pairTxt = cpuTxt ? `${t.gpu.name} + ${cpuTxt}` : t.gpu.name;
            return `<span class="ui-badge"><strong class="text-slate-300">${_escMonHtml(t.label)}:</strong> <span class="text-white">${_escMonHtml(pairTxt)}</span></span>`;
          }).join(' ')
        : '<span class="text-slate-400">Nenhuma GPU configurada em Meu PC ou Montagem.</span>');

  return `
    <div class="p-3 rounded-lg bg-slate-900 border border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
      <div class="flex flex-wrap items-center gap-1.5 min-w-0">
        <span class="font-semibold text-slate-300">🖥️ PC cruzado:</span>
        ${chipsHtml}
      </div>
      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <select id="${pfx}-pcSource" onchange="updateMonitorBuilderField('pcSource', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white" title="Escolher qual PC cruzar nos monitores">
          <option value="both" ${pcSrc === 'both' ? 'selected' : ''}>PC Atual + Objetivo</option>
          <option value="current" ${pcSrc === 'current' ? 'selected' : ''}>Só PC Atual</option>
          <option value="build" ${pcSrc === 'build' ? 'selected' : ''}>Só PC Objetivo</option>
          <option value="off" ${pcSrc === 'off' ? 'selected' : ''}>Não cruzar c/ PC</option>
        </select>
        <button type="button" onclick="if(typeof setMainContext==='function'){setMainContext('gpu',false);}if(typeof switchTab==='function'){switchTab('config');}" class="ui-btn ui-btn--sm">Editar PC</button>
        <button type="button" onclick="if(typeof setMainContext==='function'){setMainContext('gpu',false);}if(typeof switchTab==='function'){switchTab('builder');}" class="ui-btn ui-btn--sm">Montagem</button>
      </div>
    </div>
  `;
}

function getMonitorPool() {
  if (typeof window !== 'undefined' && window.DB && Array.isArray(window.DB.monitors)) {
    return window.DB.monitors.filter(m => m && m.slug && Number(m.price_brl || 0) > 0);
  }
  return [];
}

function findMonitorBySlug(slug) {
  if (!slug) return null;
  const pool = getMonitorPool();
  return pool.find(m => m.slug === slug) || null;
}

function findMonitorByCode(code) {
  if (!code) return null;
  const target = String(code).toUpperCase().replace(/[^A-Z0-9]/g, '');
  const pool = getMonitorPool();
  return pool.find(m => {
    const mc = String(m.model_code || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
    const sl = String(m.slug || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
    return mc === target || sl.endsWith(target);
  }) || null;
}

function shortMonitorName(m) {
  if (!m) return 'Monitor';
  const brand = String(m.brand || '').trim();
  const code = String(m.model_code || '').trim();
  const size = Number(m.screen_inches || 0);
  const sizeTxt = size > 0 ? `${Math.round(size * 10) / 10}"` : '';
  const resTxt = String(m.resolution_label || '').trim();
  const hzTxt = Number(m.refresh_hz || 0) > 0 ? `${m.refresh_hz}Hz` : '';
  if (code && code.length >= 4) {
    const brandInCode = brand && code.toLowerCase().includes(brand.toLowerCase());
    const head = brandInCode ? code : `${brand} ${code}`.trim();
    const tail = [sizeTxt, resTxt, hzTxt].filter(Boolean).join(' ');
    return tail ? `${head} (${tail})` : head;
  }
  let clean = String(m.name || 'Monitor')
    .replace(/^Monitor\s+(?:Gamer|Profissional|Curvo|Ultrawide)?\s*/i, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (brand && !clean.toLowerCase().startsWith(brand.toLowerCase())) clean = `${brand} ${clean}`;
  if (clean.length > 44) clean = clean.slice(0, 42).trim() + '…';
  return clean;
}

function monitorMatchesPanelFilter(m, filterKey) {
  if (!m) return false;
  if (!filterKey || filterKey === 'ALL') return true;
  const sub = String(m.panel_subtype || '').trim().toLowerCase();
  const fam = String(m.panel_family || '').trim().toUpperCase();
  if (filterKey === 'LCD') {
    return Boolean(m.is_lcd) || fam === 'LCD' || ['ips', 'fast_ips', 'ips_black', 'ips_miniled', 'va', 'fast_va', 'va_miniled', 'tn'].includes(sub);
  }
  if (filterKey === 'OLED') {
    return Boolean(m.is_oled) || fam === 'OLED' || sub.includes('oled');
  }
  if (filterKey === 'MINI_LED') {
    return Boolean(m.is_miniled) || sub.includes('miniled');
  }
  if (filterKey === 'TANDEM') {
    return Boolean(m.is_tandem) || sub.includes('tandem');
  }
  if (filterKey === 'tandem_oled') {
    return sub === 'tandem_oled' || sub === 'tandem_woled' || sub === 'tandem_qd_oled';
  }
  return sub === filterKey;
}

function _getActiveMonitorPromoForItem(m) {
  if (!m || typeof PROMO_STATE === 'undefined' || !PROMO_STATE.lastData) return null;
  const list = Array.isArray(PROMO_STATE.lastData.monitor_deals) ? PROMO_STATE.lastData.monitor_deals : [];
  const catPrice = Number(m.price_brl || 0);
  let best = null;
  for (const d of list) {
    if (!d || d.is_expired || d.matched_slug !== m.slug) continue;
    const p = Number(d.price_brl || 0);
    if (p <= 0) continue;
    if (catPrice > 0 && (p < catPrice * 0.42 || p > catPrice * 2.2)) continue;
    if (!best || p < Number(best.price_brl || Infinity)) best = d;
  }
  return best;
}

function enrichMonitorsWithContextualMetrics(profileOverride = null) {
  const pool = getMonitorPool();
  if (!pool.length) return [];
  const st = _ensureMonState();
  if (profileOverride && MON_USAGE_PROFILES[profileOverride]) {
    _monUsageProfile = profileOverride;
    st.monitorUsageProfile = profileOverride;
  } else if (st.monitorUsageProfile && MON_USAGE_PROFILES[st.monitorUsageProfile]) {
    _monUsageProfile = st.monitorUsageProfile;
  }
  const prof = MON_USAGE_PROFILES[_monUsageProfile] || MON_USAGE_PROFILES.mixed;
  const w = prof.weights;

  pool.forEach(m => {
    const hz = Number(m.refresh_hz || 60);
    const dualHz = Number(m.dual_mode_hz || 0);
    const effHz = Math.max(hz, dualHz * 0.85);
    const gtg = m.is_oled ? 0.03 : Number(m.response_gtg_ms || 4);
    const motionPts = Number(m.motion_clarity_score || 6);
    const lagMs = Number(m.input_lag_native_ms || 6);
    const ghostEval = typeof evaluateMonitorGhosting === 'function' ? evaluateMonitorGhosting(m, effHz, effHz, 'mixed') : null;
    m._ghosting = ghostEval;
    const flickerTxt = String(m.vrr_flicker || '');
    const flickerPenalty = /moderado/i.test(flickerTxt) && !/leve-moderado/i.test(flickerTxt) ? 2 : (/leve-moderado/i.test(flickerTxt) ? 1 : 0);
    const sMotion = Math.max(15, Math.min(100,
      motionPts * 5.8 +
      (Math.log2(Math.max(60, effHz) / 60) * 11.5) +
      (m.vrr_support ? 7 : 0) +
      (m.lfc_support ? 4 : 0) +
      (m.bfi_strobing && !/^não/i.test(String(m.bfi_strobing)) ? 5 : 0) +
      Math.max(0, 8 - gtg * 1.2) -
      Math.max(0, (lagMs - 5) * 1.2) +
      (ghostEval ? ghostEval.sMotionDelta : 0) -
      flickerPenalty
    ));

    const hdrPeak = Number(m.hdr_peak_nits || 300);
    const hdr10 = Number(m.hdr_10_nits || hdrPeak * 0.85);
    const hdr100 = Number(m.hdr_100_nits || m.sdr_peak_nits || 250);
    const zones = Number(m.local_dimming_zones || 0);
    const cert = String(m.hdr_cert || '');
    const hdrCertBonus = /True Black 500|1400|1000/i.test(cert) ? 14 : (/True Black 400|600/i.test(cert) ? 10 : (/400/i.test(cert) ? 4 : 0));
    const contrastNum = Number(m.contrast_ratio_num || 1000);
    const sContrast = Math.max(15, Math.min(100,
      m.is_oled ? 99 :
      (m.is_miniled ? Math.min(95, 72 + Math.log10(Math.max(10, zones)) * 8) :
      Math.max(18, Math.min(72, Math.log10(Math.max(400, contrastNum)) * 18.5)))
    ));
    const sHdr = Math.max(12, Math.min(100,
      Math.min(34, (hdrPeak / 1400) * 30) +
      Math.min(20, (hdr10 / 750) * 18) +
      Math.min(14, (hdr100 / 350) * 14) +
      sContrast * 0.25 +
      hdrCertBonus
    ));

    const p3 = Number(m.gamut_dci_p3_pct || 72);
    const argb = Number(m.gamut_adobe_rgb_pct || 70);
    const r2020 = Number(m.gamut_rec2020_pct || 55);
    const dE = Number(m.delta_e_srgb_avg || 2.5);
    const bitsBonus = /10-bit\s*nativo/i.test(String(m.color_depth_bits || '')) ? 8 : (/10-bit/i.test(String(m.color_depth_bits || '')) ? 5 : 1);
    const sColor = Math.max(20, Math.min(100,
      (p3 * 0.42) + (argb * 0.20) + (r2020 * 0.14) +
      Math.max(0, 14 - dE * 3.5) +
      (m.factory_calibrated ? 6 : 0) +
      (m.srgb_clamp_mode ? 5 : 0) +
      bitsBonus
    ));

    const txtClarity = Number(m.text_clarity_score || 7.2);
    const ppi = Number(m.ppi || 92);
    const sText = Math.max(20, Math.min(100,
      txtClarity * 7.2 +
      Math.min(22, Math.max(0, (ppi - 78) * 0.34)) +
      (m.flicker_free ? 6 : 0)
    ));

    const angScore = Number(m.viewing_angle_score || 7.5);
    const sAngles = Math.max(15, Math.min(100, angScore * 10));

    const sLongevity = m.is_oled
      ? Math.max(30, Math.min(96, Number(m.burn_in_risk_score || 70) + Number(m.burn_in_warranty_years || 0) * 2.5))
      : Math.max(60, Math.min(98, Number(m.burn_in_risk_score || 94)));

    const pd = Number(m.usbc_pd_w || 0);
    const sFeatures = Math.max(15, Math.min(100,
      30 +
      (pd >= 90 ? 18 : (pd >= 60 ? 14 : (pd >= 15 ? 8 : 0))) +
      (m.has_kvm ? 12 : 0) +
      (m.has_pip_pbp ? 6 : 0) +
      (m.has_height_adjust ? 12 : 0) +
      (m.has_pivot ? 6 : 0) +
      (m.has_swivel ? 5 : 0) +
      (m.has_speakers ? Math.max(4, Number(m.speaker_quality_score || 4) * 1.2) : 0) +
      (/HDMI\s*2\.1/i.test(String(m.hdmi_ports || '')) ? 6 : 0) +
      (/DP\s*2\.1/i.test(String(m.dp_ports || '')) ? 6 : 0)
    ));

    m._subscores = {
      motion: Math.round(sMotion),
      hdr: Math.round(sHdr),
      color: Math.round(sColor),
      text: Math.round(sText),
      contrast: Math.round(sContrast),
      angles: Math.round(sAngles),
      longevity: Math.round(sLongevity),
      features: Math.round(sFeatures)
    };

    const comp =
      sMotion * w.motion +
      sHdr * w.hdr +
      sColor * w.color +
      sText * w.text +
      sContrast * w.contrast +
      sAngles * w.angles +
      sLongevity * w.longevity +
      sFeatures * w.features;

    const pqBonus = (Number(m.panel_quality_score || 75) - 75) * 0.16;
    m._compositeScore = Math.max(12, Math.min(100, Math.round(comp + pqBonus)));
    m.contextual_score = m._compositeScore;

    const promo = _getActiveMonitorPromoForItem(m);
    const catPrice = Number(m.price_brl || 0);
    m._activePromo = promo || null;
    m._effectivePrice = (promo && Number(promo.price_brl || 0) > 0 && Number(promo.price_brl) < catPrice)
      ? Number(promo.price_brl)
      : catPrice;
    m._targetPrice = Number((m.price_stats && m.price_stats.target_price) || (catPrice * 0.88));
    // Concave efficiency curve so cheap basic monitors don't unfairly crush mid/high-end OLEDs while still rewarding fair pricing
    const pricePow = Math.pow(Math.max(350, m._effectivePrice), 0.42);
    m._valueRatio = (Math.pow(m._compositeScore, 1.18)) / pricePow;
  });

  const paretoPenalties = {};
  pool.forEach(a => {
    let dominatedBy = 0;
    pool.forEach(b => {
      if (a.slug === b.slug) return;
      if (b._effectivePrice <= a._effectivePrice * 1.03 && b._compositeScore > a._compositeScore * 1.08) {
        dominatedBy++;
      }
    });
    paretoPenalties[a.slug] = Math.max(0.68, 1 - Math.min(0.28, dominatedBy * 0.045));
  });

  const maxVR = Math.max(0.01, ...pool.map(m => m._valueRatio * (paretoPenalties[m.slug] || 1)));
  pool.forEach(m => {
    const raw = (m._valueRatio * (paretoPenalties[m.slug] || 1)) / maxVR;
    m._myCBScore = Math.max(10, Math.min(100, Math.round(raw * 100)));
    m.cb_score = m._myCBScore;
  });

  return pool;
}

function evaluateMonitorRelationalUpgrade(baseM, candM, basePriceArg = null, candPriceArg = null) {
  const bPrice = basePriceArg > 0 ? basePriceArg : Number(baseM._effectivePrice || baseM.price_brl || 1);
  const cPrice = candPriceArg > 0 ? candPriceArg : Number(candM._effectivePrice || candM.price_brl || 1);

  const bComp = Number(baseM._compositeScore || 50);
  const cComp = Number(candM._compositeScore || 50);
  const perfGainPct = ((cComp - bComp) / Math.max(1, bComp)) * 100;
  const motionGainPct = ((candM._subscores.motion - baseM._subscores.motion) / Math.max(1, baseM._subscores.motion)) * 100;
  const hdrGainPct = ((candM._subscores.hdr - baseM._subscores.hdr) / Math.max(1, baseM._subscores.hdr)) * 100;
  const textGainPct = ((candM._subscores.text - baseM._subscores.text) / Math.max(1, baseM._subscores.text)) * 100;
  const colorGainPct = ((candM._subscores.color - baseM._subscores.color) / Math.max(1, baseM._subscores.color)) * 100;

  const actualDelta = cPrice - bPrice;
  const fairMaxDelta = Math.round(bPrice * (perfGainPct / 100) * 1.12);
  const fairMaxCandPrice = Math.max(300, Math.round(bPrice + fairMaxDelta));

  const bShort = shortMonitorName(baseM);
  const cShort = shortMonitorName(candM);
  let tier = 'Confronto Equilibrado';
  let color = 'sky';
  let summary = '';

  if (actualDelta <= 0 && perfGainPct >= -3) {
    tier = 'Vitória Clara em Valor';
    color = 'emerald';
    const saveTxt = Math.abs(actualDelta) < 0.5 ? 'custa o mesmo' : `custa ${_fmtMonMoney(Math.abs(actualDelta))} a menos`;
    summary = `${cShort} ${saveTxt} (${_fmtMonMoney(cPrice)} vs ${_fmtMonMoney(bPrice)}) entregando ${perfGainPct >= 0 ? '+' : ''}${perfGainPct.toFixed(0)}% no conjunto técnico, com destaque em ${hdrGainPct > motionGainPct ? 'HDR & Contraste' : 'Movimento & Fluidez'}.`;
  } else if (perfGainPct >= 14 && actualDelta <= fairMaxDelta * 1.12) {
    tier = 'Salto de Painel Recomendado';
    color = 'emerald';
    summary = `Pagar ${_fmtMonDelta(actualDelta)} traz +${perfGainPct.toFixed(0)}% no índice contextual (${candM.panel_tech_label || candM.panel_family} vs ${baseM.panel_tech_label || baseM.panel_family}). Dentro do teto justo.`;
  } else if (perfGainPct > 4 && actualDelta <= fairMaxDelta * 1.4) {
    tier = 'Margem Estreita';
    color = 'amber';
    summary = `${cShort} é superior em ${perfGainPct.toFixed(0)}%, mas cobra ${_fmtMonMoney(Math.max(0, actualDelta - fairMaxDelta), true)} acima do salto proporcional. Fique de olho em promoções e cupons.`;
  } else if (perfGainPct < -5 && actualDelta > 0) {
    tier = 'Custo Alto por Conjunto Menor';
    color = 'rose';
    summary = `${bShort} já entrega pontuação superior nos seus critérios custando ${_fmtMonMoney(Math.abs(actualDelta))} a menos.`;
  } else if (perfGainPct < -5 && actualDelta <= 0) {
    if (actualDelta <= fairMaxDelta) {
      tier = 'Economia Justificada';
      color = 'sky';
      summary = `${cShort} custa ${_fmtMonMoney(Math.abs(actualDelta), true)} a menos (${perfGainPct.toFixed(0)}% no índice), economia proporcional à diferença técnica.`;
    } else {
      tier = 'Economia Pequena p/ Perda';
      color = 'amber';
      summary = `Apesar de custar ${_fmtMonMoney(Math.abs(actualDelta), true)} a menos, ${cShort} perde ${Math.abs(perfGainPct).toFixed(0)}% no índice técnico.`;
    }
  } else if (Math.abs(perfGainPct) <= 6) {
    tier = 'Empate Técnico';
    color = actualDelta <= 250 ? 'sky' : 'amber';
    summary = `Diferença global inferior a 6% entre ${bShort} (${baseM.panel_tech_label}) e ${cShort} (${candM.panel_tech_label}). Decida por iluminação da sala, nitidez de texto (${baseM.subpixel_layout} vs ${candM.subpixel_layout}), garantia de burn-in e portas USB-C/KVM.`;
  } else {
    tier = 'Ágio de Categoria';
    color = 'rose';
    summary = `A diferença (${_fmtMonDelta(actualDelta)}) supera o ganho técnico proporcional (${perfGainPct >= 0 ? '+' : ''}${perfGainPct.toFixed(0)}%). Só compensa se você exigir a arquitetura específica (${candM.panel_tech_label}) ou o formato (${candM.aspect_ratio}).`;
  }

  return {
    actualDelta,
    fairMaxDelta,
    fairMaxCandPrice,
    perfGainPct,
    motionGainPct,
    hdrGainPct,
    textGainPct,
    colorGainPct,
    tier,
    color,
    summary
  };
}

// ============================================================================
// SECTION B: GROUPED SELECTORS & PRESETS
// ============================================================================
function _buildGroupedMonitorOptionsHTML(pool, selectedSlug) {
  const groups = [
    { key: 'tandem', label: 'OLED · Tandem WOLED (4ª Ger.)', test: m => Boolean(m.is_tandem) || String(m.panel_subtype || '').includes('tandem') },
    { key: 'qd_oled', label: 'OLED · QD-OLED (Quantum Dot)', test: m => m.panel_subtype === 'qd_oled' },
    { key: 'woled', label: 'OLED · MLA+ WOLED & WOLED', test: m => Boolean(m.is_oled) && !m.is_tandem && m.panel_subtype !== 'qd_oled' },
    { key: 'miniled', label: 'Mini-LED (Full Array Local Dimming)', test: m => Boolean(m.is_miniled) || String(m.panel_subtype || '').includes('miniled') },
    { key: 'lcd_pro', label: 'LCD · IPS Black, Fast IPS & Fast VA', test: m => !m.is_oled && !m.is_miniled && ['ips_black', 'fast_ips', 'fast_va'].includes(m.panel_subtype) },
    { key: 'lcd_std', label: 'LCD · IPS, VA & TN', test: m => !m.is_oled && !m.is_miniled && !['ips_black', 'fast_ips', 'fast_va'].includes(m.panel_subtype) }
  ];
  let html = '';
  const used = new Set();
  groups.forEach(g => {
    const items = pool
      .filter(m => !used.has(m.slug) && g.test(m))
      .sort((a, b) => Number(a.price_brl || 0) - Number(b.price_brl || 0));
    if (!items.length) return;
    items.forEach(m => used.add(m.slug));
    html += `<optgroup label="${_escMonHtml(g.label)}">`;
    items.forEach(m => {
      const sel = m.slug === selectedSlug ? 'selected' : '';
      html += `<option value="${_escMonHtml(m.slug)}" ${sel}>${_escMonHtml(shortMonitorName(m))} — ${_fmtMonMoney(m.price_brl)}</option>`;
    });
    html += '</optgroup>';
  });
  return html;
}

const MON_DUEL_PRESETS = [
  { id: 'tandem_vs_qdoled', label: 'Tandem WOLED vs QD-OLED 27"', aCodes: ['MO27Q28G', '27GX700A', 'XG27AQWMG'], bCodes: ['AW2725DF', 'XG27ACDMS', 'LS27FG500'] },
  { id: 'mla_vs_qdoled_4k', label: '4K MLA+ WOLED vs QD-OLED', aCodes: ['32GX850A', '27GX790A'], bCodes: ['AW3225QF', 'MPG321URX', 'AW2725Q'] },
  { id: '5k2k_ultrawide', label: '5K2K Tandem vs MLA+ Ultrawide', aCodes: ['39GX950B', 'MO27Q28G'], bCodes: ['45GX950A', 'AW3425DW'] },
  { id: 'miniled_vs_oled', label: 'Mini-LED vs QD-OLED Ultrawide', aCodes: ['34R83Q', '25G64'], bCodes: ['AW3425DW', 'LS27FG500'] },
  { id: 'work_ips_black', label: 'Trabalho: IPS Black vs ProArt 4K', aCodes: ['U2725QE', 'U3225QE'], bCodes: ['PA279CRV', 'PA329CDV', '32UR500'] },
  { id: 'qhd_value', label: 'QHD Custo-Benefício (AOC vs Samsung)', aCodes: ['CQ32G4E', '27G4P'], bCodes: ['LS32CG552', 'LC34G55T', '32GN600'] }
];

function _resolvePresetMonitor(codes, fallbackIdx = 0) {
  const pool = getMonitorPool();
  for (const c of codes) {
    const hit = findMonitorByCode(c);
    if (hit) return hit;
  }
  return pool[Math.min(fallbackIdx, Math.max(0, pool.length - 1))] || null;
}

function populateMonitorSelectors() {
  const pool = getMonitorPool();
  if (!pool.length) return;
  const st = _ensureMonState();
  enrichMonitorsWithContextualMetrics();

  if (!findMonitorBySlug(st.monitorDuelBaseSlug)) {
    const defA = _resolvePresetMonitor(MON_DUEL_PRESETS[0].aCodes, 0);
    st.monitorDuelBaseSlug = defA ? defA.slug : pool[0].slug;
  }
  if (!findMonitorBySlug(st.monitorDuelCandSlug)) {
    const defB = _resolvePresetMonitor(MON_DUEL_PRESETS[0].bCodes, 1);
    st.monitorDuelCandSlug = (defB && defB.slug !== st.monitorDuelBaseSlug)
      ? defB.slug
      : (pool.find(m => m.slug !== st.monitorDuelBaseSlug) || pool[0]).slug;
  }

  ['monitor-duel-select-base', 'monitor-duel-select-cand'].forEach((id, i) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const targetSlug = i === 0 ? st.monitorDuelBaseSlug : st.monitorDuelCandSlug;
    sel.innerHTML = _buildGroupedMonitorOptionsHTML(pool, targetSlug);
  });

  const relSel = document.getElementById('monitor-cb-filter-base-rel');
  if (relSel) {
    if (!findMonitorBySlug(st.monitorCbRelBaseSlug)) {
      st.monitorCbRelBaseSlug = st.monitorRefSlug && findMonitorBySlug(st.monitorRefSlug)
        ? st.monitorRefSlug
        : st.monitorDuelBaseSlug;
    }
    relSel.innerHTML = _buildGroupedMonitorOptionsHTML(pool, st.monitorCbRelBaseSlug);
  }

  // Resolution options dynamically sorted
  const resSel = document.getElementById('monitor-cb-filter-resolution');
  if (resSel && resSel.options.length <= 1) {
    const resOrder = ['1080p', 'UW 1080p', '1440p', 'UW 1440p', 'SDQHD', '4K', '5K2K+'];
    const present = new Set(pool.map(m => m.resolution_label).filter(Boolean));
    const ordered = [...resOrder.filter(r => present.has(r)), ...Array.from(present).filter(r => !resOrder.includes(r))];
    resSel.innerHTML = '<option value="ALL">Todas Resoluções</option>' + ordered.map(r => `<option value="${_escMonHtml(r)}">${_escMonHtml(r)}</option>`).join('');
  }

  syncMonitorDuelPriceInputs();
  renderConfigMonitorSection();
}

function syncMonitorDuelPriceInputs() {
  const st = _ensureMonState();
  const baseM = findMonitorBySlug(st.monitorDuelBaseSlug);
  const candM = findMonitorBySlug(st.monitorDuelCandSlug);
  const inpA = document.getElementById('monitor-duel-price-base');
  const inpB = document.getElementById('monitor-duel-price-cand');
  if (inpA && baseM) inpA.value = Math.round(Number(baseM.price_brl || 0));
  if (inpB && candM) inpB.value = Math.round(Number(candM.price_brl || 0));
}

function onMonitorDuelSelectionChange() {
  const st = _ensureMonState();
  const bVal = document.getElementById('monitor-duel-select-base')?.value;
  const cVal = document.getElementById('monitor-duel-select-cand')?.value;
  if (bVal) st.monitorDuelBaseSlug = bVal;
  if (cVal) st.monitorDuelCandSlug = cVal;
  _monActiveDuelPreset = 'custom';
  syncMonitorDuelPriceInputs();
  renderMonitorDuelAnalysis();
}

function swapMonitorDuelPair() {
  const st = _ensureMonState();
  const tmp = st.monitorDuelBaseSlug;
  st.monitorDuelBaseSlug = st.monitorDuelCandSlug;
  st.monitorDuelCandSlug = tmp;
  populateMonitorSelectors();
  renderMonitorDuelAnalysis();
}

function resetMonitorDuelPricesToLive() {
  syncMonitorDuelPriceInputs();
  renderMonitorDuelAnalysis();
}

function applyMonitorDuelPreset(presetId) {
  const preset = MON_DUEL_PRESETS.find(p => p.id === presetId);
  const pool = getMonitorPool();
  if (!preset || !pool.length) return;
  const mA = _resolvePresetMonitor(preset.aCodes, 0);
  let mB = _resolvePresetMonitor(preset.bCodes, 1);
  if (mA && mB && mA.slug === mB.slug && pool.length > 1) {
    mB = pool.find(m => m.slug !== mA.slug) || mB;
  }
  const st = _ensureMonState();
  if (mA) st.monitorDuelBaseSlug = mA.slug;
  if (mB) st.monitorDuelCandSlug = mB.slug;
  _monActiveDuelPreset = presetId;
  populateMonitorSelectors();
  renderMonitorDuelAnalysis();
}

function sendMonitorToDuel(slug, slot = 'cand') {
  const st = _ensureMonState();
  if (!findMonitorBySlug(slug)) return;
  if (slot === 'base') st.monitorDuelBaseSlug = slug;
  else st.monitorDuelCandSlug = slug;
  if (typeof setMainContext === 'function') setMainContext('monitor', false);
  if (typeof switchTab === 'function') switchTab('versus');
  populateMonitorSelectors();
  renderMonitorDuelAnalysis();
}

function setMonitorDuelItem(slug, slot = 'cand') {
  sendMonitorToDuel(slug, slot);
}

function sendMonitorToSimulator(slug, slot = 'a') {
  const st = _ensureMonState();
  if (!findMonitorBySlug(slug)) return;
  if (slot === 'b') st.monitorSim.bSlug = slug;
  else st.monitorSim.aSlug = slug;
  if (typeof setMainContext === 'function') setMainContext('monitor', false);
  if (typeof switchTab === 'function') switchTab('sim');
  renderMonitorSimulator();
}

// ============================================================================
// SECTION C: DUELO 1v1 COMPLETO DE MONITORES
// ============================================================================
function _renderMonitorDuelPresetsBar() {
  const host = document.getElementById('monitor-duel-presets');
  if (!host) return;
  host.innerHTML = MON_DUEL_PRESETS.map(p => {
    const act = _monActiveDuelPreset === p.id ? 'is-active' : '';
    return `<button type="button" onclick="applyMonitorDuelPreset('${_escMonHtml(p.id)}')" class="ui-chip ${act}">${_escMonHtml(p.label)}</button>`;
  }).join('');
}

function _renderMonitorPickerMeta(m, role) {
  const badgeEl = document.getElementById(`monitor-${role}-status-badge`);
  const ps = m.price_stats || {};
  if (badgeEl) {
    const conf = m.spec_confidence === 'verified_curated'
      ? '<span class="text-emerald-400">✓ Specs Curadas</span>'
      : '<span class="text-amber-300">📋 Estimado Oficial</span>';
    const statusMap = {
      great: ' • 🔥 Abaixo da Média',
      normal: ' • ✓ Na Média',
      rising: ' • ↗ Acima da Média',
      inflated: ' • ⚠ Preço Alto'
    };
    const stTxt = statusMap[ps.status] || '';
    badgeEl.innerHTML = `${conf}<span class="text-slate-400">${_escMonHtml(stTxt)}</span>`;
  }
  const thumb = document.getElementById(`monitor-${role}-thumb`);
  if (thumb) {
    const safeImg = _safeMonUrl(m.image_url);
    if (safeImg) {
      thumb.src = safeImg;
      thumb.alt = shortMonitorName(m);
      thumb.classList.remove('hidden');
    } else {
      thumb.classList.add('hidden');
    }
  }
  const tgtEl = document.getElementById(`monitor-duel-target-${role}`);
  if (tgtEl) tgtEl.textContent = _fmtMonMoney(m._targetPrice);
  const histEl = document.getElementById(`monitor-duel-hist-${role}`);
  if (histEl) histEl.textContent = _fmtMonMoney(ps.min_all_time || ps.min_90d || m.price_brl);

  const specsEl = document.getElementById(`monitor-duel-specs-${role}`);
  if (specsEl) {
    const hdrBadge = m.hdr_cert && !/^sdr/i.test(m.hdr_cert) ? m.hdr_cert : `${m.hdr_peak_nits || m.sdr_peak_nits || 250} nits`;
    const subBadge = m.is_tandem ? 'Tandem' : (m.is_miniled ? `${m.local_dimming_zones || ''}z Mini-LED` : (m.panel_tech_label || m.panel_family));
    specsEl.innerHTML = `
      <span>🖥️ ${_escMonHtml(subBadge)}</span>
      <span>📐 ${_fmtMonNum(m.screen_inches, '"')} ${_escMonHtml(m.resolution_label || '')} (${_fmtMonNum(m.ppi, ' PPI')})</span>
      <span>⚡ ${_fmtMonNum(m.refresh_hz, 'Hz')} • ${_fmtMonNum(m.response_gtg_ms, 'ms')}</span>
      <span>🌈 P3 ${_fmtMonPct(m.gamut_dci_p3_pct)} • ${_escMonHtml(hdrBadge)}</span>
      <span>🔌 PD ${Number(m.usbc_pd_w || 0) > 0 ? m.usbc_pd_w + 'W' : '0W'} • ${m.has_kvm ? 'KVM' : (m.has_speakers ? _escMonHtml(m.speaker_watts) : 'Sem som')}</span>
    `;
  }
}

function renderMonitorDuelAnalysis() {
  const pool = getMonitorPool();
  if (!pool.length) return;
  const st = _ensureMonState();
  enrichMonitorsWithContextualMetrics();
  _renderMonitorDuelPresetsBar();

  let baseM = findMonitorBySlug(st.monitorDuelBaseSlug) || pool[0];
  let candM = findMonitorBySlug(st.monitorDuelCandSlug) || pool[Math.min(1, pool.length - 1)];
  st.monitorDuelBaseSlug = baseM.slug;
  st.monitorDuelCandSlug = candM.slug;

  const baseIn = parseFloat(document.getElementById('monitor-duel-price-base')?.value || '0');
  const candIn = parseFloat(document.getElementById('monitor-duel-price-cand')?.value || '0');
  const basePrice = baseIn > 0 ? baseIn : Number(baseM.price_brl || 0);
  const candPrice = candIn > 0 ? candIn : Number(candM.price_brl || 0);

  _renderMonitorPickerMeta(baseM, 'base');
  _renderMonitorPickerMeta(candM, 'cand');

  const isAbs = st.comparisonScaleMode === 'absolute';
  const relBtn = document.getElementById('btn-monitor-scale-rel-duel');
  const absBtn = document.getElementById('btn-monitor-scale-abs-duel');
  if (relBtn) relBtn.classList.toggle('is-active', !isAbs);
  if (absBtn) absBtn.classList.toggle('is-active', isAbs);

  const rel = evaluateMonitorRelationalUpgrade(baseM, candM, basePrice, candPrice);
  const colors = _monThemeColors();
  const bShort = shortMonitorName(baseM);
  const cShort = shortMonitorName(candM);
  const profObj = MON_USAGE_PROFILES[_monUsageProfile] || MON_USAGE_PROFILES.mixed;

  // 0. Profile quick-switch pill row in duel header if present
  const profHost = document.getElementById('monitor-duel-profile-pills');
  if (profHost) {
    profHost.innerHTML = Object.entries(MON_USAGE_PROFILES).map(([k, p]) => `
      <button type="button" onclick="setMonitorUsageProfile('${k}')" class="ui-chip ${_monUsageProfile === k ? 'is-active' : ''}">${_escMonHtml(p.label.split(' ')[0])}</button>
    `).join('');
  }

  // 1. Verdict Box
  const verdictEl = document.getElementById('monitor-duel-verdict-box');
  if (verdictEl) {
    const isGood = rel.color === 'emerald' || rel.color === 'sky';
    const isWarn = rel.color === 'amber';
    const tone = isGood ? 'good' : (isWarn ? 'warn' : 'bad');
    const badgeLabel = rel.color === 'emerald' ? 'Recomendado' : (isGood ? 'Vale a pena' : (isWarn ? 'Aguarde' : 'Ágio alto'));
    const dSign = rel.actualDelta >= 0.5 ? '+' : '';
    const pSign = rel.perfGainPct >= 0.5 ? '+' : '';
    const dPct = Math.round((rel.actualDelta / Math.max(1, basePrice)) * 100);
    const dPctStr = dPct === 0 ? '0%' : `${dPct > 0 ? '+' : ''}${dPct}%`;
    const deltaFmt = _fmtMonDelta(rel.actualDelta);
    const overCost = Math.round(rel.actualDelta - rel.fairMaxDelta);
    const headline = isGood
      ? (rel.actualDelta <= 0 && rel.perfGainPct >= 0
          ? `Vitória clara: ${_escMonHtml(cShort)} entrega ${pSign}${rel.perfGainPct.toFixed(0)}% de conjunto ${Math.abs(rel.actualDelta) < 0.5 ? 'pelo mesmo preço' : 'custando ' + _fmtMonMoney(Math.abs(rel.actualDelta)) + ' a menos'}.`
          : (rel.actualDelta <= 0
              ? `Economia proporcional: ${_escMonHtml(cShort)} custa ${_fmtMonMoney(Math.abs(rel.actualDelta), true)} a menos (${rel.perfGainPct.toFixed(0)}% no perfil ${_escMonHtml(profObj.label)}).`
              : `Vale pagar ${deltaFmt} pelo ${_escMonHtml(cShort)} (${pSign}${rel.perfGainPct.toFixed(0)}% no perfil ${_escMonHtml(profObj.label)}).`))
      : (isWarn
          ? (rel.actualDelta <= 0
              ? `${_escMonHtml(cShort)} custa ${_fmtMonMoney(Math.abs(rel.actualDelta), true)} a menos, mas perde ${Math.abs(rel.perfGainPct).toFixed(0)}% no perfil ${_escMonHtml(profObj.label)}.`
              : (overCost >= 1
                  ? `Aguarde queda: ${_escMonHtml(cShort)} está ${_fmtMonMoney(overCost)} acima do teto proporcional.`
                  : `Margem estreita: pagar ${deltaFmt} traz ${pSign}${rel.perfGainPct.toFixed(0)}% no perfil ${_escMonHtml(profObj.label)}.`))
          : `Custo elevado: ${deltaFmt} para ${pSign}${rel.perfGainPct.toFixed(0)}% no índice ${_escMonHtml(profObj.label)}.`);

    const fitsA = _evalMonitorAgainstTargets(baseM, _monUsageProfile);
    const fitsB = _evalMonitorAgainstTargets(candM, _monUsageProfile);
    const pcFitCalloutHtml = (fitsA.length || fitsB.length) && typeof renderMonitorFitRowHtml === 'function'
      ? `
        <div class="p-3 rounded-lg bg-slate-950 border border-slate-800 space-y-2">
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span class="font-semibold text-slate-200">🖥️ Compatibilidade c/ seu PC (GPU + CPU)</span>
            <span class="text-slate-400 ui-mono">Perfil: ${_escMonHtml(profObj.label)}</span>
          </div>
          <div class="grid grid-cols-1 lg:grid-cols-2 gap-3 text-xs">
            <div class="space-y-1">
              <div class="font-bold text-slate-200">A · ${_escMonHtml(bShort)}</div>
              ${fitsA.map(x => renderMonitorFitRowHtml(x.target.label, x.fit, true)).join('')}
            </div>
            <div class="space-y-1">
              <div class="font-bold text-slate-200">B · ${_escMonHtml(cShort)}</div>
              ${fitsB.map(x => renderMonitorFitRowHtml(x.target.label, x.fit, true)).join('')}
            </div>
          </div>
        </div>
      `
      : '';

    verdictEl.className = `ui-verdict ui-verdict--${tone} space-y-4`;
    verdictEl.innerHTML = `
      <div class="ui-verdict-grid">
        <div class="space-y-2 max-w-3xl">
          <div class="flex flex-wrap items-center gap-2">
            <span class="ui-badge ui-badge--${tone} font-bold uppercase">${badgeLabel}</span>
            <span class="ui-badge">${_escMonHtml(rel.tier)}</span>
            <span class="ui-badge">${_escMonHtml(profObj.label)}</span>
          </div>
          <h3 class="ui-verdict-headline">${headline}</h3>
        </div>
        <div class="ui-verdict-numbers">
          <div class="ui-verdict-stat">
            <span class="ui-verdict-stat-label">Diferença de preço</span>
            <span class="ui-verdict-stat-value">${deltaFmt}</span>
            <span class="ui-verdict-stat-sub">${dPctStr} vs ${_escMonHtml(bShort)}</span>
          </div>
          <div class="ui-verdict-stat">
            <span class="ui-verdict-stat-label">Teto justo (B)</span>
            <span class="ui-verdict-stat-value" style="color:${colors.good};">${_fmtMonMoney(rel.fairMaxCandPrice)}</span>
            <span class="ui-verdict-stat-sub">Delta máx ${_fmtMonDelta(rel.fairMaxDelta)}</span>
          </div>
        </div>
      </div>
      ${pcFitCalloutHtml}
      <details class="ui-details">
        <summary>Ver síntese técnica do comparativo</summary>
        <div class="ui-details-body"><p class="text-slate-200 leading-relaxed">${_escMonHtml(rel.summary)}</p></div>
      </details>
    `;
  }

  // 2. Ratings + Bars + 8-Axis Radar
  const ratingsEl = document.getElementById('monitor-duel-versus-ratings');
  if (ratingsEl) {
    const bWin = baseM._compositeScore > candM._compositeScore;
    const cWin = candM._compositeScore > baseM._compositeScore;
    ratingsEl.innerHTML = `
      <div class="ui-score-card ui-score-card--a">
        <div class="flex items-center justify-between gap-2">
          <span class="ui-badge ui-badge--a">A · Base ${bWin ? '★' : ''}</span>
          <span class="text-xs ui-mono text-slate-400">C/B ${baseM._myCBScore}/100</span>
        </div>
        <span class="text-sm font-bold text-white truncate block mt-1">${_escMonHtml(bShort)}</span>
        <div class="flex items-baseline gap-1.5 pt-1">
          <span class="text-2xl ui-mono font-black" style="color:${colors.cmpAText};">${baseM._compositeScore}</span>
          <span class="text-xs text-slate-400">/ 100 Índice Técnico</span>
        </div>
      </div>
      <div class="ui-score-card ui-score-card--b">
        <div class="flex items-center justify-between gap-2">
          <span class="ui-badge ui-badge--b">B · Candidato ${cWin ? '★' : ''}</span>
          <span class="text-xs ui-mono text-slate-400">C/B ${candM._myCBScore}/100</span>
        </div>
        <span class="text-sm font-bold text-white truncate block mt-1">${_escMonHtml(cShort)}</span>
        <div class="flex items-baseline gap-1.5 pt-1">
          <span class="text-2xl ui-mono font-black" style="color:${colors.cmpBText};">${candM._compositeScore}</span>
          <span class="text-xs text-slate-400">/ 100 Índice Técnico</span>
        </div>
      </div>
    `;
  }

  const barsEl = document.getElementById('monitor-duel-versus-bars');
  if (barsEl && typeof renderComparisonBarHTML === 'function') {
    const iconFast = '<svg class="w-4 h-4 text-sky-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>';
    const iconSun = '<svg class="w-4 h-4 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/></svg>';
    const iconColor = '<svg class="w-4 h-4 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01"/></svg>';
    const iconTxt = '<svg class="w-4 h-4 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>';
    barsEl.innerHTML = [
      renderComparisonBarHTML({ title: 'Índice Contextual Geral', iconSvg: iconFast, baseVal: baseM._compositeScore, candVal: candM._compositeScore, baseLabel: `${baseM._compositeScore}/100`, candLabel: `${candM._compositeScore}/100`, diffPct: rel.perfGainPct, maxVal: 100, baseName: bShort, candName: cShort }),
      renderComparisonBarHTML({ title: 'Movimento, Hz & Input Lag', iconSvg: iconFast, baseVal: baseM._subscores.motion, candVal: candM._subscores.motion, baseLabel: `${baseM.refresh_hz}Hz • ${baseM.response_gtg_ms}ms`, candLabel: `${candM.refresh_hz}Hz • ${candM.response_gtg_ms}ms`, diffPct: rel.motionGainPct, maxVal: 100, baseName: bShort, candName: cShort }),
      renderComparisonBarHTML({ title: 'Brilho HDR & Contraste Real', iconSvg: iconSun, baseVal: baseM._subscores.hdr, candVal: candM._subscores.hdr, baseLabel: `${baseM.hdr_peak_nits || baseM.sdr_peak_nits} nits`, candLabel: `${candM.hdr_peak_nits || candM.sdr_peak_nits} nits`, diffPct: rel.hdrGainPct, maxVal: 100, baseName: bShort, candName: cShort }),
      renderComparisonBarHTML({ title: 'Gamut P3/Rec2020 & Precisão ΔE', iconSvg: iconColor, baseVal: baseM._subscores.color, candVal: candM._subscores.color, baseLabel: `P3 ${_fmtMonPct(baseM.gamut_dci_p3_pct)} • ΔE ${baseM.delta_e_srgb_avg}`, candLabel: `P3 ${_fmtMonPct(candM.gamut_dci_p3_pct)} • ΔE ${candM.delta_e_srgb_avg}`, diffPct: rel.colorGainPct, maxVal: 100, baseName: bShort, candName: cShort }),
      renderComparisonBarHTML({ title: 'Nitidez de Texto & PPI (Fringing)', iconSvg: iconTxt, baseVal: baseM._subscores.text, candVal: candM._subscores.text, baseLabel: `${baseM.ppi} PPI (${baseM.text_clarity_score}/10)`, candLabel: `${candM.ppi} PPI (${candM.text_clarity_score}/10)`, diffPct: rel.textGainPct, maxVal: 100, baseName: bShort, candName: cShort })
    ].join('');
  }

  const radarCanvas = document.getElementById('chart-monitor-duel-radar');
  if (radarCanvas && typeof Chart !== 'undefined') {
    _destroyMonChartSafe('duelRadar');
    const vec = m => [
      m._subscores.motion,
      m._subscores.hdr,
      m._subscores.color,
      m._subscores.text,
      m._subscores.contrast,
      m._subscores.angles,
      m._subscores.longevity,
      m._subscores.features
    ];
    _monCharts.duelRadar = new Chart(radarCanvas, {
      type: 'radar',
      data: {
        labels: ['Movimento/Hz', 'Brilho/HDR', 'Cores/ΔE', 'Texto/Fringing', 'Contraste', 'Ângulos', 'Longevidade', 'Extras/Portas'],
        datasets: [
          { label: bShort, data: vec(baseM), borderColor: colors.cmpA, backgroundColor: colors.cmpAFill, borderWidth: 2, pointRadius: 3 },
          { label: cShort, data: vec(candM), borderColor: colors.cmpB, backgroundColor: colors.cmpBFill, borderWidth: 2, pointRadius: 3 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          r: {
            min: 0, max: 100,
            ticks: { stepSize: 25, backdropColor: 'transparent', color: colors.muted, font: { size: 9 } },
            pointLabels: { color: colors.text, font: { size: 10, weight: 'bold' } },
            grid: { color: colors.grid },
            angleLines: { color: colors.grid }
          }
        }
      }
    });
  }
  const legEl = document.getElementById('monitor-duel-radar-legend');
  if (legEl) {
    legEl.innerHTML = `
      <span class="flex items-center gap-1.5 text-white font-semibold"><span class="w-2.5 h-2.5 rounded-full inline-block" style="background:${colors.cmpA};"></span> ${_escMonHtml(bShort)}</span>
      <span class="flex items-center gap-1.5 text-white font-semibold"><span class="w-2.5 h-2.5 rounded-full inline-block" style="background:${colors.cmpB};"></span> ${_escMonHtml(cShort)}</span>
    `;
  }

  // Why A / Why B
  const whysA = [];
  const whysB = [];
  const diffPush = (lbl, aVal, bVal, fmt) => {
    if (aVal > bVal * 1.07) whysA.push(`<strong>${_escMonHtml(lbl)}:</strong> ${fmt(aVal)} vs ${fmt(bVal)}`);
    else if (bVal > aVal * 1.07) whysB.push(`<strong>${_escMonHtml(lbl)}:</strong> ${fmt(bVal)} vs ${fmt(aVal)}`);
  };
  if (basePrice < candPrice * 0.94) whysA.push(`<strong>Economia direta:</strong> ${_fmtMonMoney(candPrice - basePrice)} mais barato hoje.`);
  if (candPrice < basePrice * 0.94) whysB.push(`<strong>Economia direta:</strong> ${_fmtMonMoney(basePrice - candPrice)} mais barato hoje.`);
  diffPush('Taxa de Atualização', Number(baseM.refresh_hz || 0), Number(candM.refresh_hz || 0), v => `${v}Hz`);
  diffPush('Pico HDR Real', Number(baseM.hdr_peak_nits || 0), Number(candM.hdr_peak_nits || 0), v => `${v} nits`);
  diffPush('Brilho SDR 100%', Number(baseM.sdr_peak_nits || 0), Number(candM.sdr_peak_nits || 0), v => `${v} nits`);
  diffPush('Cobertura DCI-P3', Number(baseM.gamut_dci_p3_pct || 0), Number(candM.gamut_dci_p3_pct || 0), v => `${v}%`);
  diffPush('Nitidez de Texto (PPI)', Number(baseM.ppi || 0), Number(candM.ppi || 0), v => `${v} PPI`);
  diffPush('Proteção contra Burn-In', baseM._subscores.longevity, candM._subscores.longevity, v => `${v}/100`);
  if (baseM.usbc_pd_w > candM.usbc_pd_w && baseM.usbc_pd_w >= 60) whysA.push(`<strong>USB-C Power Delivery ${baseM.usbc_pd_w}W</strong> carregando notebook no mesmo cabo.`);
  if (candM.usbc_pd_w > baseM.usbc_pd_w && candM.usbc_pd_w >= 60) whysB.push(`<strong>USB-C Power Delivery ${candM.usbc_pd_w}W</strong> carregando notebook no mesmo cabo.`);

  const whyAEl = document.getElementById('monitor-duel-why-a');
  if (whyAEl) whyAEl.innerHTML = `<div class="flex items-center justify-between border-b border-slate-800 pb-2"><span class="text-sm font-bold text-white">Por que escolher ${_escMonHtml(bShort)}?</span><span class="ui-badge ui-badge--a">A · Base</span></div><ul class="space-y-1.5 text-sm text-slate-300">${(whysA.length ? whysA : ['Conjunto técnico sólido — analise reviews, fringing e curva de preço abaixo.']).map(x => `<li class="flex items-start gap-2"><span style="color:${colors.cmpA};">•</span><span>${x}</span></li>`).join('')}</ul>`;
  const whyBEl = document.getElementById('monitor-duel-why-b');
  if (whyBEl) whyBEl.innerHTML = `<div class="flex items-center justify-between border-b border-slate-800 pb-2"><span class="text-sm font-bold text-white">Por que escolher ${_escMonHtml(cShort)}?</span><span class="ui-badge ui-badge--b">B · Candidato</span></div><ul class="space-y-1.5 text-sm text-slate-300">${(whysB.length ? whysB : ['Desempenho semelhante ao A — decida por preço promocional e ergonomia.']).map(x => `<li class="flex items-start gap-2"><span style="color:${colors.cmpB};">•</span><span>${x}</span></li>`).join('')}</ul>`;

  // 3. Reputable Sources & Reviews Card (no fabricated numeric sub-scores)
  const revEl = document.getElementById('monitor-duel-reviews-grid');
  if (revEl) {
    const renderRevCol = (m, slotBadge, toneCss) => {
      const revs = Array.isArray(m.reviews) ? m.reviews : [];
      const confBadge = m.spec_confidence === 'verified_curated'
        ? '<span class="ui-badge ui-badge--good">Curado / Fontes Públicas</span>'
        : '<span class="ui-badge">Ficha Oficial + Estimativa Painel</span>';
      const itemsHtml = revs.length ? revs.map(rv => {
        const href = _safeMonUrl(rv.url);
        return `
          <div class="p-3 rounded-lg bg-slate-900/90 border border-slate-800 space-y-1.5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span class="text-xs font-bold text-white">${_escMonHtml(rv.source || 'Fonte')}</span>
                <span class="ui-badge">${_escMonHtml(rv.status || 'Referência')}</span>
              </div>
              <span class="text-xs ui-mono font-semibold text-sky-300">${_escMonHtml(rv.rating_tier || '')}</span>
            </div>
            <p class="text-xs text-slate-300 leading-relaxed">${_escMonHtml(rv.summary || '')}</p>
            ${href ? `<a href="${_escMonHtml(href)}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 text-xs font-semibold text-sky-400 hover:underline">Abrir fonte oficial / review ↗</a>` : ''}
          </div>
        `;
      }).join('') : '<div class="text-xs text-slate-400 p-3 rounded-lg bg-slate-900 border border-slate-800">Sem links de review curados ainda — dados baseados na matriz e ficha do fabricante.</div>';
      return `
        <div class="rounded-xl p-4 bg-slate-950/80 border border-slate-800 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
            <div>
              <span class="ui-badge ${toneCss}">${slotBadge}</span>
              <h4 class="text-sm font-bold text-white mt-1">${_escMonHtml(shortMonitorName(m))}</h4>
            </div>
            ${confBadge}
          </div>
          <div class="space-y-2">${itemsHtml}</div>
        </div>
      `;
    };
    revEl.innerHTML = renderRevCol(baseM, 'A · Base', 'ui-badge--a') + renderRevCol(candM, 'B · Candidato', 'ui-badge--b');
  }

  // 4. Burn-In, Text Fringing & Coating Deep Card
  const burnEl = document.getElementById('monitor-duel-burnin-grid');
  if (burnEl) {
    const renderLongevityCol = (m, slotBadge, toneCss) => {
      const protections = Array.isArray(m.burn_in_protections) && m.burn_in_protections.length
        ? m.burn_in_protections.map(p => `<span class="ui-chip text-xs">${_escMonHtml(p)}</span>`).join('')
        : '<span class="text-xs text-slate-400">Sem mitigação ativa necessária (LCD)</span>';
      const riskScore = Number(m.burn_in_risk_score || 90);
      const riskTone = riskScore >= 85 ? 'ui-badge--good' : (riskScore >= 72 ? 'ui-badge--warn' : 'ui-badge--bad');
      return `
        <div class="rounded-xl p-4 bg-slate-950/80 border border-slate-800 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
            <span class="ui-badge ${toneCss}">${slotBadge} · ${_escMonHtml(m.panel_tech_label || m.panel_family)}</span>
            <span class="ui-badge ${riskTone}">Longevidade Painel: ${riskScore}/100</span>
          </div>
          <div class="grid grid-cols-2 gap-2 text-xs">
            <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
              <span class="text-slate-400 block">Risco Burn-In</span>
              <span class="text-white font-bold">${_escMonHtml(m.burn_in_risk || '--')}</span>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
              <span class="text-slate-400 block">Garantia BR / Burn-In</span>
              <span class="text-white font-bold">${m.warranty_years || 1} ano(s) • ${m.is_oled ? (m.burn_in_warranty_years > 0 ? m.burn_in_warranty_years + 'a contra burn-in' : 'Verificar termo') : 'Sem burn-in orgânico'}</span>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
              <span class="text-slate-400 block">Subpixel & Text Fringing</span>
              <span class="text-sky-300 font-bold">${_escMonHtml(m.subpixel_layout || 'RGB')}</span>
              <span class="block text-slate-300 mt-0.5">${_escMonHtml(m.text_fringing || '--')}</span>
            </div>
            <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
              <span class="text-slate-400 block">Acabamento & Reflexo</span>
              <span class="text-white font-bold">${_escMonHtml(m.coating || '--')}</span>
              <span class="block text-slate-300 mt-0.5">${_escMonHtml(m.reflection_handling || '--')}</span>
            </div>
          </div>
          <p class="text-xs text-slate-300 leading-relaxed">${_escMonHtml(m.burn_in_history || '')}</p>
          <div class="flex flex-wrap gap-1.5">${protections}</div>
        </div>
      `;
    };
    burnEl.innerHTML = renderLongevityCol(baseM, 'A · Base', 'ui-badge--a') + renderLongevityCol(candM, 'B · Candidato', 'ui-badge--b');
  }

  // 5. Thermometer & Scenarios
  const mSub = document.getElementById('monitor-duel-thermometer-subtitle');
  if (mSub) mSub.textContent = `Teto Justo p/ B: ${_fmtMonMoney(rel.fairMaxCandPrice)} (Delta máx ${_fmtMonDelta(rel.fairMaxDelta)})`;
  const mVal = document.getElementById('monitor-marker-delta-val');
  if (mVal) mVal.textContent = _fmtMonDelta(rel.actualDelta);
  const marker = document.getElementById('monitor-thermometer-marker');
  if (marker) {
    const baseZone = rel.color === 'emerald' ? 12.5 : (rel.color === 'sky' ? 37.5 : (rel.color === 'amber' ? 62.5 : 87.5));
    const nudge = Math.max(-6, Math.min(6, ((rel.actualDelta - rel.fairMaxDelta) / Math.max(300, basePrice * 0.12)) * 6));
    const pct = Math.max(6, Math.min(94, Math.round((baseZone + nudge) * 10) / 10));
    marker.style.left = `${pct}%`;
  }
  const scenEl = document.getElementById('monitor-duel-scenarios-grid');
  if (scenEl) {
    const promoB = Math.round(candM._targetPrice || candPrice * 0.88);
    const dPromo = promoB - basePrice;
    const kwhRate = 0.85;
    const calcYearEnergy = m => (((Number(m.power_sdr_w || 32) * 6 + Number(m.power_hdr_max_w || 55) * 2) / 1000) * 365 * kwhRate);
    const promoTxt = Math.abs(dPromo) < 0.5
      ? 'Empata com A!'
      : (dPromo < 0 ? `B fica ${_fmtMonMoney(Math.abs(dPromo))} mais barato!` : `Delta ${_fmtMonDelta(dPromo)}`);
    scenEl.innerHTML = `
      <div class="p-3 rounded-lg bg-slate-900 border border-slate-800"><span class="text-xs text-slate-400 block">Cenário Hoje (À Vista)</span><span class="text-sm font-bold text-white block mt-0.5">${_fmtMonMoney(candPrice)}</span><span class="text-xs ui-mono text-slate-300">Diferença: ${_fmtMonDelta(rel.actualDelta)}</span></div>
      <div class="p-3 rounded-lg bg-slate-900 border border-slate-800"><span class="text-xs text-slate-400 block">Se B atingir Preço Alvo (${_fmtMonMoney(promoB)})</span><span class="text-sm font-bold text-emerald-400 block mt-0.5">${promoTxt}</span><span class="text-xs ui-mono text-slate-400">Economia vs hoje: ${_fmtMonMoney(Math.max(0, candPrice - promoB), true)}</span></div>
      <div class="p-3 rounded-lg bg-slate-900 border border-slate-800"><span class="text-xs text-slate-400 block">Energia Estimada em 3 Anos (8h/dia)</span><span class="text-sm font-bold text-sky-300 block mt-0.5">B: ${_fmtMonMoney(calcYearEnergy(candM) * 3)}</span><span class="text-xs ui-mono text-slate-400">Base A: ${_fmtMonMoney(calcYearEnergy(baseM) * 3)} (R$ 0,85/kWh)</span></div>
    `;
  }

  // 6. Full 11-Section Technical Spec Sheet (Open by default + winner highlighting)
  const sheetEl = document.getElementById('monitor-duel-spec-sheet');
  if (sheetEl) {
    const bNameS = _escMonHtml(bShort);
    const cNameS = _escMonHtml(cShort);
    const boolStr = v => v ? '✓ Sim' : '✗ Não';
    const arrStr = arr => (Array.isArray(arr) && arr.length) ? arr.join(' • ') : '--';
    const cmpWin = (va, vb, mode = 'hi') => {
      const a = Number(va), b = Number(vb);
      if (!Number.isFinite(a) || !Number.isFinite(b) || Math.abs(a - b) < 1e-4) return '';
      if (mode === 'lo') return a < b ? 'a' : 'b';
      return a > b ? 'a' : 'b';
    };

    const sections = [
      {
        title: '1. Painel, Tecnologia & Qualidade Construtiva',
        rows: [
          ['Família & Tecnologia Real', `${baseM.panel_family} • ${baseM.panel_tech_label}`, `${candM.panel_family} • ${candM.panel_tech_label}`, ''],
          ['Subtipo Técnico', `${baseM.panel_subtype || '--'}`, `${candM.panel_subtype || '--'}`, ''],
          ['Revestimento (Coating)', baseM.coating || '--', candM.coating || '--', ''],
          ['Zonas Local Dimming', baseM.is_oled ? 'Por pixel (Auto-emissivo)' : (baseM.local_dimming_zones > 0 ? `${baseM.local_dimming_zones} zonas` : 'Global (Edge-lit)'), candM.is_oled ? 'Por pixel (Auto-emissivo)' : (candM.local_dimming_zones > 0 ? `${candM.local_dimming_zones} zonas` : 'Global (Edge-lit)'), ''],
          ['Score Qualidade de Painel / Construção', `${baseM.panel_quality_score || '--'}/100 • Chassi ${baseM.build_quality_score || '--'}/10`, `${candM.panel_quality_score || '--'}/100 • Chassi ${candM.build_quality_score || '--'}/10`, cmpWin(baseM.panel_quality_score, candM.panel_quality_score)],
          ['Resfriamento Interno', baseM.cooling_type || '--', candM.cooling_type || '--', ''],
          ['Notas de QC / Uniformidade', baseM.qc_notes || '--', candM.qc_notes || '--', '']
        ]
      },
      {
        title: '2. Tela, Resolução, Densidade & Curvatura',
        rows: [
          ['Tamanho & Formato', `${baseM.screen_inches}" (${baseM.aspect_ratio || '16:9'})`, `${candM.screen_inches}" (${candM.aspect_ratio || '16:9'})`, ''],
          ['Resolução Nativa', `${baseM.resolution_w} × ${baseM.resolution_h} (${baseM.resolution_label})`, `${candM.resolution_w} × ${candM.resolution_h} (${candM.resolution_label})`, cmpWin((baseM.resolution_w || 0) * (baseM.resolution_h || 0), (candM.resolution_w || 0) * (candM.resolution_h || 0))],
          ['Densidade de Pixels (PPI)', `${baseM.ppi || '--'} PPI`, `${candM.ppi || '--'} PPI`, cmpWin(baseM.ppi, candM.ppi)],
          ['Curvatura da Tela', baseM.curvature || 'Plano', candM.curvature || 'Plano', '']
        ]
      },
      {
        title: '3. Movimento, FPS / Hz & Input Lag',
        rows: [
          ['Taxa de Atualização Nativa', `${baseM.refresh_hz} Hz`, `${candM.refresh_hz} Hz`, cmpWin(baseM.refresh_hz, candM.refresh_hz)],
          ['Dual-Mode (FHD/Hz Extremo)', baseM.dual_mode ? `${baseM.dual_mode} (${baseM.dual_mode_hz}Hz)` : 'Não possui', candM.dual_mode ? `${candM.dual_mode} (${candM.dual_mode_hz}Hz)` : 'Não possui', ''],
          ['Tempo de Resposta (GtG)', `${baseM.response_gtg_ms} ms`, `${candM.response_gtg_ms} ms`, cmpWin(baseM.response_gtg_ms, candM.response_gtg_ms, 'lo')],
          ['Clareza de Movimento / Overshoot', `${baseM.motion_clarity_score || '--'}/10 • ${baseM.overshoot_level || '--'}`, `${candM.motion_clarity_score || '--'}/10 • ${candM.overshoot_level || '--'}`, cmpWin(baseM.motion_clarity_score, candM.motion_clarity_score)],
          ['Input Lag (Nativo / 60Hz)', `${baseM.input_lag_native_ms || '--'} ms / ${baseM.input_lag_60hz_ms || '--'} ms`, `${candM.input_lag_native_ms || '--'} ms / ${candM.input_lag_60hz_ms || '--'} ms`, cmpWin(baseM.input_lag_native_ms, candM.input_lag_native_ms, 'lo')]
        ]
      },
      {
        title: '4. VRR, G-Sync/FreeSync, VRR Flicker & Strobing',
        rows: [
          ['Suporte VRR & Faixa', `${boolStr(baseM.vrr_support)} (${baseM.vrr_min_hz || 48}–${baseM.vrr_max_hz || baseM.refresh_hz}Hz)`, `${boolStr(candM.vrr_support)} (${candM.vrr_min_hz || 48}–${candM.vrr_max_hz || candM.refresh_hz}Hz)`, ''],
          ['Certificações / Formatos VRR', baseM.vrr_formats || '--', candM.vrr_formats || '--', ''],
          ['LFC (Low Framerate Compensation)', boolStr(baseM.lfc_support), boolStr(candM.lfc_support), ''],
          ['VRR Flicker (Cintilação)', baseM.vrr_flicker || '--', candM.vrr_flicker || '--', ''],
          ['BFI / Backlight Strobing / ELMB', baseM.bfi_strobing || 'Não informado', candM.bfi_strobing || 'Não informado', ''],
          ['Compressão DSC Necessária', baseM.dsc_required || '--', candM.dsc_required || '--', '']
        ]
      },
      {
        title: '5. Brilho SDR/HDR, Contraste & ABL',
        rows: [
          ['Contraste Estático Nativo', baseM.contrast_native || '--', candM.contrast_native || '--', cmpWin(baseM.contrast_ratio_num, candM.contrast_ratio_num)],
          ['Brilho SDR (Típico/Pico · Mínimo)', `${baseM.sdr_peak_nits || '--'} nits (mín ${baseM.sdr_min_nits || '--'})`, `${candM.sdr_peak_nits || '--'} nits (mín ${candM.sdr_min_nits || '--'})`, cmpWin(baseM.sdr_peak_nits, candM.sdr_peak_nits)],
          ['Brilho HDR Pico / Janela 10% / 100%', `${baseM.hdr_peak_nits || '--'} / ${baseM.hdr_10_nits || '--'} / ${baseM.hdr_100_nits || '--'} nits`, `${candM.hdr_peak_nits || '--'} / ${candM.hdr_10_nits || '--'} / ${candM.hdr_100_nits || '--'} nits`, cmpWin(baseM.hdr_peak_nits, candM.hdr_peak_nits)],
          ['Certificação VESA HDR', baseM.hdr_cert || 'SDR', candM.hdr_cert || 'SDR', ''],
          ['Comportamento de ABL (Auto Brightness)', baseM.abl_aggressiveness || '--', candM.abl_aggressiveness || '--', '']
        ]
      },
      {
        title: '6. Cobertura de Cores & Precisão de Fábrica',
        rows: [
          ['Gamut sRGB / DCI-P3', `${_fmtMonPct(baseM.gamut_srgb_pct)} / ${_fmtMonPct(baseM.gamut_dci_p3_pct)}`, `${_fmtMonPct(candM.gamut_srgb_pct)} / ${_fmtMonPct(candM.gamut_dci_p3_pct)}`, cmpWin(baseM.gamut_dci_p3_pct, candM.gamut_dci_p3_pct)],
          ['AdobeRGB / Rec.2020', `${_fmtMonPct(baseM.gamut_adobe_rgb_pct)} / ${_fmtMonPct(baseM.gamut_rec2020_pct)}`, `${_fmtMonPct(candM.gamut_adobe_rgb_pct)} / ${_fmtMonPct(candM.gamut_rec2020_pct)}`, cmpWin(baseM.gamut_rec2020_pct, candM.gamut_rec2020_pct)],
          ['Profundidade de Cor', baseM.color_depth_bits || '--', candM.color_depth_bits || '--', ''],
          ['Precisão sRGB (ΔE Médio / Máx)', `ΔE ${baseM.delta_e_srgb_avg || '--'} (máx ${baseM.delta_e_max || '--'})`, `ΔE ${candM.delta_e_srgb_avg || '--'} (máx ${candM.delta_e_max || '--'})`, cmpWin(baseM.delta_e_srgb_avg, candM.delta_e_srgb_avg, 'lo')],
          ['Calibração de Fábrica & sRGB Clamp', `${boolStr(baseM.factory_calibrated)} • Clamp: ${boolStr(baseM.srgb_clamp_mode)}`, `${boolStr(candM.factory_calibrated)} • Clamp: ${boolStr(candM.srgb_clamp_mode)}`, ''],
          ['Notas de Calibração', baseM.calibration_notes || '--', candM.calibration_notes || '--', '']
        ]
      },
      {
        title: '7. Nitidez de Texto, Text Fringing & Conforto Ocular',
        rows: [
          ['Layout de Subpixels', baseM.subpixel_layout || '--', candM.subpixel_layout || '--', ''],
          ['Text Fringing & Clareza de Texto', `${baseM.text_fringing || '--'} (${baseM.text_clarity_score || '--'}/10)`, `${candM.text_fringing || '--'} (${candM.text_clarity_score || '--'}/10)`, cmpWin(baseM.text_clarity_score, candM.text_clarity_score)],
          ['Tratamento de Reflexos', baseM.reflection_handling || '--', candM.reflection_handling || '--', ''],
          ['Flicker-Free / Low Blue Light', `${boolStr(baseM.flicker_free)} / ${boolStr(baseM.low_blue_light)}`, `${boolStr(candM.flicker_free)} / ${boolStr(candM.low_blue_light)}`, '']
        ]
      },
      {
        title: '8. Ângulos de Visão',
        rows: [
          ['Ângulo Nominal (H / V) & Score', `${baseM.viewing_angle_h || 178}° / ${baseM.viewing_angle_v || 178}° (${baseM.viewing_angle_score || '--'}/10)`, `${candM.viewing_angle_h || 178}° / ${candM.viewing_angle_v || 178}° (${candM.viewing_angle_score || '--'}/10)`, cmpWin(baseM.viewing_angle_score, candM.viewing_angle_score)],
          ['Comportamento Real Lateral/Vertical', baseM.viewing_angle_notes || '--', candM.viewing_angle_notes || '--', '']
        ]
      },
      {
        title: '9. Histórico de Burn-In, Garantia & Proteções',
        rows: [
          ['Risco & Score de Longevidade', `${baseM.burn_in_risk || '--'} (${baseM.burn_in_risk_score || '--'}/100)`, `${candM.burn_in_risk || '--'} (${candM.burn_in_risk_score || '--'}/100)`, cmpWin(baseM.burn_in_risk_score, candM.burn_in_risk_score)],
          ['Garantia Total / Cobertura Burn-In', `${baseM.warranty_years || 1} ano(s) • Burn-in: ${baseM.burn_in_warranty_years ? baseM.burn_in_warranty_years + 'a' : (baseM.is_oled ? 'Consultar termo' : 'N/A (LCD)')}`, `${candM.warranty_years || 1} ano(s) • Burn-in: ${candM.burn_in_warranty_years ? candM.burn_in_warranty_years + 'a' : (candM.is_oled ? 'Consultar termo' : 'N/A (LCD)')}`, ''],
          ['Histórico Real da Arquitetura', baseM.burn_in_history || '--', candM.burn_in_history || '--', ''],
          ['Proteções Ativas / OLED Care', arrStr(baseM.burn_in_protections), arrStr(candM.burn_in_protections), '']
        ]
      },
      {
        title: '10. Consumo de Energia & Qualidade de Áudio',
        rows: [
          ['Consumo SDR / HDR Máx / Standby', `${baseM.power_sdr_w || '--'}W / ${baseM.power_hdr_max_w || '--'}W / ${baseM.power_standby_w ?? '--'}W`, `${candM.power_sdr_w || '--'}W / ${candM.power_hdr_max_w || '--'}W / ${candM.power_standby_w ?? '--'}W`, cmpWin(baseM.power_sdr_w, candM.power_sdr_w, 'lo')],
          ['Alto-Falantes Integrados & Potência', `${boolStr(baseM.has_speakers)} (${baseM.speaker_watts || 'Não possui'})`, `${boolStr(candM.has_speakers)} (${candM.speaker_watts || 'Não possui'})`, cmpWin(baseM.speaker_quality_score, candM.speaker_quality_score)],
          ['Qualidade / Saídas de Áudio', baseM.audio_notes || '--', candM.audio_notes || '--', '']
        ]
      },
      {
        title: '11. Conectividade, Ergonomia & Extras',
        rows: [
          ['HDMI / DisplayPort', `${baseM.hdmi_ports || '--'} • ${baseM.dp_ports || '--'}`, `${candM.hdmi_ports || '--'} • ${candM.dp_ports || '--'}`, ''],
          ['USB-C Power Delivery & Hub USB', `${baseM.usbc_pd_w ? baseM.usbc_pd_w + 'W PD' : 'Sem PD'} • ${baseM.usb_hub_ports || 0} portas USB`, `${candM.usbc_pd_w ? candM.usbc_pd_w + 'W PD' : 'Sem PD'} • ${candM.usb_hub_ports || 0} portas USB`, cmpWin(baseM.usbc_pd_w, candM.usbc_pd_w)],
          ['KVM Switch & PiP / PbP', `KVM: ${boolStr(baseM.has_kvm)} • PiP/PbP: ${boolStr(baseM.has_pip_pbp)}`, `KVM: ${boolStr(candM.has_kvm)} • PiP/PbP: ${boolStr(candM.has_pip_pbp)}`, ''],
          ['Ergonomia (Altura / Pivô / Giro)', `${boolStr(baseM.has_height_adjust)} / ${boolStr(baseM.has_pivot)} / ${boolStr(baseM.has_swivel)}`, `${boolStr(candM.has_height_adjust)} / ${boolStr(candM.has_pivot)} / ${boolStr(candM.has_swivel)}`, ''],
          ['VESA / Peso / Sistema Smart', `${baseM.vesa_mount || '--'} • ${baseM.weight_kg || '--'}kg • Smart: ${baseM.smart_os || 'Não'}`, `${candM.vesa_mount || '--'} • ${candM.weight_kg || '--'}kg • Smart: ${candM.smart_os || 'Não'}`, ''],
          ['Recursos Extras Listados', arrStr(baseM.extra_features), arrStr(candM.extra_features), '']
        ]
      }
    ];

    sheetEl.innerHTML = sections.map(sec => `
      <div class="rounded-xl bg-slate-950/70 border border-slate-800 overflow-hidden">
        <div class="px-4 py-2 bg-slate-900/90 border-b border-slate-800 text-xs font-bold text-slate-200 uppercase tracking-wider">${sec.title}</div>
        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead>
              <tr class="border-b border-slate-800/80 text-slate-400">
                <th class="text-left py-2 px-3 w-1/3">Especificação</th>
                <th class="text-left py-2 px-3 w-1/3" style="color:${colors.cmpAText};">A · ${bNameS}</th>
                <th class="text-left py-2 px-3 w-1/3" style="color:${colors.cmpBText};">B · ${cNameS}</th>
              </tr>
            </thead>
            <tbody>
              ${sec.rows.map(r => {
                const win = r[3] || '';
                const clsA = win === 'a' ? 'text-emerald-300 font-bold' : 'text-slate-100';
                const clsB = win === 'b' ? 'text-emerald-300 font-bold' : 'text-slate-100';
                return `<tr>
                  <td class="py-2 px-3 text-slate-400 font-medium">${_escMonHtml(r[0])}</td>
                  <td data-label="A · ${bNameS}" class="py-2 px-3 ui-mono ${clsA}">${_escMonHtml(r[1])}${win === 'a' ? ' ★' : ''}</td>
                  <td data-label="B · ${cNameS}" class="py-2 px-3 ui-mono ${clsB}">${_escMonHtml(r[2])}${win === 'b' ? ' ★' : ''}</td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `).join('');
  }

  // 7. Daily Price History Chart
  const histCanvas = document.getElementById('chart-monitor-duel-history');
  const histNoteEl = document.getElementById('monitor-duel-history-note');
  if (histCanvas && typeof Chart !== 'undefined') {
    _destroyMonChartSafe('duelHistory');
    const histA = Array.isArray(baseM.history) ? baseM.history : [];
    const histB = Array.isArray(candM.history) ? candM.history : [];
    const dateSet = Array.from(new Set([...histA.map(h => h.date), ...histB.map(h => h.date)])).filter(Boolean).sort();
    if (histNoteEl) {
      if (histA.length <= 1 && histB.length <= 1) {
        histNoteEl.textContent = 'Modelos recém-catalogados sem série longa no Zoom BR — exibindo cotação verificada de hoje; o gráfico acumula novos dias automaticamente a cada coleta.';
        histNoteEl.classList.remove('hidden');
      } else {
        histNoteEl.textContent = `A: ${histA.length} dia(s) de histórico • B: ${histB.length} dia(s) de histórico reais (Zoom BR).`;
        histNoteEl.classList.remove('hidden');
      }
    }
    const mapA = Object.fromEntries(histA.map(h => [h.date, h.price]));
    const mapB = Object.fromEntries(histB.map(h => [h.date, h.price]));
    const labels = dateSet.length ? dateSet : ['Hoje'];
    const dataA = labels.map(d => mapA[d] ?? (dateSet.length ? null : basePrice));
    const dataB = labels.map(d => mapB[d] ?? (dateSet.length ? null : candPrice));
    const multiYear = labels.length > 1 && labels[0].slice(0, 4) !== labels[labels.length - 1].slice(0, 4);
    const fmtDateLbl = d => (d && d.length >= 10)
      ? (multiYear ? `${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(2, 4)}` : `${d.slice(8, 10)}/${d.slice(5, 7)}`)
      : (d || '');
    const ptRadius = labels.length > 90 ? 0 : (labels.length <= 3 ? 5 : 2);
    _monCharts.duelHistory = new Chart(histCanvas, {
      type: labels.length <= 1 ? 'bar' : 'line',
      data: {
        labels: labels.map(fmtDateLbl),
        datasets: [
          { label: bShort, data: dataA, borderColor: colors.cmpA, backgroundColor: colors.cmpAFill, borderWidth: 2, tension: 0.25, spanGaps: true, pointRadius: ptRadius, pointHoverRadius: 5 },
          { label: cShort, data: dataB, borderColor: colors.cmpB, backgroundColor: colors.cmpBFill, borderWidth: 2, tension: 0.25, spanGaps: true, pointRadius: ptRadius, pointHoverRadius: 5 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: { legend: { labels: { color: colors.text, boxWidth: 10, font: { size: 11 } } } },
        scales: {
          x: { ticks: { color: colors.muted, maxTicksLimit: 9 }, grid: { color: colors.grid } },
          y: { ticks: { color: colors.muted, callback: v => _fmtMonMoney(v, true) }, grid: { color: colors.grid } }
        }
      }
    });
  }

  // 8. Alternatives in Same Price Range
  const altEl = document.getElementById('monitor-duel-alternatives-list');
  if (altEl) {
    const midPrice = (basePrice + candPrice) / 2;
    const alts = pool
      .filter(m => m.slug !== baseM.slug && m.slug !== candM.slug)
      .map(m => ({ m, dist: Math.abs(Number(m.price_brl || 0) - midPrice) }))
      .sort((a, b) => (b.m._myCBScore * 32 - a.dist * 0.012) - (a.m._myCBScore * 32 - b.dist * 0.012))
      .slice(0, 5);
    altEl.innerHTML = alts.map(({ m }) => `
      <div class="flex items-center justify-between gap-2 p-2.5 rounded-lg bg-slate-950 border border-slate-800 hover:border-sky-500/40 transition">
        <div class="min-w-0">
          <div class="text-xs font-bold text-white truncate">${_escMonHtml(shortMonitorName(m))}</div>
          <div class="text-xs text-slate-400 ui-mono">${_escMonHtml(m.panel_tech_label)} • ${m.refresh_hz}Hz • C/B ${m._myCBScore}</div>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <span class="text-xs ui-mono font-bold text-emerald-400">${_fmtMonMoney(m.price_brl)}</span>
          <button type="button" onclick="sendMonitorToDuel('${_escMonHtml(m.slug)}','cand')" class="ui-btn ui-btn--sm">Comparar B</button>
        </div>
      </div>
    `).join('') || '<div class="text-xs text-slate-400">Sem alternativas próximas carregadas.</div>';
  }
}

// ============================================================================
// SECTION D: CUSTO-BENEFÍCIO TABLE, PANEL CHIPS & SCATTER PLOT
// ============================================================================
function setMonitorPanelFilter(key) {
  _monPanelFilter = key || 'ALL';
  renderMonitorCBTable();
}

function setMonitorUsageProfile(prof) {
  if (!MON_USAGE_PROFILES[prof]) return;
  _monUsageProfile = prof;
  const st = _ensureMonState();
  st.monitorUsageProfile = prof;
  if (st.monitorBuilder) {
    st.monitorBuilder.useCase = prof;
    _saveMonitorBuilderPrefs(st.monitorBuilder);
  }
  enrichMonitorsWithContextualMetrics(prof);
  if (typeof renderMonitorCBTable === 'function') renderMonitorCBTable();
  if (typeof renderMonitorDuelAnalysis === 'function') renderMonitorDuelAnalysis();
  if (typeof renderMonitorBuilder === 'function') renderMonitorBuilder();
  if (typeof renderMonitorSimulator === 'function' && document.getElementById('sim-monitor-root')) renderMonitorSimulator();
  if (typeof renderConfigMonitorSection === 'function') renderConfigMonitorSection();
}

function toggleMonitorCBFeature(featKey) {
  if (featKey in _monCbFeatures) {
    _monCbFeatures[featKey] = !_monCbFeatures[featKey];
    renderMonitorCBTable();
  }
}

function setMonitorCBSort(col) {
  if (_monCbSortCol === col) _monCbSortDir = _monCbSortDir === 'desc' ? 'asc' : 'desc';
  else {
    _monCbSortCol = col;
    _monCbSortDir = (col === 'price' || col === 'target' || col === 'name') ? 'asc' : 'desc';
  }
  renderMonitorCBTable();
}

function setMonitorCBChartMetric(metric) {
  _monCbChartMetric = metric === 'benchmark' ? 'benchmark' : 'benefit';
  const btnB = document.getElementById('monitor-cb-chart-btn-benefit');
  const btnS = document.getElementById('monitor-cb-chart-btn-benchmark');
  if (btnB) btnB.classList.toggle('is-active', _monCbChartMetric === 'benefit');
  if (btnS) btnS.classList.toggle('is-active', _monCbChartMetric === 'benchmark');
  renderMonitorCBTable();
}

function _renderMonitorCBPanelChipsAndControls(pool) {
  const chipsHost = document.getElementById('monitor-cb-panel-chips');
  if (chipsHost) {
    chipsHost.innerHTML = MON_PANEL_CHIPS.map(ch => {
      const cnt = pool.filter(m => monitorMatchesPanelFilter(m, ch.key)).length;
      const isAct = _monPanelFilter === ch.key;
      const zeroCls = cnt === 0 ? 'ui-chip--empty' : '';
      return `<button type="button" onclick="setMonitorPanelFilter('${_escMonHtml(ch.key)}')" data-mon-panel-chip="${_escMonHtml(ch.key)}" class="ui-chip ${isAct ? 'is-active' : ''} ${zeroCls}">${_escMonHtml(ch.label)} <span class="ui-mono mon-chip-count">(${cnt})</span></button>`;
    }).join('');
  }

  const profHost = document.getElementById('monitor-cb-profile-pills');
  if (profHost) {
    profHost.innerHTML = Object.entries(MON_USAGE_PROFILES).map(([k, p]) => `
      <button type="button" onclick="setMonitorUsageProfile('${k}')" class="ui-chip ${_monUsageProfile === k ? 'is-active' : ''}" title="${_escMonHtml(p.desc)}">${_escMonHtml(p.label)}</button>
    `).join('');
  }

  const featHost = document.getElementById('monitor-cb-feature-chips');
  if (featHost) {
    const fDefs = [
      { k: 'vrr', lbl: 'VRR / FreeSync / G-Sync' },
      { k: 'usbc', lbl: 'USB-C PD' },
      { k: 'kvm', lbl: 'KVM Integrado' },
      { k: 'burninWarranty', lbl: 'Garantia Burn-In OLED' },
      { k: 'speakers', lbl: 'Som Integrado' }
    ];
    featHost.innerHTML = fDefs.map(f => `
      <button type="button" onclick="toggleMonitorCBFeature('${f.k}')" class="ui-chip ${_monCbFeatures[f.k] ? 'is-active' : ''}">${_escMonHtml(f.lbl)}</button>
    `).join('');
  }
}

function renderMonitorCBTable() {
  const pool = getMonitorPool();
  const tbody = document.getElementById('monitor-cb-table-body');
  if (!tbody) return;
  if (!pool.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="text-center py-4 text-slate-400">Nenhum monitor carregado na base.</td></tr>';
    return;
  }
  const st = _ensureMonState();
  enrichMonitorsWithContextualMetrics();
  _renderMonitorCBPanelChipsAndControls(pool);

  const profObj = MON_USAGE_PROFILES[_monUsageProfile] || MON_USAGE_PROFILES.mixed;
  const pillEl = document.getElementById('monitor-cb-intensity-pill');
  if (pillEl) {
    pillEl.textContent = `Perfil: ${profObj.label} • ${pool.length} monitores BR (${pool.filter(m => m.is_lcd).length} LCD / ${pool.filter(m => m.is_oled).length} OLED)`;
  }

  const q = (document.getElementById('monitor-cb-search')?.value || '').trim().toLowerCase();
  const fRes = document.getElementById('monitor-cb-filter-resolution')?.value || 'ALL';
  const fSize = document.getElementById('monitor-cb-filter-size')?.value || 'ALL';
  const fMinHz = parseInt(document.getElementById('monitor-cb-filter-hz')?.value || '0', 10) || 0;
  const fCoat = document.getElementById('monitor-cb-filter-coating')?.value || 'ALL';
  const relSlug = document.getElementById('monitor-cb-filter-base-rel')?.value || st.monitorCbRelBaseSlug;
  if (relSlug) st.monitorCbRelBaseSlug = relSlug;
  const relBase = findMonitorBySlug(relSlug) || pool[0];

  const rows = pool.filter(m => {
    if (!monitorMatchesPanelFilter(m, _monPanelFilter)) return false;
    if (q) {
      const hay = `${m.name} ${m.brand} ${m.model_code} ${m.panel_tech_label} ${m.resolution_label} ${m.hdr_cert}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    if (fRes !== 'ALL' && m.resolution_label !== fRes) return false;
    if (fSize === 'le25' && Number(m.screen_inches || 0) > 25.5) return false;
    if (fSize === '27' && (Number(m.screen_inches || 0) < 26 || Number(m.screen_inches || 0) > 28.5)) return false;
    if (fSize === '32plus' && Number(m.screen_inches || 0) < 30) return false;
    if (fSize === 'uw' && !/21:9|32:9|ultrawide|5k2k/i.test(`${m.aspect_ratio} ${m.resolution_label} ${m.name}`)) return false;
    if (fMinHz > 0 && Number(m.refresh_hz || 0) < fMinHz && Number(m.dual_mode_hz || 0) < fMinHz) return false;
    if (fCoat === 'GLOSSY' && !/glossy/i.test(String(m.coating || ''))) return false;
    if (fCoat === 'MATTE' && /glossy/i.test(String(m.coating || ''))) return false;
    if (_monCbFeatures.vrr && !m.vrr_support) return false;
    if (_monCbFeatures.usbc && Number(m.usbc_pd_w || 0) <= 0) return false;
    if (_monCbFeatures.kvm && !m.has_kvm) return false;
    if (_monCbFeatures.burninWarranty && !(m.is_oled && Number(m.burn_in_warranty_years || 0) >= 2)) return false;
    if (_monCbFeatures.speakers && !m.has_speakers) return false;
    return true;
  });

  rows.sort((a, b) => {
    let va = 0, vb = 0;
    if (_monCbSortCol === 'name') return _monCbSortDir === 'asc' ? a.name.localeCompare(b.name) : b.name.localeCompare(a.name);
    if (_monCbSortCol === 'price') { va = a._effectivePrice; vb = b._effectivePrice; }
    else if (_monCbSortCol === 'target') { va = a._targetPrice; vb = b._targetPrice; }
    else if (_monCbSortCol === 'hz') { va = Number(a.refresh_hz || 0); vb = Number(b.refresh_hz || 0); }
    else if (_monCbSortCol === 'hdr') { va = Number(a.hdr_peak_nits || a.sdr_peak_nits || 0); vb = Number(b.hdr_peak_nits || b.sdr_peak_nits || 0); }
    else if (_monCbSortCol === 'score') { va = a._compositeScore; vb = b._compositeScore; }
    else { va = a._myCBScore; vb = b._myCBScore; }
    return _monCbSortDir === 'asc' ? va - vb : vb - va;
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="text-center py-4 text-slate-400">Nenhum monitor corresponde aos filtros selecionados. Experimente limpar algum filtro ou alternar o subtipo de painel.</td></tr>';
  } else {
    tbody.innerHTML = rows.map((m, idx) => {
      const ps = m.price_stats || {};
      const tgt = Number(m._targetPrice || m.price_brl * 0.88);
      const spark = typeof renderPriceSparklineSVG === 'function' ? renderPriceSparklineSVG(m, m.price_brl, tgt) : '';
      const relGain = relBase ? (((m._compositeScore - relBase._compositeScore) / Math.max(1, relBase._compositeScore)) * 100) : 0;
      const relStr = m.slug === relBase?.slug ? '<span class="ui-badge ui-badge--a">Base</span>'
        : `<span class="ui-mono font-bold ${relGain >= 0 ? 'text-emerald-400' : 'text-rose-400'}">${relGain >= 0 ? '+' : ''}${Math.round(relGain)}%</span>`;
      const cbTone = m._myCBScore >= 75 ? 'text-emerald-400' : (m._myCBScore >= 52 ? 'text-sky-300' : 'text-amber-300');
      const panelTag = m.is_tandem ? 'text-purple-300' : (m.is_oled ? 'text-sky-300' : (m.is_miniled ? 'text-amber-300' : 'text-slate-300'));
      const safeImg = _safeMonUrl(m.image_url);
      const safeOffer = _safeMonUrl(m.offer_url);
      const pcFits = _evalMonitorAgainstTargets(m, _monUsageProfile);
      const pcFitPillsHtml = _renderMonitorPcFitBadgesCompact(pcFits);
      const promoBadgeHtml = m._activePromo ? `<span class="ui-badge ui-badge--good">Promo ${_fmtMonMoney(m._activePromo.price_brl)}</span>` : '';
      return `
        <tr>
          <td data-label="#" class="ui-mono text-xs text-slate-400">${idx + 1}</td>
          <td data-label="Monitor">
            <div class="flex items-center gap-2.5">
              ${safeImg ? `<img src="${_escMonHtml(safeImg)}" alt="" class="w-9 h-9 rounded-lg object-contain bg-slate-950 border border-slate-800 p-0.5 shrink-0" loading="lazy" onerror="this.classList.add('hidden')">` : ''}
              <div class="min-w-0">
                <div class="font-bold text-slate-100 text-sm truncate mon-name-trunc" title="${_escMonHtml(m.name)}">${_escMonHtml(shortMonitorName(m))}</div>
                <div class="text-xs ui-mono ${panelTag}">${_escMonHtml(m.panel_tech_label || m.panel_family)}</div>
                ${(promoBadgeHtml || pcFitPillsHtml) ? `<div class="flex flex-wrap items-center gap-1 mt-1">${promoBadgeHtml} ${pcFitPillsHtml}</div>` : ''}
              </div>
            </div>
          </td>
          <td data-label="Tela & Hz" class="text-center ui-mono text-xs">
            <span class="font-bold text-slate-100">${m.screen_inches}" ${_escMonHtml(m.resolution_label)}</span>
            <span class="block text-sky-300">${m.refresh_hz}Hz${m.dual_mode_hz ? ` / ${m.dual_mode_hz}Hz` : ''} • ${m.ppi} PPI</span>
          </td>
          <td data-label="Cor & HDR" class="text-center text-xs ui-mono">
            <span class="text-amber-300">${m.hdr_peak_nits || m.sdr_peak_nits} nits • ${_escMonHtml(m.is_oled ? '∞' : (m.contrast_native || '1000:1').split(' ')[0])}</span>
            <span class="block text-slate-400">P3 ${_fmtMonPct(m.gamut_dci_p3_pct)} • ΔE ${m.delta_e_srgb_avg}</span>
          </td>
          <td data-label="Preço Hoje" class="text-right ui-mono">
            <span class="font-bold text-white text-sm">${_fmtMonMoney(m._effectivePrice)}</span>
            <span class="block text-xs text-slate-400">${_escMonHtml(m.store_name || 'Zoom BR')}</span>
          </td>
          <td data-label="Alvo 90d" class="text-right ui-mono text-xs text-emerald-300">${_fmtMonMoney(tgt)}</td>
          <td data-label="Curva" class="text-center">${spark}</td>
          <td data-label="C/B & Score" class="text-center">
            <span class="ui-mono font-black text-sm ${cbTone}">${m._myCBScore}</span>
            <span class="block text-xs text-slate-400 ui-mono">Score ${m._compositeScore}</span>
          </td>
          <td data-label="vs Base" class="text-right text-xs">${relStr}</td>
          <td data-label="Ações" class="text-center">
            <div class="flex items-center justify-center gap-1">
              <button type="button" onclick="sendMonitorToDuel('${_escMonHtml(m.slug)}','cand')" class="ui-btn ui-btn--sm" title="Comparar no Duelo 1v1">VS</button>
              <button type="button" onclick="sendMonitorToSimulator('${_escMonHtml(m.slug)}','a')" class="ui-btn ui-btn--sm" title="Abrir no Simulador">Sim</button>
              ${safeOffer ? `<a href="${_escMonHtml(safeOffer)}" target="_blank" rel="noopener noreferrer" class="ui-btn ui-btn--sm" title="Ver oferta">↗</a>` : ''}
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }

  const scCanvas = document.getElementById('chart-monitor-cb-scatter');
  if (scCanvas && typeof Chart !== 'undefined') {
    _destroyMonChartSafe('cbScatter');
    const colors = _monThemeColors();
    const pts = rows.map(m => ({
      x: Number(m._effectivePrice || m.price_brl || 0),
      y: _monCbChartMetric === 'benchmark' ? Number(m._compositeScore || 50) : Number(m._myCBScore || 50),
      m
    }));
    _monCharts.cbScatter = new Chart(scCanvas, {
      type: 'scatter',
      data: {
        datasets: [{
          label: 'Monitores BR',
          data: pts,
          backgroundColor: pts.map(p => p.m.is_tandem ? colors.cmpB : (p.m.is_oled ? colors.cmpA : (p.m.is_miniled ? colors.warn : colors.good))),
          pointRadius: 6,
          pointHoverRadius: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        onClick: (_, els) => {
          if (els && els.length) {
            const pt = pts[els[0].index];
            if (pt && pt.m) sendMonitorToDuel(pt.m.slug, 'cand');
          }
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => {
                const p = ctx.raw;
                return `${shortMonitorName(p.m)} (${p.m.panel_tech_label}) — ${_fmtMonMoney(p.x)} (${_monCbChartMetric === 'benchmark' ? 'Score' : 'C/B'} ${p.y}/100)`;
              }
            }
          }
        },
        scales: {
          x: { ticks: { color: colors.muted, callback: v => _fmtMonMoney(v, true) }, grid: { color: colors.grid } },
          y: { min: 0, max: 105, ticks: { color: colors.muted }, grid: { color: colors.grid } }
        }
      }
    });
  }
}

// ============================================================================
// SECTION E: OBJETIVO (MONITOR RECOMMENDER)
// ============================================================================
function updateMonitorBuilderField(field, val) {
  const st = _ensureMonState();
  const b = st.monitorBuilder;
  if (field === 'budget') {
    b.budget = Math.max(400, parseFloat(val) || 400);
  } else {
    b[field] = val;
  }
  _saveMonitorBuilderPrefs(b);
  if (field === 'useCase' && MON_USAGE_PROFILES[val]) {
    _monUsageProfile = val;
    st.monitorUsageProfile = val;
    enrichMonitorsWithContextualMetrics(val);
    if (typeof renderMonitorCBTable === 'function') renderMonitorCBTable();
    if (typeof renderMonitorDuelAnalysis === 'function') renderMonitorDuelAnalysis();
    if (typeof renderMonitorSimulator === 'function' && document.getElementById('sim-monitor-root')) renderMonitorSimulator();
  } else if (field === 'pcSource') {
    if (typeof renderMonitorCBTable === 'function') renderMonitorCBTable();
    if (typeof renderMonitorDuelAnalysis === 'function') renderMonitorDuelAnalysis();
    if (typeof renderMonitorSimulator === 'function' && document.getElementById('sim-monitor-root')) renderMonitorSimulator();
  }
  renderMonitorBuilder();
  renderConfigMonitorSection();
}

function _renderMonitorGoalFieldsHTML(b, idPrefix) {
  const sym = (typeof STATE !== 'undefined' && STATE.market && STATE.market.monetary && STATE.market.monetary.currency_symbol) || 'R$';
  const pfx = _escMonHtml(idPrefix || 'mon-goal');
  return `
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
      <div class="space-y-1 text-xs">
        <label for="${pfx}-budget" class="text-slate-400 font-semibold block">Orçamento Máximo (${_escMonHtml(sym)})</label>
        <input id="${pfx}-budget" type="number" min="400" step="200" value="${Number(b.budget) || 4800}" onchange="updateMonitorBuilderField('budget', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white ui-mono" />
      </div>
      <div class="space-y-1 text-xs">
        <label for="${pfx}-useCase" class="text-slate-400 font-semibold block">Uso Principal</label>
        <select id="${pfx}-useCase" onchange="updateMonitorBuilderField('useCase', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
          ${Object.entries(MON_USAGE_PROFILES).map(([k, p]) => `<option value="${k}" ${b.useCase === k ? 'selected' : ''}>${_escMonHtml(p.label)}</option>`).join('')}
        </select>
      </div>
      <div class="space-y-1 text-xs">
        <label for="${pfx}-roomLight" class="text-slate-400 font-semibold block">Iluminação da Sala</label>
        <select id="${pfx}-roomLight" onchange="updateMonitorBuilderField('roomLight', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
          <option value="bright" ${b.roomLight === 'bright' ? 'selected' : ''}>Sala Clara / Janela Direta</option>
          <option value="mixed" ${b.roomLight === 'mixed' ? 'selected' : ''}>Iluminação Controlada</option>
          <option value="dark" ${b.roomLight === 'dark' ? 'selected' : ''}>Quarto Escuro / Cinema</option>
        </select>
      </div>
      <div class="space-y-1 text-xs">
        <label for="${pfx}-deskDepth" class="text-slate-400 font-semibold block">Profundidade da Mesa</label>
        <select id="${pfx}-deskDepth" onchange="updateMonitorBuilderField('deskDepth', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
          <option value="compact" ${b.deskDepth === 'compact' ? 'selected' : ''}>Compacta (&lt; 60 cm · Ideal 24-27")</option>
          <option value="normal" ${b.deskDepth === 'normal' ? 'selected' : ''}>Média (60–80 cm)</option>
          <option value="deep" ${b.deskDepth === 'deep' ? 'selected' : ''}>Funda (&gt; 80 cm · Ideal 32–45")</option>
        </select>
      </div>
      <div class="space-y-1 text-xs">
        <label for="${pfx}-burnInComfort" class="text-slate-400 font-semibold block">Tolerância a Burn-In</label>
        <select id="${pfx}-burnInComfort" onchange="updateMonitorBuilderField('burnInComfort', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
          <option value="strict" ${b.burnInComfort === 'strict' ? 'selected' : ''}>Zero Risco (Prefiro LCD / Mini-LED)</option>
          <option value="balanced" ${b.burnInComfort === 'balanced' ? 'selected' : ''}>Equilibrado (OLED c/ garantia/cuidados)</option>
          <option value="carefree" ${b.burnInComfort === 'carefree' ? 'selected' : ''}>Foco em Imagem Máxima</option>
        </select>
      </div>
    </div>
  `;
}

function renderMonitorBuilder() {
  const host = document.getElementById('builder-monitor-view');
  const pool = getMonitorPool();
  if (!host || !pool.length) return;
  const st = _ensureMonState();
  const b = st.monitorBuilder;
  enrichMonitorsWithContextualMetrics(b.useCase || 'mixed');

  const withinBudget = pool.filter(m => Number(m._effectivePrice || m.price_brl) <= b.budget);
  const candidates = (withinBudget.length ? withinBudget : pool.slice().sort((a, b2) => a.price_brl - b2.price_brl).slice(0, 12));
  const budgetBadge = withinBudget.length
    ? `${withinBudget.length} modelos até ${_fmtMonMoney(b.budget)}`
    : `0 até ${_fmtMonMoney(b.budget)} (12 mais baratos)`;

  const ranked = candidates.map(m => {
    let fit = m._compositeScore * 0.65 + m._myCBScore * 0.25;
    const notes = [];
    const pcFits = _evalMonitorAgainstTargets(m, b.useCase || 'mixed');
    const primaryPcFit = (pcFits.find(x => x.target.key === 'build') || pcFits[0])?.fit || null;
    if (primaryPcFit) {
      fit += primaryPcFit.builderDelta;
    }
    // Room light compatibility
    const isGlossyQD = m.panel_subtype === 'qd_oled' && /glossy|semi/i.test(String(m.coating || ''));
    if (b.roomLight === 'bright') {
      if (isGlossyQD) { fit -= 12; notes.push('Sala muito iluminada pode elevar preto arroxeado no QD-OLED'); }
      if (Number(m.sdr_peak_nits || 0) >= 350) { fit += 10; notes.push('Alto brilho SDR vence janelas claras'); }
      if (m.is_miniled) { fit += 10; notes.push('Mini-LED entrega alto brilho sem preocupação com luz solar'); }
    } else if (b.roomLight === 'dark') {
      if (m.is_oled) { fit += 16; notes.push('Sala escura extrai 100% do contraste infinito OLED'); }
      else if (m.is_miniled) { fit += 9; notes.push('Mini-LED com local dimming reduz vazamento no escuro'); }
    }
    // Desk depth vs size
    const sz = Number(m.screen_inches || 27);
    if (b.deskDepth === 'compact' && sz > 28) fit -= 14;
    if (b.deskDepth === 'deep' && sz >= 31.5) fit += 8;
    // Burn-in comfort
    if (b.burnInComfort === 'strict' && m.is_oled) fit -= 22;
    else if (b.burnInComfort === 'strict' && !m.is_oled) fit += 8;
    if (b.burnInComfort !== 'strict' && m.is_tandem) fit += 6;
    return { m, fit: Math.round(fit), notes, pcFits, primaryPcFit };
  }).sort((a, b2) => b2.fit - a.fit);

  const top3 = ranked.slice(0, 3);
  host.innerHTML = `
    <div class="ui-card space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div>
          <span class="ui-label">Recomendador Guiado</span>
          <h2 class="ui-title-xl">Qual Monitor Ideal para Meu Objetivo & Ambiente?</h2>
        </div>
        <span class="ui-badge ui-badge--a">${_escMonHtml(budgetBadge)}</span>
      </div>
      ${_renderMonitorGoalFieldsHTML(b, 'bld-mon-goal')}
      ${_renderMonitorPcCrossRefBarHTML(b, 'bld-mon-pc')}
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4 pt-2">
        ${top3.map(({ m, fit, notes, pcFits, primaryPcFit }, idx) => {
          const safeOffer = _safeMonUrl(m.offer_url);
          const pcPills = _renderMonitorPcFitBadgesCompact(pcFits);
          const extraTags = (primaryPcFit && typeof renderMonitorFitExtraTagsHtml === 'function')
            ? renderMonitorFitExtraTagsHtml(primaryPcFit)
            : '';
          return `
            <div class="p-4 rounded-xl bg-slate-950 border ${idx === 0 ? 'border-emerald-500/60' : 'border-slate-800'} space-y-3 flex flex-col justify-between">
              <div class="space-y-2">
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="ui-badge ${idx === 0 ? 'ui-badge--good' : 'ui-badge--a'}">#${idx + 1} Fit ${fit} pts</span>
                  <div class="flex flex-wrap items-center gap-1.5">
                    ${pcPills}
                    <span class="ui-mono text-xs text-slate-400">C/B ${m._myCBScore}/100</span>
                  </div>
                </div>
                <div class="text-base font-bold text-white">${_escMonHtml(shortMonitorName(m))}</div>
                <div class="text-xs text-sky-300 ui-mono">${_escMonHtml(m.panel_tech_label)} • ${m.refresh_hz}Hz${m.dual_mode_hz > m.refresh_hz ? ` / ${m.dual_mode_hz}Hz` : ''} • ${m.hdr_peak_nits || m.sdr_peak_nits} nits</div>
                <div class="text-lg font-black ui-mono text-emerald-400">${_fmtMonMoney(m._effectivePrice)}</div>
                <div class="text-xs text-slate-300 space-y-1">
                  <div>✓ Subpixel: <span class="text-white">${_escMonHtml(m.subpixel_layout)}</span> (${_escMonHtml(m.text_fringing)})</div>
                  <div>✓ Cores: P3 ${_fmtMonPct(m.gamut_dci_p3_pct)} • ΔE ${m.delta_e_srgb_avg}</div>
                  ${primaryPcFit && primaryPcFit.tier !== 'ideal' ? `<div class="${primaryPcFit.tone === 'sky' ? 'text-sky-300' : (primaryPcFit.tone === 'bad' ? 'text-rose-300' : 'text-amber-300')} leading-snug">🖥️ ${_escMonHtml(primaryPcFit.reason)}</div>` : ''}
                  ${extraTags ? `<div class="flex flex-wrap items-center gap-1 mt-1">${extraTags}</div>` : ''}
                  ${notes.length ? `<div class="text-amber-300">• ${_escMonHtml(notes[0])}</div>` : ''}
                </div>
              </div>
              <div class="flex flex-wrap gap-2 pt-3 border-t border-slate-800">
                <button type="button" onclick="sendMonitorToDuel('${_escMonHtml(m.slug)}','cand')" class="ui-btn ui-btn--sm flex-1">Abrir no Duelo</button>
                <button type="button" onclick="sendMonitorToSimulator('${_escMonHtml(m.slug)}','a')" class="ui-btn ui-btn--sm flex-1">Simular</button>
                ${safeOffer ? `<a href="${_escMonHtml(safeOffer)}" target="_blank" rel="noopener noreferrer" class="ui-btn ui-btn--sm">Oferta ↗</a>` : ''}
              </div>
            </div>
          `;
        }).join('')}
      </div>
    </div>
  `;
}

// ============================================================================
// SECTION F: BURN-IN, TECNOLOGIAS DE PAINEL & GUIA DE COMPRA
// ============================================================================
function renderMonitorUpgrades() {
  const host = document.getElementById('upgrades-monitor-view');
  if (!host) return;
  const pool = getMonitorPool();
  enrichMonitorsWithContextualMetrics();

  const matrix = [
    { tech: 'Tandem WOLED (4ª Ger.)', contrast: 'Infinito (Pixel)', hdr: 'Muito Alto (~1500 nits / TB500)', text: 'Bom (RGWB Linear)', burnin: 'Baixo-Moderado (~60% mais vida útil vs WOLED clássico)', brightRoom: 'Excelente (sem tom roxo no preto)', extraNote: '', filterKey: 'tandem_woled' },
    { tech: 'QD-OLED (3ª/4ª Ger.)', contrast: 'Infinito (Pixel)', hdr: 'Alto (~1000 nits pico)', text: 'Moderado em 1440p / Bom em 4K 27"', burnin: 'Moderado (cuidar barras estáticas)', brightRoom: 'Preto ganha reflexo levemente roxo sob luz direta', extraNote: '', filterKey: 'qd_oled' },
    { tech: 'MLA+ WOLED', contrast: 'Infinito (Pixel)', hdr: 'Alto (~1300 nits pico)', text: 'Moderado (RWBG)', burnin: 'Moderado (requer Pixel Clean)', brightRoom: 'Ótimo (preto neutro)', extraNote: '', filterKey: 'mla_woled' },
    { tech: 'Mini-LED (Fast VA / IPS)', contrast: 'Alto com Local Dimming', hdr: 'Extremo (~1000–1600 nits contínuo)', text: 'Excelente (RGB Stripe)', burnin: 'Zero (Inorgânico)', brightRoom: 'Campeão absoluto em sala iluminada', extraNote: 'zonas dimming', filterKey: 'MINI_LED' },
    { tech: 'IPS Black', contrast: '~2000–3000:1', hdr: 'Básico (~400 nits)', text: 'Referência (RGB + anti-reflexo)', burnin: 'Zero (Inorgânico)', brightRoom: 'Excelente p/ código e planilhas 8h+/dia', extraNote: 'TB4 / PD', filterKey: 'ips_black' },
    { tech: 'Fast IPS / IPS', contrast: '~950–1200:1', hdr: 'Limitado (sem zones)', text: 'Excelente (RGB Stripe)', burnin: 'Zero (Inorgânico)', brightRoom: 'Bom custo-benefício', extraNote: '100–320Hz', filterKey: 'fast_ips' },
    { tech: 'Fast VA / VA', contrast: '~2800–4500:1', hdr: 'Básico', text: 'Bom (RGB Stripe)', burnin: 'Zero (Inorgânico)', brightRoom: 'Ótimo contraste sem custo OLED', extraNote: '', filterKey: 'va' },
    { tech: 'Fast TN (E-Sports)', contrast: '~800–1000:1', hdr: 'Fraco', text: 'Razoável / Ângulos ruins', burnin: 'Zero (Inorgânico)', brightRoom: 'Foco total em DyAc / BFI 280–600Hz', extraNote: 'Competitivo FPS', filterKey: 'tn' }
  ];

  const liveDeals = (typeof PROMO_STATE !== 'undefined' && PROMO_STATE.lastData && Array.isArray(PROMO_STATE.lastData.monitor_deals))
    ? PROMO_STATE.lastData.monitor_deals
        .map(d => (typeof _applyCouponAndExpiryOverlay === 'function' ? _applyCouponAndExpiryOverlay({ ...d }) : d))
        .filter(d => d && !d.is_expired && !d.is_coupon_expired && d.deal_status !== 'out_of_stock' && d.deal_status !== 'expired' && Number(d.price_brl || 0) > 0)
        .slice(0, 6)
    : [];

  host.innerHTML = `
    <div class="ui-card space-y-5">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div>
          <span class="ui-label">Arquiteturas de Painel & Longevidade</span>
          <h2 class="ui-title-xl">Guia Completo: Tandem WOLED vs QD-OLED vs Mini-LED vs LCD</h2>
        </div>
        <span class="ui-badge ui-badge--a">${pool.filter(m => m.is_oled).length} OLEDs e ${pool.filter(m => m.is_lcd).length} LCDs no catálogo BR</span>
      </div>

      <div class="overflow-x-auto rounded-xl border border-slate-800 bg-slate-950">
        <table class="w-full text-xs">
          <thead>
            <tr class="border-b border-slate-800 text-slate-400 uppercase">
              <th class="text-left py-2 px-3">Arquitetura</th>
              <th class="text-left py-2 px-3">Contraste & HDR</th>
              <th class="text-left py-2 px-3">Texto / Subpixel</th>
              <th class="text-left py-2 px-3">Burn-In & Sala Clara</th>
              <th class="text-right py-2 px-3">Filtrar</th>
            </tr>
          </thead>
          <tbody>
            ${matrix.map(r => {
              const matched = pool.filter(m => monitorMatchesPanelFilter(m, r.filterKey));
              const cnt = matched.length;
              const minP = matched.reduce((acc, m) => {
                const p = Number(m._effectivePrice || m.price_brl || 0);
                return p > 0 ? Math.min(acc, p) : acc;
              }, Infinity);
              const priceNote = Number.isFinite(minP)
                ? `A partir de ${_fmtMonMoney(minP)}${r.extraNote ? ' • ' + r.extraNote : ''}`
                : 'Sem estoque BR no momento';
              return `
                <tr>
                  <td data-label="Arquitetura" class="py-2 px-3 font-bold text-white">${_escMonHtml(r.tech)}<span class="block text-xs font-normal text-slate-400 ui-mono">${_escMonHtml(priceNote)}</span></td>
                  <td data-label="Contraste & HDR" class="py-2 px-3 text-slate-200"><span class="block font-semibold">${_escMonHtml(r.contrast)}</span><span class="text-amber-300">${_escMonHtml(r.hdr)}</span></td>
                  <td data-label="Texto / Subpixel" class="py-2 px-3 text-slate-300">${_escMonHtml(r.text)}</td>
                  <td data-label="Burn-In & Sala" class="py-2 px-3 text-slate-300"><span class="block">${_escMonHtml(r.burnin)}</span><span class="text-slate-400">${_escMonHtml(r.brightRoom)}</span></td>
                  <td data-label="Catálogo" class="py-2 px-3 text-right">
                    <button type="button" onclick="setMonitorPanelFilter('${_escMonHtml(r.filterKey)}'); switchTab('cb');" class="ui-btn ui-btn--sm">Ver (${cnt})</button>
                  </td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2 text-xs">
          <span class="ui-badge ui-badge--warn">Boas Práticas OLED Care (Burn-In)</span>
          <ul class="space-y-1.5 text-slate-300 list-disc pl-4">
            <li>Ative ocultação automática da barra de tarefas, papel de parede dinâmico/escuro e descanso de tela em 3–5 min.</li>
            <li>Nunca corte a energia na tomada logo após desligar: o <strong>Pixel Refresh / Compensation Cycle</strong> roda nos primeiros 5–10 minutos em standby.</li>
            <li>Em trabalho estático 8h+/dia (IDE, Excel, HUD fixo), prefira <strong>Tandem WOLED</strong> com dissipador ou um LCD <strong>Mini-LED / IPS Black</strong>.</li>
            <li>Sempre confira a <strong>garantia oficial no Brasil</strong> (Dell/Alienware e ASUS/MSI costumam cobrir 3 anos incluindo burn-in; valide nota fiscal e modelo).</li>
          </ul>
        </div>
        <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-2 text-xs">
          <span class="ui-badge ui-badge--good">Promoções de Monitores Ao Vivo</span>
          ${liveDeals.length ? liveDeals.map(d => {
            const href = _safeMonUrl(d.buy_url || d.post_url);
            return `
              <div class="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-900 border border-slate-800">
                <div class="min-w-0">
                  <div class="font-bold text-white truncate">${_escMonHtml(d.title || d.matched_name || 'Monitor')}</div>
                  <div class="text-xs text-slate-400 ui-mono">${_escMonHtml(d.channel || 'Telegram')} ${d.coupon_code ? '• Cupom ' + _escMonHtml(d.coupon_code) : ''}</div>
                </div>
                <div class="flex items-center gap-2 shrink-0">
                  <span class="font-black text-emerald-400 ui-mono">${_fmtMonMoney(d.price_brl)}</span>
                  ${d.matched_slug ? `<button type="button" onclick="sendMonitorToDuel('${_escMonHtml(d.matched_slug)}','cand')" class="ui-btn ui-btn--sm">Duelo</button>` : ''}
                  ${href ? `<a href="${_escMonHtml(href)}" target="_blank" rel="noopener noreferrer" class="ui-btn ui-btn--sm">↗</a>` : ''}
                </div>
              </div>
            `;
          }).join('') : '<div class="text-slate-400">Nenhuma oferta recente capturada ainda — acompanhe na aba Promoções ativando a categoria Monitores.</div>'}
        </div>
      </div>
    </div>
  `;
}

// ============================================================================
// SECTION G: SIMULADOR (DISTÂNCIA / PPD, BANDA DP-HDMI-DSC & CONTA DE LUZ)
// ============================================================================
function updateMonitorSimField(field, val) {
  const st = _ensureMonState();
  if (['distanceCm', 'sdrHoursDay', 'hdrHoursDay', 'kwhPrice'].includes(field)) {
    const parsed = parseFloat(val);
    st.monitorSim[field] = Number.isFinite(parsed) ? parsed : 0;
  } else {
    st.monitorSim[field] = val;
  }
  renderMonitorSimulator();
}

function swapSimulatorMonitors() {
  const st = _ensureMonState();
  const tmp = st.monitorSim.aSlug;
  st.monitorSim.aSlug = st.monitorSim.bSlug;
  st.monitorSim.bSlug = tmp;
  renderMonitorSimulator();
}

function _calcMonitorSimTelemetry(m, simCfg) {
  const w = Number(m.resolution_w || 1920);
  const h = Number(m.resolution_h || 1080);
  const diagIn = Number(m.screen_inches || 27);
  const diagPx = Math.hypot(w, h);
  const widthCm = (w / diagPx) * diagIn * 2.54;
  const distCm = Math.max(30, Number(simCfg.distanceCm ?? 65));
  const fovH = 2 * Math.atan(widthCm / (2 * distCm)) * (180 / Math.PI);
  const ppd = Math.round((w / Math.max(1, fovH)) * 10) / 10;
  const retinaCm = Math.round((diagIn * 2.54 / Math.max(1, diagPx)) * 3438);

  // Approx uncompressed RGB 10-bit CVT-RB Gbps
  const hz = Number(m.refresh_hz || 60);
  const gbps8 = (w * h * hz * 24 * 1.08) / 1e9;
  const gbps10 = (w * h * hz * 30 * 1.08) / 1e9;
  const cables = [
    { name: 'HDMI 2.0 (14.4 Gbps)', cap: 14.4, dsc: false },
    { name: 'DP 1.4 (25.9 Gbps)', cap: 25.92, dsc: true },
    { name: 'HDMI 2.1 FRL (42.0 Gbps)', cap: 42.0, dsc: true },
    { name: 'DP 2.1 UHBR13.5 (52.2 Gbps)', cap: 52.2, dsc: true },
    { name: 'DP 2.1 UHBR20 (77.4 Gbps)', cap: 77.37, dsc: true }
  ];
  const cableStatus = cables.map(c => {
    const okRaw = c.cap >= gbps10;
    const okDsc = c.dsc && (c.cap * 2.6 >= gbps10);
    return { name: c.name, state: okRaw ? 'Nativo (Sem DSC)' : (okDsc ? 'Suportado c/ DSC' : 'Capado (Reduz Hz/Chroma)'), ok: okRaw || okDsc, native: okRaw };
  });

  const sdrH = Math.max(0, Number(simCfg.sdrHoursDay ?? 6));
  const hdrH = Math.max(0, Number(simCfg.hdrHoursDay ?? 2));
  const kwhP = Math.max(0, Number(simCfg.kwhPrice ?? 0.85));
  const kwhMonth = ((Number(m.power_sdr_w || 32) * sdrH + Number(m.power_hdr_max_w || 55) * hdrH) * 30) / 1000;
  const monthlyBrl = kwhMonth * kwhP;
  return { fovH: Math.round(fovH * 10) / 10, ppd, retinaCm, gbps8: gbps8.toFixed(1), gbps10: gbps10.toFixed(1), cableStatus, kwhMonth: kwhMonth.toFixed(1), monthlyBrl };
}

function _renderMonitorSimCardHtml(m, tel, label, accentClass, distanceCm) {
  const pcFits = _evalMonitorAgainstTargets(m, _monUsageProfile);
  const simExtraTags = (pcFits.length && typeof renderMonitorFitExtraTagsHtml === 'function')
    ? renderMonitorFitExtraTagsHtml(pcFits[0].fit)
    : '';
  const pcFitBlock = pcFits.length && typeof renderMonitorFitPillHtml === 'function'
    ? `
      <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800 space-y-1 text-xs">
        <div class="text-slate-400 font-semibold">Estimativa de FPS &amp; Fit c/ seu PC</div>
        ${pcFits.map(({ target, fit }) => `
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="text-slate-400 ui-mono">${_escMonHtml(target.shortLabel)}:</span>
            ${renderMonitorFitPillHtml(fit)}
            <span class="ui-mono text-slate-200">Esp ~${fit.espFps}${fit.usedDualMode ? ' (1080p)' : ''} (CPU ~${fit.espPeakCpu}) • AAA ~${fit.aaaSr} FPS</span>
          </div>
        `).join('')}
        ${simExtraTags ? `<div class="flex flex-wrap items-center gap-1 pt-1">${simExtraTags}</div>` : ''}
      </div>
    `
    : '';
  return `
    <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3">
      <div class="flex items-center justify-between gap-2 border-b border-slate-800 pb-2">
        <span class="ui-badge ${accentClass}">${label}</span>
        <span class="text-xs ui-mono text-slate-400">${_escMonHtml(m.panel_tech_label)}</span>
      </div>
      <div class="text-sm font-bold text-white">${_escMonHtml(shortMonitorName(m))}</div>
      <div class="grid grid-cols-2 gap-2 text-xs">
        <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <span class="text-slate-400 block">Nitidez Angular (PPD)</span>
          <span class="text-base font-black ui-mono ${tel.ppd >= 60 ? 'text-emerald-400' : (tel.ppd >= 48 ? 'text-sky-300' : 'text-amber-300')}">${tel.ppd} PPD</span>
          <span class="block text-xs text-slate-400">FOV ${tel.fovH}° • Retina ~${tel.retinaCm}cm</span>
        </div>
        <div class="p-2.5 rounded-lg bg-slate-900 border border-slate-800">
          <span class="text-slate-400 block">Consumo Mensal</span>
          <span class="text-base font-black ui-mono text-emerald-400">${_fmtMonMoney(tel.monthlyBrl, true)}/mês</span>
          <span class="block text-xs text-slate-400">${tel.kwhMonth} kWh/mês</span>
        </div>
      </div>
      <div class="text-xs space-y-1">
        <div class="text-slate-400">Banda exigida @ ${m.refresh_hz}Hz (10-bit RGB): <strong class="text-white ui-mono">${tel.gbps10} Gbps</strong> <span class="text-slate-500">(8-bit: ${tel.gbps8} Gbps)</span></div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 pt-1">
          ${tel.cableStatus.map(c => `
            <div class="px-2 py-1.5 rounded bg-slate-900 border border-slate-800 flex items-center justify-between gap-1 text-xs">
              <span class="text-slate-300 truncate">${_escMonHtml(c.name.split(' (')[0])}</span>
              <span class="ui-mono font-semibold ${c.native ? 'text-emerald-400' : (c.ok ? 'text-amber-300' : 'text-rose-400')}">${c.native ? 'Nativo' : (c.ok ? 'DSC' : 'Limita')}</span>
            </div>
          `).join('')}
        </div>
      </div>
      ${pcFitBlock}
      <div class="text-xs text-slate-300 pt-1 border-t border-slate-800/80">
        <strong>Subpixel & Texto (${distanceCm}cm):</strong> ${_escMonHtml(m.subpixel_layout)} — ${_escMonHtml(m.text_fringing)}
      </div>
    </div>
  `;
}

function renderMonitorSimulator() {
  const host = document.getElementById('sim-monitor-view');
  const pool = getMonitorPool();
  if (!host || !pool.length) return;
  const st = _ensureMonState();
  enrichMonitorsWithContextualMetrics();

  const sim = st.monitorSim;
  const mA = findMonitorBySlug(sim.aSlug) || findMonitorBySlug(st.monitorDuelBaseSlug) || pool[0];
  let mB = findMonitorBySlug(sim.bSlug) || findMonitorBySlug(st.monitorDuelCandSlug) || pool[Math.min(1, pool.length - 1)];
  if (mB && mA && mB.slug === mA.slug && pool.length > 1) mB = pool.find(m => m.slug !== mA.slug) || mB;
  sim.aSlug = mA.slug;
  sim.bSlug = mB.slug;

  const compareOn = st.simCompareEnabled !== false;
  const tA = _calcMonitorSimTelemetry(mA, sim);
  const tB = _calcMonitorSimTelemetry(mB, sim);
  const colors = _monThemeColors();
  const root = document.getElementById('sim-monitor-root');
  const cmpFlag = compareOn ? '1' : '0';

  // Mount skeleton once (preserves range sliders and active drag focus across oninput ticks)
  if (!root || root.dataset.compare !== cmpFlag || Number(root.dataset.poolLen) !== pool.length) {
    host.innerHTML = `
      <div id="sim-monitor-root" data-compare="${cmpFlag}" data-pool-len="${pool.length}" class="ui-card space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
          <div>
            <span class="ui-label">Simulador Visual, Banda & Energia</span>
            <h2 id="sim-monitor-radar-title" class="ui-title-lg">${compareOn ? 'Monitor A vs Monitor B — Mesa Real, Cabos & Luz' : 'Simulação Completa na Sua Mesa'}</h2>
          </div>
          <div class="flex items-center gap-2">
            <div class="ui-segmented">
              <button type="button" id="btn-sim-monitor-mode-single" onclick="setSimCompareEnabled(false)" class="ui-segmented-btn ${!compareOn ? 'is-active' : ''}">1 Monitor</button>
              <button type="button" id="btn-sim-monitor-mode-compare" onclick="setSimCompareEnabled(true)" class="ui-segmented-btn ${compareOn ? 'is-active' : ''}">A vs B</button>
            </div>
            ${compareOn ? '<button type="button" id="btn-sim-monitor-swap" onclick="swapSimulatorMonitors()" class="ui-btn ui-btn--sm">⇄ Inverter</button>' : ''}
          </div>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label class="space-y-1 text-xs">
            <span id="sim-monitor-a-badge" class="ui-badge ui-badge--a">${compareOn ? 'Monitor A' : 'Monitor'}</span>
            <select id="sim-monitor-select-a" onchange="updateMonitorSimField('aSlug', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
              ${_buildGroupedMonitorOptionsHTML(pool, mA.slug)}
            </select>
          </label>
          <label id="sim-monitor-b-group" class="space-y-1 text-xs ${compareOn ? '' : 'hidden'}">
            <span class="ui-badge ui-badge--b">Monitor B</span>
            <select id="sim-monitor-select-b" onchange="updateMonitorSimField('bSlug', this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-2 text-white">
              ${_buildGroupedMonitorOptionsHTML(pool, mB.slug)}
            </select>
          </label>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 p-3.5 rounded-xl bg-slate-950 border border-slate-800 text-xs">
          <label class="space-y-1">
            <span class="text-slate-400 flex justify-between"><span>Distância dos Olhos</span><strong id="sim-mon-val-dist" class="text-white ui-mono">${sim.distanceCm} cm</strong></span>
            <input id="sim-mon-rng-dist" type="range" min="40" max="125" step="5" value="${sim.distanceCm}" oninput="updateMonitorSimField('distanceCm', this.value)" class="w-full accent-sky-400" />
          </label>
          <label class="space-y-1">
            <span class="text-slate-400 flex justify-between"><span>Uso SDR / dia</span><strong id="sim-mon-val-sdr" class="text-white ui-mono">${sim.sdrHoursDay}h</strong></span>
            <input id="sim-mon-rng-sdr" type="range" min="0" max="16" step="1" value="${sim.sdrHoursDay}" oninput="updateMonitorSimField('sdrHoursDay', this.value)" class="w-full accent-sky-400" />
          </label>
          <label class="space-y-1">
            <span class="text-slate-400 flex justify-between"><span>Uso HDR/Jogos / dia</span><strong id="sim-mon-val-hdr" class="text-white ui-mono">${sim.hdrHoursDay}h</strong></span>
            <input id="sim-mon-rng-hdr" type="range" min="0" max="12" step="1" value="${sim.hdrHoursDay}" oninput="updateMonitorSimField('hdrHoursDay', this.value)" class="w-full accent-sky-400" />
          </label>
          <label class="space-y-1">
            <span class="text-slate-400 flex justify-between"><span>Tarifa Energia</span><strong id="sim-mon-val-kwh" class="text-white ui-mono">R$ ${Number(sim.kwhPrice).toFixed(2)}/kWh</strong></span>
            <input id="sim-mon-rng-kwh" type="range" min="0.50" max="1.50" step="0.05" value="${sim.kwhPrice}" oninput="updateMonitorSimField('kwhPrice', this.value)" class="w-full accent-emerald-400" />
          </label>
        </div>

        <div id="sim-monitor-cards" class="grid grid-cols-1 ${compareOn ? 'lg:grid-cols-2' : ''} gap-4"></div>

        <div class="p-4 rounded-xl bg-slate-950 border border-slate-800">
          <h3 class="text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">Radar Simulador — Equilíbrio de Tela & Ergonomia</h3>
          <div class="h-64"><canvas id="chart-sim-monitor-radar"></canvas></div>
        </div>
      </div>
    `;
  } else {
    const selA = document.getElementById('sim-monitor-select-a');
    if (selA && selA.value !== mA.slug) selA.value = mA.slug;
    const selB = document.getElementById('sim-monitor-select-b');
    if (selB && selB.value !== mB.slug) selB.value = mB.slug;
    const setLbl = (id, txt) => { const el = document.getElementById(id); if (el) el.textContent = txt; };
    setLbl('sim-mon-val-dist', `${sim.distanceCm} cm`);
    setLbl('sim-mon-val-sdr', `${sim.sdrHoursDay}h`);
    setLbl('sim-mon-val-hdr', `${sim.hdrHoursDay}h`);
    setLbl('sim-mon-val-kwh', `R$ ${Number(sim.kwhPrice).toFixed(2)}/kWh`);
  }

  const cardsEl = document.getElementById('sim-monitor-cards');
  if (cardsEl) {
    cardsEl.innerHTML =
      _renderMonitorSimCardHtml(mA, tA, compareOn ? 'Monitor A' : 'Monitor Selecionado', 'ui-badge--a', sim.distanceCm) +
      (compareOn ? _renderMonitorSimCardHtml(mB, tB, 'Monitor B', 'ui-badge--b', sim.distanceCm) : '');
  }

  const rCanvas = document.getElementById('chart-sim-monitor-radar');
  if (rCanvas && typeof Chart !== 'undefined') {
    const datasets = [{
      label: shortMonitorName(mA),
      data: [mA._subscores.motion, mA._subscores.hdr, mA._subscores.color, mA._subscores.text, mA._subscores.longevity, mA._subscores.features],
      borderColor: colors.cmpA,
      backgroundColor: colors.cmpAFill,
      borderWidth: 2
    }];
    if (compareOn) {
      datasets.push({
        label: shortMonitorName(mB),
        data: [mB._subscores.motion, mB._subscores.hdr, mB._subscores.color, mB._subscores.text, mB._subscores.longevity, mB._subscores.features],
        borderColor: colors.cmpB,
        backgroundColor: colors.cmpBFill,
        borderWidth: 2
      });
    }
    const sig = `${mA.slug}|${mB.slug}|${cmpFlag}|${colors.isLight ? 'L' : 'D'}`;
    if (_monCharts.simRadar && _monCharts.simRadar.canvas === rCanvas && rCanvas.dataset.monSig === sig) {
      return;
    }
    if (_monCharts.simRadar && _monCharts.simRadar.canvas === rCanvas && !rCanvas.dataset.monSig?.endsWith(colors.isLight ? 'L' : 'D')) {
      _destroyMonChartSafe('simRadar');
    }
    rCanvas.dataset.monSig = sig;
    if (_monCharts.simRadar && _monCharts.simRadar.canvas === rCanvas) {
      _monCharts.simRadar.data.datasets = datasets;
      _monCharts.simRadar.update('none');
    } else {
      _destroyMonChartSafe('simRadar');
      _monCharts.simRadar = new Chart(rCanvas, {
        type: 'radar',
        data: {
          labels: ['Movimento', 'Brilho HDR', 'Cores', 'Texto', 'Longevidade', 'Portas/Extras'],
          datasets
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            r: {
              min: 0, max: 100,
              ticks: { stepSize: 25, backdropColor: 'transparent', color: colors.muted, font: { size: 9 } },
              pointLabels: { color: colors.text, font: { size: 10, weight: 'bold' } },
              grid: { color: colors.grid },
              angleLines: { color: colors.grid }
            }
          },
          plugins: { legend: { labels: { color: colors.text, font: { size: 11 } } } }
        }
      });
    }
  }
}

// ============================================================================
// SECTION H: CONFIG REFERENCE MONITOR
// ============================================================================
function syncRefMonitorToGpuTarget(slug) {
  const st = _ensureMonState();
  const m = findMonitorBySlug(slug || st.monitorRefSlug);
  if (!m) return;
  const w = Number(m.resolution_w || 1920);
  const h = Number(m.resolution_h || 1080);
  let resKey = '1080p';
  if (w >= 3840) resKey = '4k';
  else if (w >= 3400 && h >= 1400) resKey = 'uw1440p';
  else if (w >= 2500 && h >= 1400) resKey = '1440p';
  else if (w >= 2500) resKey = 'uw1080p';
  else if (w >= 1900) resKey = '1080p';
  else if (w >= 1600) resKey = '900p';
  else resKey = '768p';

  const targetHz = Math.max(30, Math.min(999, Number(m.refresh_hz || 144)));
  st.monitorRefSlug = m.slug;
  st.monitorRes = resKey;
  st.monitorMaxFps = targetHz;
  try {
    localStorage.setItem('gca_monitor_ref_slug', m.slug);
    localStorage.setItem('gca_gpu_monitor_source', 'catalog');
  } catch (_) {}

  const selRes = document.getElementById('global-select-monitor');
  if (selRes) selRes.value = resKey;
  const inpHz = document.getElementById('global-input-maxfps');
  if (inpHz) inpHz.value = String(targetHz);
  const selHz = document.getElementById('global-select-maxfps');
  if (selHz && [...selHz.options].some(o => +o.value === targetHz)) selHz.value = String(targetHz);

  if (typeof saveUserPrefs === 'function') saveUserPrefs();
  if (typeof enrichGPUsWithContextualMetrics === 'function') enrichGPUsWithContextualMetrics();
  if (typeof updateTopContextSummary === 'function') updateTopContextSummary();
  if (typeof renderConfigRefCompatBanner === 'function') renderConfigRefCompatBanner();
  renderConfigMonitorSection();
  if (typeof showToast === 'function') {
    showToast(`Alvo da GPU sincronizado com ${shortMonitorName(m)} (${resKey.toUpperCase()} @ ${targetHz}Hz)!`);
  }
}

function onCfgMonitorSelect(slug) {
  const st = _ensureMonState();
  st.monitorRefSlug = slug || '';
  st.monitorCbRelBaseSlug = st.monitorRefSlug;
  try {
    localStorage.setItem('gca_monitor_ref_slug', st.monitorRefSlug);
    localStorage.setItem('gca_gpu_monitor_source', 'catalog');
  } catch (_) {}
  renderConfigMonitorSection();
  if (typeof renderMonitorCBTable === 'function') renderMonitorCBTable();
  if (typeof renderMonitorDuelAnalysis === 'function') renderMonitorDuelAnalysis();
  if (typeof renderConfigRefCompatBanner === 'function') renderConfigRefCompatBanner();
}

function renderConfigMonitorSection() {
  const host = document.getElementById('cfg-ref-monitor-container');
  const pool = getMonitorPool();
  if (!host) return;
  if (!pool.length) {
    host.innerHTML = '<div class="text-xs text-slate-400">Catálogo de monitores ainda carregando...</div>';
    return;
  }
  const st = _ensureMonState();
  const ref = findMonitorBySlug(st.monitorRefSlug) || pool[0];
  st.monitorRefSlug = ref.slug;
  const b = st.monitorBuilder;
  const withinCount = pool.filter(m => Number(m._effectivePrice || m.price_brl) <= b.budget).length;
  const refFits = _evalMonitorAgainstTargets(ref, b.useCase || 'mixed');
  const refFitRows = (refFits.length && typeof renderMonitorFitRowHtml === 'function')
    ? `<div class="pt-2 border-t border-slate-800 space-y-1">${refFits.map(x => renderMonitorFitRowHtml(x.target.label, x.fit, true)).join('')}</div>`
    : '';
  host.innerHTML = `
    <label class="space-y-1 block text-xs">
      <span class="text-slate-400">Monitor Atual / Base para Comparativos (% relativo na tabela Custo-Benefício &amp; cruzamento c/ GPU)</span>
      <select id="cfg-ref-monitor-select" onchange="onCfgMonitorSelect(this.value)" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
        ${_buildGroupedMonitorOptionsHTML(pool, ref.slug)}
      </select>
    </label>
    <div class="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-2">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span class="font-bold text-white">${_escMonHtml(shortMonitorName(ref))}</span>
          <span class="block text-slate-400 ui-mono">${_escMonHtml(ref.panel_tech_label)} • ${ref.sdr_peak_nits}/${ref.hdr_peak_nits} nits • ${_escMonHtml(ref.subpixel_layout)}</span>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <button type="button" onclick="syncRefMonitorToGpuTarget('${_escMonHtml(ref.slug)}')" class="ui-btn ui-btn--sm" title="Copia resolução e Hz deste monitor para o filtro de exibição da GPU">Sincronizar Res/Hz p/ GPU</button>
          <button type="button" onclick="sendMonitorToDuel('${_escMonHtml(ref.slug)}','base')" class="ui-btn ui-btn--sm">Definir como A no Duelo</button>
        </div>
      </div>
      ${refFitRows}
    </div>

    <div class="p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
        <div>
          <span class="text-xs font-bold text-slate-200 block">Objetivo de Compra &amp; Perfil do Monitor Ideal</span>
          <span class="text-xs text-slate-400">Define orçamento, uso, ambiente e burn-in (salvo automaticamente e sincronizado com a aba Objetivo).</span>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <span id="cfg-mon-goal-count-badge" class="ui-badge ui-badge--a">${withinCount} modelo(s) até ${_fmtMonMoney(b.budget)}</span>
          <button type="button" onclick="switchTab('builder')" class="ui-btn ui-btn--sm">Ver Top 3 (Objetivo) →</button>
        </div>
      </div>
      ${_renderMonitorGoalFieldsHTML(b, 'cfg-mon-goal')}
      ${_renderMonitorPcCrossRefBarHTML(b, 'cfg-mon-pc')}
    </div>
  `;
}

// Global exports
window.getMonitorPool = getMonitorPool;
window.findMonitorBySlug = findMonitorBySlug;
window.shortMonitorName = shortMonitorName;
window.monitorMatchesPanelFilter = monitorMatchesPanelFilter;
window.enrichMonitorsWithContextualMetrics = enrichMonitorsWithContextualMetrics;
window.evaluateMonitorRelationalUpgrade = evaluateMonitorRelationalUpgrade;
window.populateMonitorSelectors = populateMonitorSelectors;
window.onMonitorDuelSelectionChange = onMonitorDuelSelectionChange;
window.swapMonitorDuelPair = swapMonitorDuelPair;
window.resetMonitorDuelPricesToLive = resetMonitorDuelPricesToLive;
window.applyMonitorDuelPreset = applyMonitorDuelPreset;
window.renderMonitorDuelAnalysis = renderMonitorDuelAnalysis;
window.setMonitorPanelFilter = setMonitorPanelFilter;
window.setMonitorUsageProfile = setMonitorUsageProfile;
window.toggleMonitorCBFeature = toggleMonitorCBFeature;
window.setMonitorCBSort = setMonitorCBSort;
window.setMonitorCBChartMetric = setMonitorCBChartMetric;
window.renderMonitorCBTable = renderMonitorCBTable;
window.sendMonitorToDuel = sendMonitorToDuel;
window.setMonitorDuelItem = setMonitorDuelItem;
window.sendMonitorToSimulator = sendMonitorToSimulator;
window.updateMonitorBuilderField = updateMonitorBuilderField;
window.renderMonitorBuilder = renderMonitorBuilder;
window.renderMonitorUpgrades = renderMonitorUpgrades;
window.updateMonitorSimField = updateMonitorSimField;
window.swapSimulatorMonitors = swapSimulatorMonitors;
window.renderMonitorSimulator = renderMonitorSimulator;
window.onCfgMonitorSelect = onCfgMonitorSelect;
window.syncRefMonitorToGpuTarget = syncRefMonitorToGpuTarget;
window.renderConfigMonitorSection = renderConfigMonitorSection;
