/* ==========================================================================
 * First-class MOBO (Placas-Mãe) & SSD (Armazenamento) Main Context Modes
 * Provides Home overview, Custo-Benefício ranking/filters, and 1v1 Versus duel
 * ========================================================================== */

(function () {
  window._moboModeState = window._moboModeState || {
    query: '',
    socket: '',
    memory: '',
    origin: '',
    priceMode: 'listed', // 'listed' | 'landed'
    sort: 'price',       // 'price' | 'cb' | 'trust'
    duelA: '',
    duelB: ''
  };

  window._storageModeState = window._storageModeState || {
    query: '',
    iface: '',
    cap: '',
    nandFilter: '',      // '' | 'tlc' | 'dram' | 'noswap'
    origin: '',
    priceMode: 'listed', // 'listed' | 'landed'
    sort: 'rpgb',        // 'rpgb' | 'price' | 'read' | 'cb'
    duelA: '',
    duelB: ''
  };

  function _esc(s) {
    return String(s ?? '').replace(/[<>&"]/g, c => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;' }[c]));
  }

  function _fmt(v) {
    if (typeof fmtBRL === 'function') return fmtBRL(v);
    const n = Number(v || 0);
    return `R$ ${n.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function _effectivePrice(it, priceMode) {
    const base = Number(it?.price_brl || 0);
    const landed = Number(it?.estimated_landed_brl || 0);
    if (priceMode === 'landed' && it?.origin === 'international' && landed > base) return landed;
    return base;
  }

  function _originBadgeHtml(it) {
    const orig = String(it?.origin || 'uncertain').toLowerCase();
    if (orig === 'local') {
      return `<span class="inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-bold bg-emerald-500/15 border-emerald-500/40 text-emerald-300">Local BR</span>`;
    }
    if (orig === 'international') {
      const lbl = String(it?.origin_label || '').toLowerCase().includes('inclusos') ? 'Intl · Remessa' : 'Intl · ICMS';
      return `<span class="inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-bold bg-rose-500/15 border-rose-500/40 text-rose-300">${lbl}</span>`;
    }
    return `<span class="inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-bold bg-amber-500/15 border-amber-500/40 text-amber-300">Incerto</span>`;
  }

  function _trustBadgeHtml(it) {
    const sc = Number(it?.store_trust_score || 0);
    if (!sc && !it?.store_trust_label) return '';
    let cls = 'bg-slate-800 border-slate-600 text-slate-300';
    let icon = '•';
    if (sc >= 5) { cls = 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'; icon = '★'; }
    else if (sc === 4) { cls = 'bg-sky-500/15 border-sky-500/40 text-sky-300'; icon = '★'; }
    else if (sc === 3) { cls = 'bg-amber-500/20 border-amber-400/50 text-amber-200'; icon = '⚠'; }
    else if (sc <= 2) { cls = 'bg-rose-500/15 border-rose-500/40 text-rose-300'; icon = '⚠'; }
    return `<span class="inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-bold ${cls}" title="${_esc(it.store_trust_note || '')}">${icon} ${sc}/5</span>`;
  }

  function _moboChipsetScore(m) {
    const cs = String(m?.chipset || m?.name || '').toUpperCase();
    if (/\b(?:Z790|Z890|X670E|X870E)\b/.test(cs)) return 92;
    if (/\b(?:Z690|X670|X870|X570)\b/.test(cs)) return 85;
    if (/\b(?:B760|B860|B650E|B850)\b/.test(cs)) return 76;
    if (/\b(?:B660|B650|B550)\b/.test(cs)) return 68;
    if (/\b(?:B450|A620|H610|A520|H810)\b/.test(cs)) return 52;
    if (/\bX99\b/.test(cs)) return 46;
    return 58;
  }

  function _moboCBScore(m, priceMode) {
    const pr = Math.max(150, _effectivePrice(m, priceMode));
    const qual = _moboChipsetScore(m) + (String(m?.memory_type || '').toUpperCase() === 'DDR5' ? 6 : 0) + (Number(m?.store_trust_score || 2) >= 4 ? 4 : 0);
    return Math.round((qual / Math.pow(pr / 600, 0.52)) * 10) / 10;
  }

  function _storagePerfScore(s) {
    const gen = Number(s?.pcie_gen || 0);
    const rd = Number(s?.read_mbs || 0);
    const nand = String(s?.nand_type || '').toLowerCase();
    const dram = String(s?.dram_cache || '').toLowerCase();
    let sc = gen >= 5 ? 95 : (gen === 4 ? 82 : (gen === 3 ? 66 : (s?.interface === 'SATA III' ? 42 : 20)));
    sc += Math.min(12, Math.round(rd / 1200));
    if (dram.includes('sim')) sc += 10;
    else if (dram.includes('hmb')) sc += 4;
    if (nand === 'tlc') sc += 6;
    if (s?.controller_swap_warning) sc -= 14;
    return Math.max(10, sc);
  }

  function _storageCBScore(s, priceMode) {
    const pr = Math.max(60, _effectivePrice(s, priceMode));
    const capTb = Math.max(0.12, Number(s?.capacity_gb || 0) / 1000);
    const perf = _storagePerfScore(s);
    const rpgb = pr / Math.max(120, Number(s?.capacity_gb || 120));
    return Math.round(((perf * Math.pow(capTb, 0.25)) / Math.max(0.22, rpgb)) * 10) / 10;
  }

  function _getFilteredMobos() {
    const db = window.DB || DB || {};
    const st = window._moboModeState;
    const q = String(st.query || '').trim().toLowerCase();
    const list = (db.motherboards || []).filter(m => {
      if (!m || !(Number(m.price_brl || 0) > 0)) return false;
      if (st.socket && String(m.socket || '').toUpperCase() !== st.socket) return false;
      if (st.memory && !String(m.memory_type || '').toUpperCase().includes(st.memory)) return false;
      if (st.origin && String(m.origin || 'uncertain').toLowerCase() !== st.origin) return false;
      if (q) {
        const hay = `${m.name || ''} ${m.brand || ''} ${m.chipset || ''} ${m.socket || ''} ${m.memory_type || ''} ${m.store_name || ''}`.toLowerCase();
        if (!q.split(/\s+/).every(tok => hay.includes(tok))) return false;
      }
      return true;
    }).map(m => ({
      ...m,
      _effPrice: _effectivePrice(m, st.priceMode),
      _cb: _moboCBScore(m, st.priceMode)
    }));

    if (st.sort === 'cb') list.sort((a, b) => b._cb - a._cb || a._effPrice - b._effPrice);
    else if (st.sort === 'trust') list.sort((a, b) => (Number(b.store_trust_score || 0) - Number(a.store_trust_score || 0)) || (a._effPrice - b._effPrice));
    else list.sort((a, b) => a._effPrice - b._effPrice);
    return list;
  }

  function _getFilteredStorages() {
    const db = window.DB || DB || {};
    const st = window._storageModeState;
    const q = String(st.query || '').trim().toLowerCase();
    const list = (db.storages || []).filter(s => {
      if (!s || !(Number(s.price_brl || 0) > 0)) return false;
      if (st.iface && String(s.interface || '') !== st.iface) return false;
      const cap = Number(s.capacity_gb || 0);
      if (st.cap === 'sub512' && cap > 520) return false;
      if (st.cap === '1tb' && (cap < 900 || cap > 1100)) return false;
      if (st.cap === '2tb' && cap < 1800) return false;
      if (st.nandFilter === 'tlc' && String(s.nand_type || '').toUpperCase() !== 'TLC') return false;
      if (st.nandFilter === 'dram' && !String(s.dram_cache || '').toLowerCase().includes('sim')) return false;
      if (st.nandFilter === 'noswap' && s.controller_swap_warning) return false;
      if (st.origin && String(s.origin || 'uncertain').toLowerCase() !== st.origin) return false;
      if (q) {
        const hay = `${s.name || ''} ${s.brand || ''} ${s.interface || ''} ${s.form_factor || ''} ${s.capacity_gb || ''}gb ${s.nand_type || ''} ${s.dram_cache || ''} ${s.store_name || ''}`.toLowerCase();
        if (!q.split(/\s+/).every(tok => hay.includes(tok))) return false;
      }
      return true;
    }).map(s => {
      const eff = _effectivePrice(s, st.priceMode);
      const cap = Math.max(1, Number(s.capacity_gb || 1));
      return {
        ...s,
        _effPrice: eff,
        _rpgb: Math.round((eff / cap) * 1000) / 1000,
        _cb: _storageCBScore(s, st.priceMode),
        _perf: _storagePerfScore(s)
      };
    });

    if (st.sort === 'price') list.sort((a, b) => a._effPrice - b._effPrice);
    else if (st.sort === 'read') list.sort((a, b) => (Number(b.read_mbs || 0) - Number(a.read_mbs || 0)) || (a._effPrice - b._effPrice));
    else if (st.sort === 'cb') list.sort((a, b) => b._cb - a._cb || a._effPrice - b._effPrice);
    else list.sort((a, b) => a._rpgb - b._rpgb || a._effPrice - b._effPrice);
    return list;
  }

  /* ========================= MOBO HOME ========================= */
  function renderMoboHomeView() {
    const el = document.getElementById('home-mobo-view');
    if (!el) return;
    const mobos = (window.DB || DB || {}).motherboards || [];
    const lga1700D4 = mobos.filter(m => m.socket === 'LGA1700' && String(m.memory_type || '').includes('DDR4'));
    const localBr = mobos.filter(m => m.origin === 'local');
    const aliBr = mobos.filter(m => String(m.slug || '').startsWith('ali-') && m.origin === 'local');
    const aliIntl = mobos.filter(m => String(m.slug || '').startsWith('ali-') && m.origin === 'international');
    const cheapestLocal = localBr.filter(m => m.price_brl > 0).slice().sort((a, b) => a.price_brl - b.price_brl)[0];

    const topPicks = [
      { label: 'LGA1700 DDR4 (Local BR)', items: lga1700D4.filter(m => m.origin === 'local').sort((a, b) => a.price_brl - b.price_brl).slice(0, 3) },
      { label: 'AM4 (B450 / B550)', items: mobos.filter(m => m.socket === 'AM4' && m.origin === 'local').sort((a, b) => a.price_brl - b.price_brl).slice(0, 3) },
      { label: 'AM5 (DDR5)', items: mobos.filter(m => m.socket === 'AM5' && m.origin === 'local').sort((a, b) => a.price_brl - b.price_brl).slice(0, 3) }
    ];

    el.innerHTML = `
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <button type="button" onclick="openMoboCBWithFilter('','','')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">Placas monitoradas</span>
          <span class="ui-kpi-value ui-kpi-value--brand">${mobos.length}</span>
          <span class="ui-kpi-sub">${localBr.length} Local BR confirmadas</span>
        </button>
        <button type="button" onclick="openMoboCBWithFilter('LGA1700','DDR4','')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">LGA1700 DDR4</span>
          <span class="ui-kpi-value ui-kpi-value--good">${lga1700D4.length}</span>
          <span class="ui-kpi-sub">${lga1700D4.filter(m => m.origin === 'local').length} em estoque BR</span>
        </button>
        <button type="button" onclick="openMoboCBWithFilter('','','local')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">Menor preço Local BR</span>
          <span class="ui-kpi-value ui-kpi-value--good">${cheapestLocal ? _fmt(cheapestLocal.price_brl) : '--'}</span>
          <span class="ui-kpi-sub truncate">${cheapestLocal ? _esc(cheapestLocal.brand || cheapestLocal.name) : '—'}</span>
        </button>
        <button type="button" onclick="openMoboCBWithFilter('','','international')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">AliExpress (BR / Intl)</span>
          <span class="ui-kpi-value">${aliBr.length} / ${aliIntl.length}</span>
          <span class="ui-kpi-sub">c/ estimativa Remessa Conforme</span>
        </button>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        ${topPicks.map(grp => `
          <div class="ui-card space-y-2.5">
            <div class="flex items-center justify-between">
              <h3 class="ui-title-md">${grp.label}</h3>
              <button type="button" onclick="switchTab('cb')" class="text-xs font-semibold text-sky-400 hover:underline">Ver todas →</button>
            </div>
            ${grp.items.length ? grp.items.map(m => `
              <button type="button" onclick="openMoboInDuel('${_esc(m.slug)}')" class="w-full text-left p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-sky-500/40 transition">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-xs font-bold text-slate-100 truncate">${_esc(m.name)}</span>
                  <span class="ui-mono text-xs font-bold text-emerald-400 shrink-0">${_fmt(m.price_brl)}</span>
                </div>
                <div class="flex flex-wrap items-center gap-1 mt-1">
                  <span class="text-[10px] font-mono text-slate-400">${_esc(m.socket)}/${_esc(m.memory_type)}</span>
                  ${_originBadgeHtml(m)} ${_trustBadgeHtml(m)}
                </div>
              </button>
            `).join('') : '<div class="text-xs text-slate-400">Nenhuma placa encontrada.</div>'}
          </div>
        `).join('')}
      </div>
    `;
  }

  /* ========================= MOBO CB ========================= */
  function renderMoboCBView() {
    const el = document.getElementById('cb-mobo-view');
    if (!el) return;
    const st = window._moboModeState;
    const list = _getFilteredMobos();

    el.innerHTML = `
      <div class="ui-card space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-800">
          <div>
            <span class="ui-label">Ranking Placas-Mãe</span>
            <h2 class="ui-title-lg">Placas-Mãe — Custo-Benefício &amp; Origem (${list.length})</h2>
          </div>
          <div class="flex flex-wrap items-center gap-1.5">
            <button type="button" onclick="openMoboCBWithFilter('LGA1700','DDR4','local')" class="ui-chip ui-chip--good">LGA1700 DDR4 BR</button>
            <button type="button" onclick="openMoboCBWithFilter('AM4','DDR4','local')" class="ui-chip">AM4 BR</button>
            <button type="button" onclick="openMoboCBWithFilter('AM5','DDR5','local')" class="ui-chip">AM5 DDR5 BR</button>
            <button type="button" onclick="openMoboCBWithFilter('','','')" class="ui-chip">Limpar filtros</button>
          </div>
        </div>

        <div class="grid grid-cols-2 md:grid-cols-6 gap-2 text-xs">
          <input type="text" id="mobo-cb-search" value="${_esc(st.query)}" placeholder="Buscar (B760, H610, ASUS...)" oninput="onMoboModeFilter('query', this.value)" class="col-span-2 bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-white" />
          <select id="mobo-cb-socket" onchange="onMoboModeFilter('socket', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.socket ? 'selected' : ''}>Socket: Todos</option>
            ${['LGA1700', 'AM4', 'AM5', 'LGA1851', 'LGA2011-3'].map(s => `<option value="${s}" ${st.socket === s ? 'selected' : ''}>${s}</option>`).join('')}
          </select>
          <select id="mobo-cb-mem" onchange="onMoboModeFilter('memory', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.memory ? 'selected' : ''}>RAM: Todas</option>
            <option value="DDR4" ${st.memory === 'DDR4' ? 'selected' : ''}>DDR4</option>
            <option value="DDR5" ${st.memory === 'DDR5' ? 'selected' : ''}>DDR5</option>
          </select>
          <select id="mobo-cb-origin" onchange="onMoboModeFilter('origin', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.origin ? 'selected' : ''}>Origem: Todas</option>
            <option value="local" ${st.origin === 'local' ? 'selected' : ''}>Local (BR)</option>
            <option value="uncertain" ${st.origin === 'uncertain' ? 'selected' : ''}>Incerto</option>
            <option value="international" ${st.origin === 'international' ? 'selected' : ''}>Internacional (ICMS)</option>
          </select>
          <select id="mobo-cb-sort" onchange="onMoboModeFilter('sort', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="price" ${st.sort === 'price' ? 'selected' : ''}>Ordenar: Menor Preço</option>
            <option value="cb" ${st.sort === 'cb' ? 'selected' : ''}>Ordenar: C/B Chipset</option>
            <option value="trust" ${st.sort === 'trust' ? 'selected' : ''}>Ordenar: Confiança</option>
          </select>
        </div>

        <div class="flex items-center gap-2 text-xs">
          <span class="text-slate-400">Exibir preços:</span>
          <button type="button" onclick="onMoboModeFilter('priceMode','listed')" class="ui-chip ${st.priceMode === 'listed' ? 'ui-chip--good' : ''}">Preço anunciado</button>
          <button type="button" onclick="onMoboModeFilter('priceMode','landed')" class="ui-chip ${st.priceMode === 'landed' ? 'ui-chip--warn' : ''}">c/ Remessa Conforme (II+ICMS)</button>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-slate-800 text-slate-400 uppercase text-[10px]">
                <th class="py-2 pr-2">#</th>
                <th class="py-2 pr-3">Placa-Mãe</th>
                <th class="py-2 pr-3">Plataforma</th>
                <th class="py-2 pr-3">Origem / Loja</th>
                <th class="py-2 pr-3 text-right">Preço</th>
                <th class="py-2 pr-3 text-right">C/B</th>
                <th class="py-2 text-right">Ações</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/70">
              ${list.slice(0, 120).map((m, idx) => {
                const isIntl = m.origin === 'international' && Number(m.estimated_tax_brl || 0) > 0;
                const priceNote = isIntl && st.priceMode === 'listed'
                  ? `<div class="text-[10px] text-rose-300 font-mono">~${_fmt(m.estimated_landed_brl)} c/ ICMS</div>`
                  : (isIntl && st.priceMode === 'landed' ? `<div class="text-[10px] text-slate-400 font-mono">Anunciado ${_fmt(m.price_brl)}</div>` : '');
                return `
                <tr class="hover:bg-slate-900/60">
                  <td class="py-2.5 pr-2 font-mono text-slate-400">${idx + 1}</td>
                  <td class="py-2.5 pr-3 font-semibold text-slate-100 max-w-xs">${_esc(m.name)}</td>
                  <td class="py-2.5 pr-3 font-mono text-sky-300 whitespace-nowrap">${_esc(m.socket || '?')} / ${_esc(m.memory_type || '?')}<div class="text-[10px] text-slate-400">${_esc(m.chipset || m.brand || '')}</div></td>
                  <td class="py-2.5 pr-3">
                    <div class="flex flex-wrap items-center gap-1">${_originBadgeHtml(m)} ${_trustBadgeHtml(m)}</div>
                    <div class="text-[10px] text-slate-400 mt-0.5">${_esc(m.store_name || '')}</div>
                  </td>
                  <td class="py-2.5 pr-3 text-right font-mono font-bold text-emerald-400 whitespace-nowrap">${_fmt(m._effPrice)}${priceNote}</td>
                  <td class="py-2.5 pr-3 text-right font-mono text-sky-300">${m._cb.toFixed(1)}</td>
                  <td class="py-2.5 text-right whitespace-nowrap space-x-1">
                    <button type="button" onclick="openMoboInDuel('${_esc(m.slug)}')" class="ui-btn ui-btn--sm ui-btn--ghost">Duelo</button>
                    <button type="button" onclick="useMoboInBuilder('${_esc(m.slug)}')" class="ui-btn ui-btn--sm">Usar no PC</button>
                    ${m.offer_url ? `<a href="${_esc(m.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}
                  </td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  /* ========================= MOBO VERSUS ========================= */
  function renderMoboVersusView() {
    const el = document.getElementById('versus-mobo-view');
    if (!el) return;
    const mobos = ((window.DB || DB || {}).motherboards || []).slice().sort((a, b) => a.price_brl - b.price_brl);
    if (!mobos.length) { el.innerHTML = '<div class="ui-card text-sm text-slate-400">Nenhuma placa-mãe carregada.</div>'; return; }
    const st = window._moboModeState;
    if (!st.duelA || !mobos.some(m => m.slug === st.duelA)) {
      const defA = mobos.find(m => m.socket === 'LGA1700' && String(m.memory_type || '').includes('DDR4') && m.origin === 'local') || mobos[0];
      st.duelA = defA.slug;
    }
    if (!st.duelB || !mobos.some(m => m.slug === st.duelB)) {
      const defB = mobos.find(m => m.slug !== st.duelA && m.socket === 'LGA1700' && String(m.memory_type || '').includes('DDR4')) || mobos[Math.min(1, mobos.length - 1)];
      st.duelB = defB.slug;
    }
    const a = mobos.find(m => m.slug === st.duelA);
    const b = mobos.find(m => m.slug === st.duelB);
    const opts = sel => mobos.map(m => `<option value="${_esc(m.slug)}" ${m.slug === sel ? 'selected' : ''}>${_esc(m.name)} (${_esc(m.socket)}/${_esc(m.memory_type)}) — ${_fmt(m.price_brl)}</option>`).join('');
    const aEff = _effectivePrice(a, 'landed');
    const bEff = _effectivePrice(b, 'landed');
    const cheaper = aEff <= bEff ? a : b;
    const diff = Math.abs(aEff - bEff);

    el.innerHTML = `
      <div class="ui-card space-y-5">
        <div class="pb-3 border-b border-slate-800">
          <span class="ui-label">Duelo 1v1 · Placas-Mãe</span>
          <h2 class="ui-title-lg">Comparativo A vs B — Origem, Chipset &amp; Preço Final</h2>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="ui-label block mb-1 text-sky-400">Placa A</label>
            <select id="mobo-duel-a" onchange="window._moboModeState.duelA=this.value; renderMoboVersusView();" class="w-full bg-slate-950 border border-sky-500/40 rounded-lg px-2.5 py-2 text-xs font-bold text-white">${opts(a.slug)}</select>
          </div>
          <div>
            <label class="ui-label block mb-1 text-amber-400">Placa B</label>
            <select id="mobo-duel-b" onchange="window._moboModeState.duelB=this.value; renderMoboVersusView();" class="w-full bg-slate-950 border border-amber-500/40 rounded-lg px-2.5 py-2 text-xs font-bold text-white">${opts(b.slug)}</select>
          </div>
        </div>

        <div class="rounded-xl p-3.5 bg-emerald-500/10 border border-emerald-500/30 text-xs text-slate-100">
          <strong>Veredito de Preço Final (c/ Remessa Conforme quando aplicável):</strong>
          <span class="text-emerald-300 font-bold">${_esc(cheaper.name)}</span> sai cerca de <strong>${_fmt(diff)} mais barata</strong> no checkout estimado (${_fmt(Math.min(aEff, bEff))} vs ${_fmt(Math.max(aEff, bEff))}).
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead><tr class="border-b border-slate-800 text-slate-400"><th class="py-2 text-left">Critério</th><th class="py-2 text-left text-sky-300">Placa A</th><th class="py-2 text-left text-amber-300">Placa B</th></tr></thead>
            <tbody class="divide-y divide-slate-800/70">
              <tr><td class="py-2 text-slate-400">Modelo</td><td class="py-2 font-bold text-white">${_esc(a.name)}</td><td class="py-2 font-bold text-white">${_esc(b.name)}</td></tr>
              <tr><td class="py-2 text-slate-400">Socket / Memória</td><td class="py-2 font-mono">${_esc(a.socket)} / ${_esc(a.memory_type)}</td><td class="py-2 font-mono">${_esc(b.socket)} / ${_esc(b.memory_type)}</td></tr>
              <tr><td class="py-2 text-slate-400">Chipset / Marca</td><td class="py-2">${_esc(a.chipset || '—')} · ${_esc(a.brand || '—')}</td><td class="py-2">${_esc(b.chipset || '—')} · ${_esc(b.brand || '—')}</td></tr>
              <tr><td class="py-2 text-slate-400">Origem / ICMS</td><td class="py-2">${_originBadgeHtml(a)} <span class="text-slate-400">${_esc(a.origin_label || '')}</span></td><td class="py-2">${_originBadgeHtml(b)} <span class="text-slate-400">${_esc(b.origin_label || '')}</span></td></tr>
              <tr><td class="py-2 text-slate-400">Confiança da Loja</td><td class="py-2">${_trustBadgeHtml(a)} ${_esc(a.store_trust_label || '')} · ${_esc(a.store_name || '')}</td><td class="py-2">${_trustBadgeHtml(b)} ${_esc(b.store_trust_label || '')} · ${_esc(b.store_name || '')}</td></tr>
              <tr><td class="py-2 text-slate-400">Preço Anunciado</td><td class="py-2 font-mono font-bold text-emerald-400">${_fmt(a.price_brl)}</td><td class="py-2 font-mono font-bold text-emerald-400">${_fmt(b.price_brl)}</td></tr>
              <tr><td class="py-2 text-slate-400">Estimado c/ Impostos</td><td class="py-2 font-mono font-bold">${_fmt(aEff)}</td><td class="py-2 font-mono font-bold">${_fmt(bEff)}</td></tr>
              <tr><td class="py-2 text-slate-400">Ações</td>
                <td class="py-2 space-x-1"><button type="button" onclick="useMoboInBuilder('${_esc(a.slug)}')" class="ui-btn ui-btn--sm">Usar A no PC</button>${a.offer_url ? `<a href="${_esc(a.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}</td>
                <td class="py-2 space-x-1"><button type="button" onclick="useMoboInBuilder('${_esc(b.slug)}')" class="ui-btn ui-btn--sm">Usar B no PC</button>${b.offer_url ? `<a href="${_esc(b.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  /* ========================= STORAGE HOME ========================= */
  function renderStorageHomeView() {
    const el = document.getElementById('home-storage-view');
    if (!el) return;
    const drives = (window.DB || DB || {}).storages || [];
    const gen45 = drives.filter(s => Number(s.pcie_gen || 0) >= 4);
    const swapWarn = drives.filter(s => s.controller_swap_warning);
    const local1tb = drives.filter(s => s.origin === 'local' && s.capacity_gb >= 900 && s.capacity_gb <= 1100 && s.price_brl > 0)
      .sort((a, b) => a.price_brl - b.price_brl);
    const bestRpgb = drives.filter(s => s.origin === 'local' && s.capacity_gb >= 480 && !s.controller_swap_warning)
      .map(s => ({ ...s, rpgb: s.price_brl / s.capacity_gb }))
      .sort((a, b) => a.rpgb - b.rpgb)[0];

    const groups = [
      { label: 'Melhores 1TB Local BR', items: local1tb.slice(0, 3) },
      { label: 'PCIe 4.0 / 5.0 NVMe', items: gen45.filter(s => s.origin === 'local').sort((a, b) => (a.price_brl / a.capacity_gb) - (b.price_brl / b.capacity_gb)).slice(0, 3) },
      { label: 'TLC / DRAM Recomendados', items: drives.filter(s => String(s.dram_cache || '').toLowerCase().includes('sim') || String(s.nand_type || '').toUpperCase() === 'TLC').sort((a, b) => a.price_brl - b.price_brl).slice(0, 3) }
    ];

    el.innerHTML = `
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <button type="button" onclick="openStorageCBWithFilter('','','','')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">SSDs monitorados</span>
          <span class="ui-kpi-value ui-kpi-value--brand">${drives.length}</span>
          <span class="ui-kpi-sub">${drives.filter(s => s.origin === 'local').length} Local BR</span>
        </button>
        <button type="button" onclick="openStorageCBWithFilter('PCIe 4.0 NVMe','','','')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">NVMe Gen 4 / Gen 5</span>
          <span class="ui-kpi-value ui-kpi-value--good">${gen45.length}</span>
          <span class="ui-kpi-sub">alta velocidade p/ OS e jogos</span>
        </button>
        <button type="button" onclick="openStorageCBWithFilter('','','','noswap')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">Menor R$/GB (sem alerta)</span>
          <span class="ui-kpi-value ui-kpi-value--good">${bestRpgb ? `R$ ${bestRpgb.rpgb.toFixed(2)}` : '--'}</span>
          <span class="ui-kpi-sub truncate">${bestRpgb ? _esc(bestRpgb.name) : '—'}</span>
        </button>
        <button type="button" onclick="openStorageCBWithFilter('','','','noswap')" class="ui-kpi ui-card--interactive text-left">
          <span class="ui-kpi-label">Alertas QLC / troca</span>
          <span class="ui-kpi-value text-amber-400">${swapWarn.length}</span>
          <span class="ui-kpi-sub">sinalizados para revisão</span>
        </button>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-4">
        ${groups.map(grp => `
          <div class="ui-card space-y-2.5">
            <div class="flex items-center justify-between">
              <h3 class="ui-title-md">${grp.label}</h3>
              <button type="button" onclick="switchTab('cb')" class="text-xs font-semibold text-sky-400 hover:underline">Ver todos →</button>
            </div>
            ${grp.items.length ? grp.items.map(s => `
              <button type="button" onclick="openStorageInDuel('${_esc(s.slug)}')" class="w-full text-left p-2.5 rounded-xl bg-slate-900/70 border border-slate-800 hover:border-sky-500/40 transition">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-xs font-bold text-slate-100 truncate">${_esc(s.name)}</span>
                  <span class="ui-mono text-xs font-bold text-emerald-400 shrink-0">${_fmt(s.price_brl)}</span>
                </div>
                <div class="flex flex-wrap items-center gap-1 mt-1">
                  <span class="text-[10px] font-mono text-sky-300">${s.capacity_gb}GB · ${_esc(s.interface)} · ${s.read_mbs} MB/s</span>
                  ${s.controller_swap_warning ? '<span class="text-[10px] px-1 rounded bg-amber-500/20 text-amber-300 font-bold">⚠ QLC/Troca</span>' : ''}
                </div>
              </button>
            `).join('') : '<div class="text-xs text-slate-400">Nenhum SSD neste filtro.</div>'}
          </div>
        `).join('')}
      </div>
    `;
  }

  /* ========================= STORAGE CB ========================= */
  function renderStorageCBView() {
    const el = document.getElementById('cb-storage-view');
    if (!el) return;
    const st = window._storageModeState;
    const list = _getFilteredStorages();

    el.innerHTML = `
      <div class="ui-card space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-800">
          <div>
            <span class="ui-label">Ranking Armazenamento</span>
            <h2 class="ui-title-lg">SSDs &amp; Armazenamento — R$/GB, NAND &amp; DRAM (${list.length})</h2>
          </div>
          <div class="flex flex-wrap items-center gap-1.5">
            <button type="button" onclick="openStorageCBWithFilter('PCIe 4.0 NVMe','1tb','','noswap')" class="ui-chip ui-chip--good">1TB NVMe Gen4</button>
            <button type="button" onclick="openStorageCBWithFilter('','','','dram')" class="ui-chip">Com DRAM</button>
            <button type="button" onclick="openStorageCBWithFilter('','','','noswap')" class="ui-chip">Sem alerta QLC</button>
            <button type="button" onclick="openStorageCBWithFilter('','','','')" class="ui-chip">Limpar filtros</button>
          </div>
        </div>

        <div class="grid grid-cols-2 md:grid-cols-6 gap-2 text-xs">
          <input type="text" id="storage-cb-search" value="${_esc(st.query)}" placeholder="Buscar (KC3000, SN770, 1TB...)" oninput="onStorageModeFilter('query', this.value)" class="col-span-2 bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-white" />
          <select id="storage-cb-iface" onchange="onStorageModeFilter('iface', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.iface ? 'selected' : ''}>Interface: Todas</option>
            ${['PCIe 5.0 NVMe', 'PCIe 4.0 NVMe', 'PCIe 3.0 NVMe', 'SATA III', 'HDD SATA'].map(i => `<option value="${i}" ${st.iface === i ? 'selected' : ''}>${i}</option>`).join('')}
          </select>
          <select id="storage-cb-cap" onchange="onStorageModeFilter('cap', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.cap ? 'selected' : ''}>Capacidade: Todas</option>
            <option value="sub512" ${st.cap === 'sub512' ? 'selected' : ''}>≤ 512GB</option>
            <option value="1tb" ${st.cap === '1tb' ? 'selected' : ''}>1TB</option>
            <option value="2tb" ${st.cap === '2tb' ? 'selected' : ''}>2TB+</option>
          </select>
          <select id="storage-cb-nand" onchange="onStorageModeFilter('nandFilter', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="" ${!st.nandFilter ? 'selected' : ''}>NAND/DRAM: Todos</option>
            <option value="tlc" ${st.nandFilter === 'tlc' ? 'selected' : ''}>Apenas TLC</option>
            <option value="dram" ${st.nandFilter === 'dram' ? 'selected' : ''}>Com DRAM</option>
            <option value="noswap" ${st.nandFilter === 'noswap' ? 'selected' : ''}>Sem alerta QLC/troca</option>
          </select>
          <select id="storage-cb-sort" onchange="onStorageModeFilter('sort', this.value)" class="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-200">
            <option value="rpgb" ${st.sort === 'rpgb' ? 'selected' : ''}>Ordenar: R$/GB</option>
            <option value="price" ${st.sort === 'price' ? 'selected' : ''}>Ordenar: Menor Preço</option>
            <option value="read" ${st.sort === 'read' ? 'selected' : ''}>Ordenar: Leitura MB/s</option>
            <option value="cb" ${st.sort === 'cb' ? 'selected' : ''}>Ordenar: C/B Técnico</option>
          </select>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-slate-800 text-slate-400 uppercase text-[10px]">
                <th class="py-2 pr-2">#</th>
                <th class="py-2 pr-3">SSD / Drive</th>
                <th class="py-2 pr-3">Interface / Leitura</th>
                <th class="py-2 pr-3">NAND / DRAM / TBW</th>
                <th class="py-2 pr-3">Origem</th>
                <th class="py-2 pr-3 text-right">R$/GB</th>
                <th class="py-2 pr-3 text-right">Preço</th>
                <th class="py-2 text-right">Ações</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/70">
              ${list.map((s, idx) => `
                <tr class="hover:bg-slate-900/60">
                  <td class="py-2.5 pr-2 font-mono text-slate-400">${idx + 1}</td>
                  <td class="py-2.5 pr-3 font-semibold text-slate-100 max-w-xs">
                    ${_esc(s.name)}
                    ${s.controller_swap_warning ? `<div class="text-[10px] text-amber-300 mt-0.5">⚠ ${_esc(s.controller_swap_warning)}</div>` : ''}
                  </td>
                  <td class="py-2.5 pr-3 font-mono text-sky-300 whitespace-nowrap">${_esc(s.capacity_gb)}GB · ${_esc(s.interface)}<div class="text-[10px] text-slate-400">${_esc(s.form_factor)} · ${s.read_mbs} MB/s</div></td>
                  <td class="py-2.5 pr-3 whitespace-nowrap">
                    <span class="font-semibold text-slate-200">${_esc(s.nand_type || 'N/I')}</span> · <span class="text-slate-300">${_esc(s.dram_cache || 'N/I')}</span>
                    <div class="text-[10px] text-slate-400 font-mono">${s.tbw_est ? `~${s.tbw_est} TBW` : 'TBW N/I'}</div>
                  </td>
                  <td class="py-2.5 pr-3"><div class="flex flex-wrap items-center gap-1">${_originBadgeHtml(s)} ${_trustBadgeHtml(s)}</div><div class="text-[10px] text-slate-400 mt-0.5">${_esc(s.store_name || '')}</div></td>
                  <td class="py-2.5 pr-3 text-right font-mono text-sky-300 whitespace-nowrap">R$ ${s._rpgb.toFixed(2)}</td>
                  <td class="py-2.5 pr-3 text-right font-mono font-bold text-emerald-400 whitespace-nowrap">${_fmt(s._effPrice)}</td>
                  <td class="py-2.5 text-right whitespace-nowrap space-x-1">
                    <button type="button" onclick="openStorageInDuel('${_esc(s.slug)}')" class="ui-btn ui-btn--sm ui-btn--ghost">Duelo</button>
                    <button type="button" onclick="useStorageInBuilder('${_esc(s.slug)}')" class="ui-btn ui-btn--sm">Usar no PC</button>
                    ${s.offer_url ? `<a href="${_esc(s.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  /* ========================= STORAGE VERSUS ========================= */
  function renderStorageVersusView() {
    const el = document.getElementById('versus-storage-view');
    if (!el) return;
    const drives = ((window.DB || DB || {}).storages || []).slice().sort((a, b) => a.price_brl - b.price_brl);
    if (!drives.length) { el.innerHTML = '<div class="ui-card text-sm text-slate-400">Nenhum SSD carregado.</div>'; return; }
    const st = window._storageModeState;
    if (!st.duelA || !drives.some(s => s.slug === st.duelA)) {
      const defA = drives.find(s => Number(s.pcie_gen || 0) >= 4) || drives[0];
      st.duelA = defA.slug;
    }
    if (!st.duelB || !drives.some(s => s.slug === st.duelB)) {
      const defB = drives.find(s => s.slug !== st.duelA && s.capacity_gb >= 900) || drives[Math.min(1, drives.length - 1)];
      st.duelB = defB.slug;
    }
    const a = drives.find(s => s.slug === st.duelA);
    const b = drives.find(s => s.slug === st.duelB);
    const opts = sel => drives.map(s => `<option value="${_esc(s.slug)}" ${s.slug === sel ? 'selected' : ''}>${_esc(s.name)} (${s.capacity_gb}GB · ${_esc(s.interface)}) — ${_fmt(s.price_brl)}</option>`).join('');
    const aRpgb = a.price_brl / Math.max(1, a.capacity_gb || 1);
    const bRpgb = b.price_brl / Math.max(1, b.capacity_gb || 1);
    const aPerf = _storagePerfScore(a);
    const bPerf = _storagePerfScore(b);
    const winner = (aPerf - bPerf) >= 8 ? a : ((bPerf - aPerf) >= 8 ? b : (aRpgb <= bRpgb ? a : b));

    el.innerHTML = `
      <div class="ui-card space-y-5">
        <div class="pb-3 border-b border-slate-800">
          <span class="ui-label">Duelo 1v1 · Armazenamento</span>
          <h2 class="ui-title-lg">Comparativo A vs B — Interface, NAND, DRAM &amp; R$/GB</h2>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="ui-label block mb-1 text-sky-400">SSD A</label>
            <select id="storage-duel-a" onchange="window._storageModeState.duelA=this.value; renderStorageVersusView();" class="w-full bg-slate-950 border border-sky-500/40 rounded-lg px-2.5 py-2 text-xs font-bold text-white">${opts(a.slug)}</select>
          </div>
          <div>
            <label class="ui-label block mb-1 text-amber-400">SSD B</label>
            <select id="storage-duel-b" onchange="window._storageModeState.duelB=this.value; renderStorageVersusView();" class="w-full bg-slate-950 border border-amber-500/40 rounded-lg px-2.5 py-2 text-xs font-bold text-white">${opts(b.slug)}</select>
          </div>
        </div>

        <div class="rounded-xl p-3.5 bg-emerald-500/10 border border-emerald-500/30 text-xs text-slate-100">
          <strong>Veredito Técnico/C-B:</strong> <span class="text-emerald-300 font-bold">${_esc(winner.name)}</span> leva vantagem neste confronto (R$/GB: A = R$ ${aRpgb.toFixed(2)} vs B = R$ ${bRpgb.toFixed(2)} · Índice técnico: A = ${aPerf} vs B = ${bPerf}).
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead><tr class="border-b border-slate-800 text-slate-400"><th class="py-2 text-left">Critério</th><th class="py-2 text-left text-sky-300">SSD A</th><th class="py-2 text-left text-amber-300">SSD B</th></tr></thead>
            <tbody class="divide-y divide-slate-800/70">
              <tr><td class="py-2 text-slate-400">Modelo</td><td class="py-2 font-bold text-white">${_esc(a.name)}</td><td class="py-2 font-bold text-white">${_esc(b.name)}</td></tr>
              <tr><td class="py-2 text-slate-400">Interface / Formato</td><td class="py-2 font-mono">${_esc(a.interface)} · ${_esc(a.form_factor)}</td><td class="py-2 font-mono">${_esc(b.interface)} · ${_esc(b.form_factor)}</td></tr>
              <tr><td class="py-2 text-slate-400">Capacidade / Leitura</td><td class="py-2 font-mono">${a.capacity_gb}GB · ${a.read_mbs} MB/s</td><td class="py-2 font-mono">${b.capacity_gb}GB · ${b.read_mbs} MB/s</td></tr>
              <tr><td class="py-2 text-slate-400">NAND / DRAM / TBW</td><td class="py-2">${_esc(a.nand_type)} · ${_esc(a.dram_cache)} · ${a.tbw_est || '?'} TBW</td><td class="py-2">${_esc(b.nand_type)} · ${_esc(b.dram_cache)} · ${b.tbw_est || '?'} TBW</td></tr>
              <tr><td class="py-2 text-slate-400">Alerta QLC / Troca</td><td class="py-2">${a.controller_swap_warning ? `<span class="text-amber-300">⚠ ${_esc(a.controller_swap_warning)}</span>` : '<span class="text-emerald-300">✓ Sem alerta</span>'}</td><td class="py-2">${b.controller_swap_warning ? `<span class="text-amber-300">⚠ ${_esc(b.controller_swap_warning)}</span>` : '<span class="text-emerald-300">✓ Sem alerta</span>'}</td></tr>
              <tr><td class="py-2 text-slate-400">Origem / Confiança</td><td class="py-2">${_originBadgeHtml(a)} ${_trustBadgeHtml(a)} ${_esc(a.store_name || '')}</td><td class="py-2">${_originBadgeHtml(b)} ${_trustBadgeHtml(b)} ${_esc(b.store_name || '')}</td></tr>
              <tr><td class="py-2 text-slate-400">Preço / R$/GB</td><td class="py-2 font-mono font-bold text-emerald-400">${_fmt(a.price_brl)} <span class="text-slate-400">(R$ ${aRpgb.toFixed(2)}/GB)</span></td><td class="py-2 font-mono font-bold text-emerald-400">${_fmt(b.price_brl)} <span class="text-slate-400">(R$ ${bRpgb.toFixed(2)}/GB)</span></td></tr>
              <tr><td class="py-2 text-slate-400">Ações</td>
                <td class="py-2 space-x-1"><button type="button" onclick="useStorageInBuilder('${_esc(a.slug)}')" class="ui-btn ui-btn--sm">Usar A no PC</button>${a.offer_url ? `<a href="${_esc(a.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}</td>
                <td class="py-2 space-x-1"><button type="button" onclick="useStorageInBuilder('${_esc(b.slug)}')" class="ui-btn ui-btn--sm">Usar B no PC</button>${b.offer_url ? `<a href="${_esc(b.offer_url)}" target="_blank" rel="noopener" class="ui-btn ui-btn--sm ui-btn--good">Oferta ↗</a>` : ''}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  /* ========================= HELPERS / EXPORTS ========================= */
  window.onMoboModeFilter = function (field, val) {
    window._moboModeState[field] = val;
    renderMoboCBView();
  };
  window.openMoboCBWithFilter = function (socket, memory, origin) {
    window._moboModeState.socket = socket;
    window._moboModeState.memory = memory;
    window._moboModeState.origin = origin;
    if (STATE.context !== 'mobo') setMainContext('mobo', false);
    switchTab('cb');
  };
  window.openMoboInDuel = function (slug) {
    window._moboModeState.duelA = slug;
    if (STATE.context !== 'mobo') setMainContext('mobo', false);
    switchTab('versus');
  };
  window.useMoboInBuilder = function (slug) {
    if (typeof onBuilderCatalogPick === 'function') onBuilderCatalogPick('mobo', slug);
    switchTab('builder');
  };

  window.onStorageModeFilter = function (field, val) {
    window._storageModeState[field] = val;
    renderStorageCBView();
  };
  window.openStorageCBWithFilter = function (iface, cap, origin, nandFilter) {
    window._storageModeState.iface = iface;
    window._storageModeState.cap = cap;
    window._storageModeState.origin = origin;
    window._storageModeState.nandFilter = nandFilter;
    if (STATE.context !== 'storage') setMainContext('storage', false);
    switchTab('cb');
  };
  window.openStorageInDuel = function (slug) {
    window._storageModeState.duelA = slug;
    if (STATE.context !== 'storage') setMainContext('storage', false);
    switchTab('versus');
  };
  window.useStorageInBuilder = function (slug) {
    if (typeof onBuilderCatalogPick === 'function') onBuilderCatalogPick('storage', slug);
    switchTab('builder');
  };

  window.renderMoboHomeView = renderMoboHomeView;
  window.renderMoboCBView = renderMoboCBView;
  window.renderMoboVersusView = renderMoboVersusView;
  window.renderStorageHomeView = renderStorageHomeView;
  window.renderStorageCBView = renderStorageCBView;
  window.renderStorageVersusView = renderStorageVersusView;
})();
