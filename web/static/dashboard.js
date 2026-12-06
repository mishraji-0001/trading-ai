(() => {
    let token = localStorage.getItem('token');
    let currentUser = null;
    let autoPredInterval = null;
    let autoRiskInterval = null;
    let liveDataInterval = null;
    let updateCount = 0;
    const $ = (s) => document.querySelector(s);
    const $$ = (s) => document.querySelectorAll(s);
    const J = async (url, opts) => { const r = await fetch(url, opts); return r.json(); };
    const AH = () => token ? { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' } : { 'Content-Type': 'application/json' };

    // ── Auth ──
    async function login(u, p) {
        const d = await J('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: u, password: p }) });
        if (d.token) { token = d.token; localStorage.setItem('token', token); currentUser = d.user; updateUserUI(); $('#login-modal').style.display = 'none'; }
        else alert(d.error || 'Login failed');
    }
    function logout() { token = null; currentUser = null; localStorage.removeItem('token'); updateUserUI(); }
    window.__logout = logout;
    function updateUserUI() {
        const s = $('#auth-section');
        if (currentUser) s.innerHTML = `<span style="color:var(--accent-green);font-size:11px;font-family:var(--font-mono)">${currentUser.username}</span><button class="btn-sm" style="margin-left:4px" onclick="window.__logout()">Exit</button>`;
        else { s.innerHTML = `<button id="login-btn" class="btn-sm">Login</button>`; $('#login-btn').onclick = () => $('#login-modal').style.display = 'flex'; }
    }

    // ── Navigation ──
    function switchView(v) {
        $$('.view').forEach(x => x.classList.remove('active'));
        $$('.nav-btn').forEach(b => b.classList.remove('active'));
        $(`#view-${v}`).classList.add('active');
        $(`.nav-btn[data-view="${v}"]`).classList.add('active');
        if (v === 'dashboard') loadDashboard();
        else if (v === 'charts') { loadChart(1); loadChart(2); }
        else if (v === 'prediction') loadPrediction();
        else if (v === 'risk') loadRisk();
        else if (v === 'portfolio') loadPortfolio();
        else if (v === 'heatmap') loadHeatmap();
        else if (v === 'patterns') loadPatterns();
        else if (v === 'company') loadCompany();
        else if (v === 'signals') loadSignals();
        else if (v === 'calculators') {}
        else if (v === 'markets') loadMarketSection('fno');
        else if (v === 'news') loadNews();
        else if (v === 'paper') loadPaper();
        else if (v === 'backtest') loadBacktestStrategies();
        else if (v === 'options') loadOptions();
        else if (v === 'earnings') loadEarnings();
        else if (v === 'sentiment') loadSentiment();
        else if (v === 'tax') { loadTaxHarvest(); loadTaxRegime(); }
    }

    // ── Chart Helpers ──
    const CHART_LAYOUT = { paper_bgcolor: '#0a0e17', plot_bgcolor: '#0a0e17', font: { color: '#94a3b8', family: 'JetBrains Mono', size: 10 }, margin: { l: 45, r: 15, t: 5, b: 25 }, xaxis: { rangeslider: { visible: false }, gridcolor: '#1a2332', linecolor: '#2a3a4e' }, yaxis: { gridcolor: '#1a2332', linecolor: '#2a3a4e' }, showlegend: false };
    const CHART_CFG = { responsive: true, displayModeBar: true, modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d'], modeBarButtonsToAdd: ['drawline', 'drawopenpath', 'drawrect', 'eraseshape'], displaylogo: false };

    function candleTrace(d, name) {
        return { x: d.dates, open: d.open, high: d.high, low: d.low, close: d.close, type: 'candlestick', name: name || '', increasing: { line: { color: '#10b981' } }, decreasing: { line: { color: '#ef4444' } } };
    }
    function volBar(d) {
        return { x: d.dates, y: d.volume, type: 'bar', name: 'Vol', yaxis: 'y2', marker: { color: d.close.map((c, i) => i > 0 && c >= d.close[i - 1] ? 'rgba(16,185,129,0.3)' : 'rgba(239,68,68,0.3)') } };
    }
    function smaLine(d, period) {
        const closes = d.close; const sma = [];
        for (let i = 0; i < closes.length; i++) { if (i < period - 1) { sma.push(null); } else { sma.push(closes.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0) / period); } }
        return { x: d.dates, y: sma, type: 'scatter', mode: 'lines', name: `SMA${period}`, line: { color: '#f59e0b', width: 1 } };
    }
    function emaLine(d, period) {
        const closes = d.close; const ema = []; let k = 2 / (period + 1); let prev = closes[0];
        for (let i = 0; i < closes.length; i++) { if (i === 0) { ema.push(closes[0]); prev = closes[0]; } else { prev = closes[i] * k + prev * (1 - k); ema.push(prev); } }
        return { x: d.dates, y: ema, type: 'scatter', mode: 'lines', name: `EMA${period}`, line: { color: '#06b6d4', width: 1 } };
    }
    function bbTraces(d) {
        const period = 20; const stds = []; const up = []; const mid = []; const low = [];
        for (let i = 0; i < d.close.length; i++) {
            if (i < period - 1) { up.push(null); mid.push(null); low.push(null); continue; }
            const slice = d.close.slice(i - period + 1, i + 1); const mean = slice.reduce((a, b) => a + b, 0) / period;
            const std = Math.sqrt(slice.reduce((a, b) => a + (b - mean) ** 2, 0) / period);
            mid.push(mean); up.push(mean + 2 * std); low.push(mean - 2 * std);
        }
        return [
            { x: d.dates, y: up, type: 'scatter', mode: 'lines', name: 'BB Upper', line: { color: 'rgba(139,92,246,0.5)', width: 1, dash: 'dot' } },
            { x: d.dates, y: mid, type: 'scatter', mode: 'lines', name: 'BB Mid', line: { color: 'rgba(139,92,246,0.3)', width: 1 } },
            { x: d.dates, y: low, type: 'scatter', mode: 'lines', name: 'BB Lower', line: { color: 'rgba(139,92,246,0.5)', width: 1, dash: 'dot' } },
            { x: d.dates, y: up, fill: 'none', fillcolor: 'rgba(139,92,246,0.05)' }
        ];
    }

    // ── Dashboard ──
    async function loadDashboard() {
        loadMarketTicker();
        loadWatchlist();
        loadMainChart();
        loadQuickRisk();
        loadDashSignals();
        loadTopMovers();
        loadAIDashInsight();
    }

    async function loadMarketTicker() {
        try {
            const d = await J('/api/market/overview');
            if (d.indices) $('#market-ticker').innerHTML = d.indices.map(i => {
                const c = (i.change_pct || 0).toFixed(2);
                return `<div class="ticker-item"><span class="ticker-name">${i.name}</span><span class="ticker-price">${i.price ? '\u20B9' + Number(i.price).toLocaleString() : '--'}</span><span class="change ${c >= 0 ? 'up' : 'down'}">${c}%</span></div>`;
            }).join('');
        } catch (e) { $('#market-ticker').innerHTML = '<span style="color:var(--text-muted);font-size:11px">Loading market data...</span>'; }
    }

    async function loadWatchlist() {
        const p = $('#watchlist-panel');
        if (!token) { p.innerHTML = '<div class="empty-state"><button class="btn-primary btn-sm" onclick="document.querySelector(\'#login-modal\').style.display=\'flex\'">Login for Watchlist</button></div>'; return; }
        try {
            const d = await J('/api/watchlist', { headers: AH() });
            if (!d.watchlist || d.watchlist.length === 0) { p.innerHTML = '<div class="empty-state">Empty - use Screener to add</div>'; return; }
            p.innerHTML = d.watchlist.map(s => `<div class="stock-row" onclick="window.__goStock('${s.symbol}')"><span class="symbol">${s.symbol.replace('.NS','')}</span><span class="price" id="wl-${s.symbol.replace('.','_')}">..</span><span class="change">--</span></div>`).join('');
            d.watchlist.forEach(async s => {
                try { const d2 = await J(`/api/stocks/${s.symbol}`); const el = $(`#wl-${s.symbol.replace('.','_')}`); if (el && d2.live_price) el.textContent = '\u20B9' + d2.live_price.toFixed(2); } catch (e) {}
            });
        } catch (e) { p.innerHTML = '<div class="empty-state">Error</div>'; }
    }

    async function loadMainChart() {
        const sel = $('#dash-symbol');
        if (sel && !sel.value) sel.value = 'RELIANCE.NS';
        const sym = (sel || {}).value || 'RELIANCE.NS';
        const period = ($('#dash-period') || {}).value || '1mo';
        try {
            const d = await J(`/api/stocks/${sym}/history?period=${period}`);
            if (d.error) { $('#main-chart').innerHTML = '<div class="empty-state">No data for ' + sym + '</div>'; return; }
            const traces = [candleTrace(d, sym)];
            const active = [...$$('.ind-btn.active')].map(b => b.dataset.ind);
            if (active.includes('vol')) traces.push(volBar(d));
            if (active.includes('sma')) { traces.push(smaLine(d, 20)); traces.push(smaLine(d, 50)); }
            if (active.includes('ema')) traces.push(emaLine(d, 12));
            if (active.includes('bb')) traces.push(...bbTraces(d));
            const layout = { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price (INR)' }, yaxis2: active.includes('vol') ? { overlaying: 'y', side: 'right', showgrid: false } : undefined };
            Plotly.newPlot('main-chart', traces, layout, CHART_CFG);
            // Separate volume chart
            if (active.includes('vol')) {
                Plotly.newPlot('main-volume', [volBar(d)], { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Vol' }, height: 80, margin: { l: 45, r: 15, t: 0, b: 20 } }, CHART_CFG);
            } else { $('#main-volume').innerHTML = ''; }
        } catch (e) { console.error('Chart error:', e); }
    }

    // Indicator toggle
    $$('.ind-btn').forEach(b => b.addEventListener('click', () => { b.classList.toggle('active'); loadMainChart(); }));
    $('#dash-load').onclick = () => loadMainChart();

    async function loadQuickRisk() {
        const sym = ($('#dash-symbol') || {}).value || 'RELIANCE.NS';
        try { const d = await J(`/api/risk/${sym}`); const c = d.risk_score >= 60 ? 'var(--accent-red)' : d.risk_score >= 30 ? 'var(--accent-yellow)' : 'var(--accent-green)';
            $('#dash-risk').innerHTML = `<div class="risk-gauge"><div class="score" style="color:${c};font-size:32px">${d.risk_score}</div><div class="label" style="color:${c}">${d.status}</div></div>`; } catch (e) {}
    }

    async function loadDashSignals() {
        try {
            const sym = ($('#dash-symbol') || {}).value || 'RELIANCE.NS';
            const d = await J(`/api/stocks/${sym}/signals`);
            if (!d || d.error) { $('#dash-signals').innerHTML = '<div class="empty-state">No signals</div>'; return; }
            const items = Object.entries(d).filter(([k]) => k !== 'overall').map(([k, v]) => {
                const cls = v.signal === 'BUY' ? 'buy' : v.signal === 'SELL' ? 'sell' : 'hold';
                return `<div class="signal-card ${cls}"><div style="display:flex;justify-content:space-between"><strong>${k}</strong><span style="font-size:10px;color:${v.signal === 'BUY' ? 'var(--profit)' : v.signal === 'SELL' ? 'var(--loss)' : 'var(--text-muted)'}">${v.signal}</span></div><div style="font-size:10px;color:var(--text-secondary)">${v.reason || ''}</div></div>`;
            }).join('');
            const overall = d.overall;
            if (overall) items.unshift(`<div class="signal-card ${overall.signal === 'BUY' ? 'buy' : overall.signal === 'SELL' ? 'sell' : 'hold'}" style="border-width:2px"><div style="display:flex;justify-content:space-between"><strong style="font-size:13px">OVERALL: ${overall.signal}</strong><span style="font-size:10px">Strength: ${overall.strength?.toFixed(0)}%</span></div></div>`);
            $('#dash-signals').innerHTML = items;
        } catch (e) { $('#dash-signals').innerHTML = ''; }
    }

    async function loadTopMovers() {
        try {
            const d = await J('/api/stocks');
            if (!d.stocks) return;
            // Just show first 8 with mock data since we don't have live prices without API
            const stocks = d.stocks.slice(0, 8);
            $('#top-movers').innerHTML = `<div style="font-size:11px;color:var(--text-secondary)">Select a stock from Watchlist or Screener to see live data.</div><div style="margin-top:8px">${stocks.map(s => `<div class="stock-row" onclick="window.__goStock('${s.symbol}')"><span class="symbol">${s.symbol.replace('.NS','')}</span><span style="font-size:10px;color:var(--text-secondary)">${s.sector}</span></div>`).join('')}</div>`;
        } catch (e) {}
    }

    async function loadAIDashInsight() {
        const sym = ($('#dash-symbol') || {}).value || 'RELIANCE.NS';
        try {
            const [pred, risk] = await Promise.all([J(`/api/predict/${sym}`), J(`/api/risk/${sym}`)]);
            let html = `<div style="font-size:11px">`;
            if (pred.predictions && pred.predictions.length > 0) {
                const last = pred.predictions[pred.predictions.length - 1];
                html += `<div style="margin-bottom:8px"><strong>Prediction (${pred.predictions.length} candles):</strong></div>`;
                html += `<div style="color:var(--text-secondary)">Last pred close: <span style="color:var(--accent-purple);font-family:var(--font-mono)">\u20B9${last.close}</span></div>`;
                html += `<div style="color:var(--text-secondary)">Confidence: <span style="font-family:var(--font-mono)">${last.confidence}%</span></div>`;
            }
            if (risk.risk_score !== undefined) {
                const rc = risk.risk_score >= 60 ? 'var(--accent-red)' : risk.risk_score >= 30 ? 'var(--accent-yellow)' : 'var(--accent-green)';
                html += `<div style="margin-top:8px">Risk: <span style="color:${rc};font-family:var(--font-mono);font-weight:700">${risk.risk_score}/100 ${risk.status}</span></div>`;
            }
            html += `</div>`;
            $('#ai-insight').innerHTML = html;
            $('#pred-mini').innerHTML = `<div style="font-size:11px;color:var(--text-secondary)">Model accuracy: <strong>${pred.model_accuracy || 0}%</strong><br>Trained: ${pred.trained_at === 'never' ? 'No' : 'Yes'}</div>`;
        } catch (e) {}
    }

    // ── Charts View ──
    async function loadChart(n) {
        const sym = $(`#c${n}-symbol`).value; const period = $(`#c${n}-period`).value;
        try {
            const d = await J(`/api/stocks/${sym}/history?period=${period}`);
            if (d.error) return;
            Plotly.newPlot(`chart${n}`, [candleTrace(d, sym)], { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: sym } }, CHART_CFG);
            // MACD below
            if (d.close && d.close.length >= 26) {
                const ema12 = [], ema26 = [], macdLine = [], signalLine = [];
                let p12 = d.close[0], p26 = d.close[0];
                const k12 = 2 / 13, k26 = 2 / 27;
                for (let i = 0; i < d.close.length; i++) {
                    p12 = d.close[i] * k12 + p12 * (1 - k12); p26 = d.close[i] * k26 + p26 * (1 - k26);
                    ema12.push(p12); ema26.push(p26); macdLine.push(p12 - p26);
                }
                let sig = macdLine[0]; const k9 = 2 / 10;
                for (let i = 0; i < macdLine.length; i++) { sig = macdLine[i] * k9 + sig * (1 - k9); signalLine.push(sig); }
                const hist = macdLine.map((v, i) => v - signalLine[i]);
                Plotly.newPlot(`chart${n}-macd`, [
                    { x: d.dates, y: macdLine, type: 'scatter', mode: 'lines', name: 'MACD', line: { color: '#3b82f6', width: 1 } },
                    { x: d.dates, y: signalLine, type: 'scatter', mode: 'lines', name: 'Signal', line: { color: '#ef4444', width: 1 } },
                    { x: d.dates, y: hist, type: 'bar', name: 'Hist', marker: { color: hist.map(v => v >= 0 ? 'rgba(16,185,129,0.5)' : 'rgba(239,68,68,0.5)') } }
                ], { ...CHART_LAYOUT, margin: { l: 45, r: 15, t: 0, b: 20 }, yaxis: { ...CHART_LAYOUT.yaxis } }, CHART_CFG);
            }
            // Volume Profile
            if (d.close) {
                const prices = d.close; const min = Math.min(...d.low); const max = Math.max(...d.high);
                const bins = 20; const step = (max - min) / bins; const profile = new Array(bins).fill(0);
                const binPrices = [];
                for (let i = 0; i < bins; i++) binPrices.push(min + step * (i + 0.5));
                for (let i = 0; i < prices.length; i++) { const idx = Math.min(bins - 1, Math.floor((prices[i] - min) / step)); profile[idx] += (d.volume ? d.volume[i] : 1); }
                Plotly.newPlot('volume-profile', [{
                    y: binPrices, x: profile, type: 'bar', orientation: 'h',
                    marker: { color: binPrices.map(p => p > prices[prices.length - 1] ? 'rgba(239,68,68,0.4)' : 'rgba(16,185,129,0.4)') }
                }], { ...CHART_LAYOUT, margin: { l: 60, r: 15, t: 5, b: 20 }, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price' }, xaxis: { ...CHART_LAYOUT.xaxis, title: 'Volume' } }, CHART_CFG);
            }
        } catch (e) {}
    }
    $$('.chart-load-btn').forEach(b => b.addEventListener('click', () => loadChart(b.dataset.chart)));

    // ── Prediction ──
    async function loadPrediction() {
        const sym = ($('#pred-symbol') || {}).value || 'RELIANCE.NS';
        try {
            const [hist, pred] = await Promise.all([J(`/api/stocks/${sym}/history?period=3mo`), J(`/api/predict/${sym}`)]);
            if (hist.error || pred.error) return;
            const traces = [candleTrace(hist, 'Actual')];
            // Prediction candles
            const lastDate = new Date(hist.dates[hist.dates.length - 1]);
            const predDates = pred.predictions.map((_, i) => { const d = new Date(lastDate); d.setDate(d.getDate() + i + 1); return d.toISOString().split('T')[0]; });
            traces.push({
                x: predDates, open: pred.predictions.map(p => p.open), high: pred.predictions.map(p => p.high), low: pred.predictions.map(p => p.low), close: pred.predictions.map(p => p.close),
                type: 'candlestick', name: 'Predicted',
                increasing: { line: { color: '#8b5cf6', width: 2 }, fillcolor: 'rgba(139,92,246,0.15)' },
                decreasing: { line: { color: '#f59e0b', width: 2 }, fillcolor: 'rgba(245,158,11,0.15)' }
            });
            // Confidence zone
            if ($('#pred-show-conf') && $('#pred-show-conf').checked) {
                traces.push({ x: predDates, y: pred.predictions.map(p => p.close * (1 + (100 - p.confidence) / 500)), type: 'scatter', mode: 'lines', name: 'Upper', line: { color: 'transparent' }, showlegend: false });
                traces.push({ x: predDates, y: pred.predictions.map(p => p.close * (1 - (100 - p.confidence) / 500)), type: 'scatter', mode: 'lines', name: 'Lower', fill: 'tonexty', fillcolor: 'rgba(139,92,246,0.08)', line: { color: 'transparent' } });
            }
            const layout = { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price (INR)' },
                shapes: [{ type: 'line', x0: hist.dates[hist.dates.length - 1], x1: hist.dates[hist.dates.length - 1], y0: 0, y1: 1, yref: 'paper', line: { color: '#64748b', width: 1, dash: 'dash' } }],
                annotations: [{ x: hist.dates[hist.dates.length - 1], y: 1.02, yref: 'paper', text: 'NOW', showarrow: false, font: { color: '#64748b', size: 10 } }] };
            Plotly.newPlot('prediction-chart', traces, layout, CHART_CFG);

            // Model info
            const acc = await J(`/api/predict/${sym}/accuracy`);
            $('#pred-model-info').innerHTML = `<div class="stat-grid"><div class="stat-item"><div class="stat-value" style="color:${acc.model_accuracy > 70 ? 'var(--accent-green)' : 'var(--accent-yellow)'};font-size:24px">${acc.model_accuracy || 0}%</div><div class="stat-label">Accuracy</div></div><div class="stat-item"><div class="stat-value" style="font-size:24px">${acc.training_samples || 0}</div><div class="stat-label">Samples</div></div></div><div style="margin-top:8px;font-size:11px;color:var(--text-secondary)">Error: ${acc.avg_error_pct || 0}% | Trained: ${acc.trained_at === 'never' ? 'No' : acc.trained_at.split('T')[0]}</div>`;

            // Prediction table
            $('#pred-table').innerHTML = `<table class="screen-table"><tr><th>#</th><th>Close</th><th>Change</th><th>Conf</th></tr>${pred.predictions.map((p, i) => `<tr><td>${i + 1}</td><td style="font-family:var(--font-mono)">\u20B9${p.close}</td><td style="color:${p.change_pct >= 0 ? 'var(--profit)' : 'var(--loss)'};font-family:var(--font-mono)">${p.change_pct >= 0 ? '+' : ''}${p.change_pct}%</td><td style="font-family:var(--font-mono)">${p.confidence}%</td></tr>`).join('')}</table>`;

            $('#pred-accuracy-log').innerHTML = `<div style="font-size:11px;color:var(--text-secondary)">Mismatches logged: ${acc.total_mismatches || 0}<br>CSV retraining active: ${acc.total_mismatches > 5 ? 'Yes' : 'Learning...'}</div>`;
        } catch (e) { console.error('Prediction error:', e); }
    }
    $('#pred-run').onclick = () => loadPrediction();
    $('#pred-train').onclick = async () => {
        const sym = ($('#pred-symbol') || {}).value || 'RELIANCE.NS';
        $('#pred-model-info').innerHTML = '<div class="loading">Training on 1 year of data...</div>';
        try { const d = await J(`/api/predict/${sym}/train`, { method: 'POST', headers: AH() }); if (d.error) { $('#pred-model-info').innerHTML = `<div style="color:var(--accent-red)">${d.error}</div>`; return; } loadPrediction(); } catch (e) {}
    };
    $('#pred-auto').onclick = () => {
        if (autoPredInterval) { clearInterval(autoPredInterval); autoPredInterval = null; $('#pred-auto').textContent = 'Auto-Predict'; $('#pred-auto').style.background = ''; }
        else { autoPredInterval = setInterval(loadPrediction, 5000); $('#pred-auto').textContent = 'Stop'; $('#pred-auto').style.background = 'var(--accent-red)'; loadPrediction(); }
    };

    // ── Risk ──
    async function loadRisk() {
        const sym = ($('#risk-symbol') || {}).value || 'RELIANCE.NS';
        try {
            const [risk, hist] = await Promise.all([J(`/api/risk/${sym}`), J(`/api/stocks/${sym}/history?period=1mo`)]);
            if (risk.error) return;
            // Gauge
            const c = risk.risk_score >= 80 ? 'var(--accent-red)' : risk.risk_score >= 50 ? 'var(--accent-yellow)' : 'var(--accent-green)';
            $('#risk-gauge').innerHTML = `<div class="risk-gauge"><div class="score" style="color:${c}">${risk.risk_score}</div><div class="label" style="color:${c}">${risk.status.toUpperCase()}</div></div>`;
            // Alerts
            $('#risk-alerts').innerHTML = risk.risks.length === 0 ? '<div class="empty-state">No risks detected</div>' : risk.risks.map(r => `<div class="signal-card ${r.severity > 20 ? 'sell' : 'hold'}"><div style="font-weight:600;font-size:11px;text-transform:uppercase">${r.type.replace(/_/g, ' ')}</div><div style="font-size:10px;color:var(--text-secondary);margin-top:2px">${r.message}</div><div style="font-size:10px;color:var(--accent-blue);margin-top:2px">Action: ${r.action}</div></div>`).join('');
            // Radar
            if (risk.risks.length > 0) {
                const cats = risk.risks.map(r => r.type.replace(/_/g, ' ')); const sevs = risk.risks.map(r => r.severity);
                Plotly.newPlot('risk-chart', [{ type: 'scatterpolar', r: [...sevs, sevs[0]], theta: [...cats, cats[0]], fill: 'toself', fillcolor: 'rgba(239,68,68,0.2)', line: { color: '#ef4444' } }], { paper_bgcolor: '#0a0e17', plot_bgcolor: '#0a0e17', font: { color: '#94a3b8', family: 'JetBrains Mono', size: 10 }, polar: { bgcolor: '#0a0e17', radialaxis: { gridcolor: '#1a2332', range: [0, 30] } }, margin: { l: 60, r: 60, t: 30, b: 30 }, showlegend: false }, CHART_CFG);
            }
            // Price chart with risk zones
            if (!hist.error && hist.dates) {
                Plotly.newPlot('risk-price-chart', [candleTrace(hist, sym)], { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price' } }, CHART_CFG);
            }
            // Trend
            const trend = await J(`/api/risk/${sym}/trend`);
            $('#risk-trend').innerHTML = `<div style="font-size:11px;color:var(--text-secondary)">Trend: <strong style="color:${trend.trend === 'increasing' ? 'var(--accent-red)' : trend.trend === 'decreasing' ? 'var(--accent-green)' : 'var(--accent-yellow)'}">${trend.trend}</strong></div><div>Current: ${trend.current_score || 0} | Avg: ${trend.avg_recent || 0}</div>`;
        } catch (e) {}
    }
    $('#risk-run').onclick = () => loadRisk();
    $('#risk-auto').onclick = () => {
        if (autoRiskInterval) { clearInterval(autoRiskInterval); autoRiskInterval = null; $('#risk-auto').textContent = 'Live Monitor'; }
        else { autoRiskInterval = setInterval(loadRisk, 5000); $('#risk-auto').textContent = 'Stop'; $('#risk-auto').style.background = 'var(--accent-red)'; loadRisk(); }
    };

    // ── Screener ──
    $('#run-screen').onclick = async () => {
        const screen = $('#screen-preset').value;
        $('#screener-results').innerHTML = '<div class="loading">Scanning market...</div>';
        try {
            const d = await J('/api/screener/run', { method: 'POST', headers: AH(), body: JSON.stringify({ screen }) });
            if (d.results && d.results.length > 0) {
                $('#screener-results').innerHTML = `<table class="screen-table"><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Change</th><th></th></tr>${d.results.map(r => `<tr><td style="font-weight:600">${r.symbol.replace('.NS','')}</td><td style="color:var(--text-secondary)">${r.name || ''}</td><td style="font-family:var(--font-mono)">\u20B9${(r.price || 0).toFixed(2)}</td><td style="color:${(r.change_pct || 0) >= 0 ? 'var(--profit)' : 'var(--loss)'};font-family:var(--font-mono)">${(r.change_pct || 0).toFixed(2)}%</td><td><button class="btn-buy" onclick="window.__goStock('${r.symbol}')">View</button></td></tr>`).join('')}</table>`;
            } else { $('#screener-results').innerHTML = '<div class="empty-state">No results</div>'; }
        } catch (e) { $('#screener-results').innerHTML = `<div class="empty-state">${e.message}</div>`; }
    };

    // ── Portfolio ──
    async function loadPortfolio() {
        if (!token) { $('#holdings-panel').innerHTML = '<div class="empty-state">Login required</div>'; return; }
        try {
            const d = await J('/api/portfolio', { headers: AH() });
            if (!d.holdings || d.holdings.length === 0) { $('#holdings-panel').innerHTML = '<div class="empty-state">No holdings</div>'; return; }
            let totalInvested = 0, totalCurrent = 0;
            $('#holdings-panel').innerHTML = d.holdings.map(h => {
                const invested = h.quantity * h.avg_price; totalInvested += invested;
                return `<div class="stock-row"><span class="symbol">${h.symbol.replace('.NS','')}</span><span style="font-size:11px">x${h.quantity}</span><span style="font-size:11px">\u20B9${h.avg_price}</span><span style="font-size:11px;font-family:var(--font-mono)">\u20B9${invested.toLocaleString()}</span><button class="btn-danger" onclick="window.__removeHolding('${h.symbol}')">X</button></div>`;
            }).join('') + `<div style="padding:8px;text-align:right;border-top:1px solid var(--border);margin-top:8px;font-family:var(--font-mono)"><strong>Total Invested: \u20B9${totalInvested.toLocaleString()}</strong></div>`;
        } catch (e) { $('#holdings-panel').innerHTML = '<div class="empty-state">Error</div>'; }
    }
    $('#add-hold-btn').onclick = async () => {
        if (!token) return alert('Login required');
        const s = $('#hold-symbol').value.trim().toUpperCase(), q = parseInt($('#hold-qty').value), p = parseFloat($('#hold-price').value);
        if (!s || !q || !p) return alert('Fill all');
        await J('/api/portfolio', { method: 'POST', headers: AH(), body: JSON.stringify({ symbol: s, quantity: q, buy_price: p }) });
        $('#hold-symbol').value = ''; $('#hold-qty').value = ''; $('#hold-price').value = '';
        loadPortfolio();
    };
    window.__removeHolding = async (s) => { await J(`/api/portfolio/${s}`, { method: 'DELETE', headers: AH() }); loadPortfolio(); };

    // ── Heatmap ──
    async function loadHeatmap() {
        try {
            const d = await J('/api/stocks?sector=');
            if (!d.stocks) return;
            // Group by sector
            const sectors = {};
            d.stocks.forEach(s => { const sec = s.sector || 'Other'; if (!sectors[sec]) sectors[sec] = []; sectors[sec].push(s); });
            let html = '';
            Object.entries(sectors).forEach(([name, stocks]) => {
                html += `<div style="margin-bottom:16px"><h3 style="font-size:12px;color:var(--text-muted);margin-bottom:8px">${name} (${stocks.length})</h3><div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:6px">`;
                stocks.forEach(s => {
                    const hue = 120; // default green
                    html += `<div class="heatmap-cell" style="background:hsla(${hue},50%,30%,0.5)" onclick="window.__goStock('${s.symbol}')"><span class="sym">${s.symbol.replace('.NS','')}</span><span class="pct" style="color:var(--text-secondary)">--</span></div>`;
                });
                html += '</div></div>';
            });
            $('#sector-heatmap').innerHTML = html;
            // Try to load real prices for heatmap
            loadHeatmapPrices(d.stocks.slice(0, 30));
        } catch (e) {}
    }

    async function loadHeatmapPrices(stocks) {
        for (const s of stocks) {
            try {
                const d = await J(`/api/stocks/${s.symbol}`);
                if (d.live_price && d.change_pct !== undefined) {
                    const el = document.querySelector(`[onclick="__goStock('${s.symbol}')] .pct`);
                    if (el) {
                        const ch = d.change_pct;
                        el.textContent = `${ch >= 0 ? '+' : ''}${ch.toFixed(2)}%`;
                        el.style.color = ch >= 0 ? 'var(--profit)' : 'var(--loss)';
                        const cell = el.closest('.heatmap-cell');
                        if (cell) cell.style.background = ch >= 2 ? 'rgba(16,185,129,0.3)' : ch >= 0 ? 'rgba(16,185,129,0.15)' : ch >= -2 ? 'rgba(239,68,68,0.15)' : 'rgba(239,68,68,0.3)';
                    }
                }
            } catch (e) {}
        }
    }
    $('#heatmap-refresh').onclick = () => loadHeatmap();

    // ── Analysis ──
    async function runAnalysis(sym) {
        sym = sym || $('#analysis-symbol').value.trim().toUpperCase();
        if (!sym) return;
        $('#analysis-result').innerHTML = '<div class="loading">Analyzing ' + sym + '...</div>';
        try {
            const d = await J(`/api/stocks/${sym}/analyze`);
            if (d.error) { $('#analysis-result').innerHTML = `<div class="empty-state">${d.error}</div>`; return; }
            const r = d.rating || 0; const t = r >= 7 ? 'buy' : r <= 4 ? 'sell' : 'hold';
            $('#analysis-result').innerHTML = `<div class="signal-card ${t}" style="margin-bottom:12px"><div style="display:flex;justify-content:space-between;align-items:center"><h2 style="margin:0;font-size:18px">${sym}</h2><span class="rating-badge ${r >= 7 ? 'high' : r >= 5 ? 'mid' : 'low'}" style="font-size:16px;padding:4px 12px">${r}/10</span></div><div style="margin-top:4px;font-size:13px">${d.strategy || ''}</div></div><div style="display:grid;grid-template-columns:1fr 1fr;gap:12px"><div><h3 style="font-size:11px;color:var(--text-muted);margin-bottom:6px">PRICE LEVELS</h3><table style="width:100%;font-family:var(--font-mono);font-size:12px"><tr><td style="color:var(--text-secondary)">Entry</td><td style="text-align:right">\u20B9${d.entry_price || 'N/A'}</td></tr><tr><td style="color:var(--text-secondary)">Stop Loss</td><td style="text-align:right;color:var(--loss)">\u20B9${d.stop_loss || 'N/A'}</td></tr><tr><td style="color:var(--text-secondary)">Target 1</td><td style="text-align:right;color:var(--profit)">\u20B9${d.target_1 || 'N/A'}</td></tr><tr><td style="color:var(--text-secondary)">Target 2</td><td style="text-align:right;color:var(--profit)">\u20B9${d.target_2 || 'N/A'}</td></tr></table></div><div><h3 style="font-size:11px;color:var(--text-muted);margin-bottom:6px">REASONS</h3><ul style="list-style:none;padding:0">${(d.reasons || []).map(r => `<li style="padding:3px 0;font-size:11px;border-bottom:1px solid var(--border)">\u2022 ${r}</li>`).join('')}</ul></div></div><div style="margin-top:12px;font-size:10px;color:var(--text-muted)">Model: ${d.model_used || 'N/A'} | Confidence: ${d.confidence || 'N/A'} | ${d.analyzed_at || ''}</div>`;
            // Sentiment
            const sent = await J(`/api/stocks/${sym}/sentiment`);
            $('#ai-sentiment').innerHTML = `<div style="text-align:center;padding:12px"><div style="font-size:24px;font-weight:700;color:${sent.label === 'positive' ? 'var(--accent-green)' : sent.label === 'negative' ? 'var(--accent-red)' : 'var(--accent-yellow)'}">${sent.label || 'neutral'}</div><div style="font-size:11px;color:var(--text-secondary)">Score: ${sent.overall_score || 0} | Articles: ${sent.article_count || 0}</div></div>`;
            // Patterns
            const sig = await J(`/api/stocks/${sym}/signals`);
            if (sig && !sig.error) {
                const patterns = Object.entries(sig).filter(([k]) => k !== 'overall').map(([k, v]) => `<div style="display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid rgba(42,58,78,0.3);font-size:11px"><span>${k}</span><span style="color:${v.signal === 'BUY' ? 'var(--profit)' : v.signal === 'SELL' ? 'var(--loss)' : 'var(--text-muted)'};font-family:var(--font-mono)">${v.signal}</span></div>`).join('');
                $('#ai-patterns').innerHTML = patterns || '<div class="empty-state">No patterns</div>';
            }
        } catch (e) { $('#analysis-result').innerHTML = `<div class="empty-state">${e.message}</div>`; }
    }
    $('#run-analysis').onclick = () => runAnalysis();

    // ── Global stock selector ──
    window.__goStock = (sym) => {
        // Update all selectors
        ['dash-symbol', 'pred-symbol', 'risk-symbol', 'c1-symbol', 'c2-symbol', 'analysis-symbol'].forEach(id => {
            const el = $(`#${id}`); if (el) el.value = sym;
        });
        switchView('prediction');
        loadPrediction();
    };

    // ── Company Deep Dive ──
    async function loadCompany() {
        const sym = ($('#co-symbol') || {}).value || 'RELIANCE.NS';
        $('#co-header-info').innerHTML = '<div class="loading">Loading company data...</div>';
        try {
            const [overview, rs, shareholding, actions, similar] = await Promise.all([
                J(`/api/company/${sym}/overview`),
                J(`/api/company/${sym}/resistance-support`),
                J(`/api/company/${sym}/shareholding`),
                J(`/api/company/${sym}/corporate-actions`),
                J(`/api/company/${sym}/similar`),
            ]);
            // Header
            const m = overview.metrics || {};
            $('#co-header-info').innerHTML = `<span style="font-size:14px;font-weight:700">${m.name || sym}</span> <span style="color:var(--text-muted);font-size:11px">${m.sector || ''} | ${m.industry || ''}</span>`;
            // Key Metrics
            const metricFields = [
                ['Price', m.current_price ? '\u20B9' + m.current_price : '--'],
                ['Market Cap', m.market_cap_formatted || '--'],
                ['P/E', m.pe_ratio?.toFixed(1) || '--'],
                ['P/B', m.pb_ratio?.toFixed(1) || '--'],
                ['EV/EBITDA', m.ev_ebitda?.toFixed(1) || '--'],
                ['Beta', m.beta?.toFixed(2) || '--'],
                ['52W High', m.week_52_high ? '\u20B9' + m.week_52_high : '--'],
                ['52W Low', m.week_52_low ? '\u20B9' + m.week_52_low : '--'],
                ['Div Yield', m.dividend_yield ? (m.dividend_yield * 100).toFixed(2) + '%' : '--'],
                ['Volume', m.volume?.toLocaleString() || '--'],
                ['Avg Volume', m.avg_volume?.toLocaleString() || '--'],
                ['Employees', m.employees?.toLocaleString() || '--'],
            ];
            $('#co-metrics').innerHTML = `<div class="metric-grid">${metricFields.map(([k, v]) => `<div class="metric-row"><span class="metric-label">${k}</span><span class="metric-value">${v}</span></div>`).join('')}</div>`;
            // Fundamentals
            const fund = overview.fundamentals || {};
            const fundFields = [
                ['Revenue', fund.revenue_formatted || '--'],
                ['Rev Growth', fund.revenue_growth ? (fund.revenue_growth * 100).toFixed(1) + '%' : '--'],
                ['Net Income', fund.net_income_formatted || '--'],
                ['Profit Margin', fund.profit_margin ? (fund.profit_margin * 100).toFixed(1) + '%' : '--'],
                ['Op Margin', fund.operating_margin ? (fund.operating_margin * 100).toFixed(1) + '%' : '--'],
                ['EPS', fund.eps?.toFixed(2) || '--'],
                ['Forward EPS', fund.forward_eps?.toFixed(2) || '--'],
                ['ROE', fund.roe ? (fund.roe * 100).toFixed(1) + '%' : '--'],
                ['D/E', fund.debt_to_equity?.toFixed(1) || '--'],
                ['FCF', fund.fcf_formatted || '--'],
                ['Total Cash', fund.total_cash ? '\u20B9' + (fund.total_cash / 1e7).toFixed(0) + ' Cr' : '--'],
                ['Total Debt', fund.total_debt ? '\u20B9' + (fund.total_debt / 1e7).toFixed(0) + ' Cr' : '--'],
            ];
            $('#co-fundamentals').innerHTML = `<div class="metric-grid">${fundFields.map(([k, v]) => `<div class="metric-row"><span class="metric-label">${k}</span><span class="metric-value">${v}</span></div>`).join('')}</div>`;
            // Summary
            const s = overview.summary || {};
            $('#co-summary').innerHTML = `<p style="margin-bottom:8px">${s.business_summary || 'No summary'}</p><div style="font-size:11px;color:var(--text-muted)">Sector: ${s.sector || '--'} | Industry: ${s.industry || '--'} | Exchange: ${s.exchange || '--'}</div>`;
            // Resistance & Support
            if (!rs.error) {
                let rsHtml = `<div class="rs-grid"><div class="rs-section"><h4 style="color:var(--accent-red);font-size:11px">RESISTANCE</h4>`;
                (rs.resistance || []).forEach(r => { rsHtml += `<div class="rs-level rs-resistance">\u20B9${r}</div>`; });
                rsHtml += `</div><div class="rs-section"><h4 style="color:var(--accent-green);font-size:11px">SUPPORT</h4>`;
                (rs.support || []).forEach(s => { rsHtml += `<div class="rs-level rs-support">\u20B9${s}</div>`; });
                rsHtml += `</div></div>`;
                if (rs.pivot) {
                    rsHtml += `<div style="margin-top:12px;font-size:10px;color:var(--text-muted)">Pivot: `;
                    ['S3', 'S2', 'S1', 'Pivot', 'R1', 'R2', 'R3'].forEach(k => {
                        rsHtml += `<span style="margin-right:8px"><strong>${k}:</strong> \u20B9${rs.pivot[k]}</span>`;
                    });
                    rsHtml += '</div>';
                }
                if (rs.fibonacci) {
                    rsHtml += `<div style="margin-top:8px;font-size:10px;color:var(--text-muted)">Fibonacci: `;
                    Object.entries(rs.fibonacci).forEach(([k, v]) => {
                        rsHtml += `<span style="margin-right:6px">${k.replace('fib_', '')}: \u20B9${v}</span>`;
                    });
                    rsHtml += '</div>';
                }
                $('#co-rs').innerHTML = rsHtml;
            } else { $('#co-rs').innerHTML = '<div class="empty-state">No data</div>'; }
            // Shareholding (Plotly bar chart)
            if (shareholding && !shareholding.error) {
                const cats = ['Promoters', 'FII', 'DII', 'Retail'];
                const vals = [shareholding.promoters || 0, shareholding.fii || 0, shareholding.dii || 0, shareholding.retail || 0];
                const colors = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6'];
                Plotly.newPlot('co-shareholding', [{
                    x: cats, y: vals, type: 'bar', marker: { color: colors },
                    text: vals.map(v => v + '%'), textposition: 'auto',
                }], { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: '%', range: [0, 100] }, margin: { l: 40, r: 15, t: 10, b: 30 } }, CHART_CFG);
            } else { $('#co-shareholding').innerHTML = '<div class="empty-state">No data</div>'; }
            // Corporate Actions
            if (actions.actions && actions.actions.length > 0) {
                $('#co-actions').innerHTML = actions.actions.map(a => {
                    const icon = a.type === 'Dividend' ? '\u25B2' : '\u25C6';
                    const color = a.type === 'Dividend' ? 'var(--accent-green)' : 'var(--accent-blue)';
                    return `<div class="stock-row" style="cursor:default"><div><span style="color:${color}">${icon}</span> <strong>${a.type}</strong></div><div style="font-size:10px;color:var(--text-secondary)">${a.value} | ${a.date}</div></div>`;
                }).join('');
            } else { $('#co-actions').innerHTML = '<div class="empty-state">No recent actions</div>'; }
            // Similar Stocks
            if (similar.similar && similar.similar.length > 0) {
                $('#co-similar').innerHTML = `<table class="screen-table"><tr><th>Symbol</th><th>Name</th><th>Price</th><th>P/E</th><th>MCap</th><th>Match</th></tr>${similar.similar.map(s => `<tr><td style="font-weight:600">${s.symbol.replace('.NS','')}</td><td style="color:var(--text-secondary)">${s.name || ''}</td><td style="font-family:var(--font-mono)">\u20B9${s.price}</td><td>${s.pe_ratio?.toFixed(1) || '--'}</td><td>${s.market_cap}</td><td style="color:var(--accent-cyan)">${s.similarity}%</td></tr>`).join('')}</table>`;
            } else { $('#co-similar').innerHTML = '<div class="empty-state">No similar stocks found</div>'; }
        } catch (e) { console.error('Company error:', e); $('#co-header-info').innerHTML = '<div style="color:var(--accent-red)">Error loading data</div>'; }
    }
    $('#co-load').onclick = () => loadCompany();

    // ── Calculators ──
    $('#calc-run').onclick = async () => {
        const broker = $('#calc-broker').value, segment = $('#calc-segment').value;
        const side = $('#calc-side').value, price = parseFloat($('#calc-price').value);
        const qty = parseInt($('#calc-qty').value);
        if (!price || !qty) return alert('Enter price and quantity');
        const d = await J('/api/calculator/brokerage', { method: 'POST', headers: AH(), body: JSON.stringify({ broker, segment, side, price, quantity: qty }) });
        if (d.error) { $('#calc-brokerage-result').innerHTML = `<div style="color:var(--accent-red)">${d.error}</div>`; return; }
        $('#calc-brokerage-result').innerHTML = `<div class="metric-grid"><div class="metric-row"><span class="metric-label">Trade Value</span><span class="metric-value">\u20B9${d.trade_value.toLocaleString()}</span></div><div class="metric-row"><span class="metric-label">Brokerage</span><span class="metric-value">\u20B9${d.brokerage}</span></div><div class="metric-row"><span class="metric-label">STT</span><span class="metric-value">\u20B9${d.stt}</span></div><div class="metric-row"><span class="metric-label">Txn Charges</span><span class="metric-value">\u20B9${d.transaction_charges}</span></div><div class="metric-row"><span class="metric-label">SEBI</span><span class="metric-value">\u20B9${d.sebi_charges}</span></div><div class="metric-row"><span class="metric-label">GST</span><span class="metric-value">\u20B9${d.gst}</span></div><div class="metric-row"><span class="metric-label">Stamp</span><span class="metric-value">\u20B9${d.stamp_duty}</span></div></div><div style="margin-top:8px;padding:8px;background:var(--bg-primary);border-radius:3px;text-align:center"><strong style="color:var(--accent-red);font-size:18px">\u20B9${d.total_charges}</strong><div style="font-size:11px;color:var(--text-secondary)">Total Charges (${d.charge_pct}%)</div><div style="font-size:12px;margin-top:4px">Net: <strong>\u20B9${d.net_amount.toLocaleString()}</strong></div></div>`;
    };
    $('#calc-margin-run').onclick = async () => {
        const segment = $('#calc-margin-segment').value, product = $('#calc-margin-product').value;
        const price = parseFloat($('#calc-margin-price').value), qty = parseInt($('#calc-margin-qty').value);
        if (!price || !qty) return alert('Enter price and quantity');
        const d = await J('/api/calculator/margin', { method: 'POST', headers: AH(), body: JSON.stringify({ price, quantity: qty, segment, product }) });
        if (d.error) { $('#calc-margin-result').innerHTML = `<div style="color:var(--accent-red)">${d.error}</div>`; return; }
        $('#calc-margin-result').innerHTML = `<div class="metric-grid"><div class="metric-row"><span class="metric-label">Trade Value</span><span class="metric-value">\u20B9${d.trade_value.toLocaleString()}</span></div><div class="metric-row"><span class="metric-label">Required Margin</span><span class="metric-value" style="color:var(--accent-yellow);font-size:16px">\u20B9${d.required_margin.toLocaleString()}</span></div><div class="metric-row"><span class="metric-label">Leverage</span><span class="metric-value">${d.leverage}</span></div></div><div style="margin-top:8px;font-size:11px;color:var(--text-secondary)">${d.description}</div>`;
    };

    // ── Markets (Multi-section) ──
    async function loadMarketSection(section) {
        $$('.mkt-tab').forEach(b => { b.classList.toggle('active', b.dataset.mkt === section); });
        $('#markets-content').innerHTML = '<div class="loading">Loading...</div>';
        try {
            let html = '';
            if (section === 'fno') {
                const d = await J('/api/sections/fno');
                html = `<div style="margin-bottom:12px;font-size:11px"><strong>F&O Indices:</strong> `;
                (d.indices || []).forEach(i => { const c = i.change_pct >= 0 ? 'var(--profit)' : 'var(--loss)'; html += `<span style="margin-right:12px">${i.name}: <strong style="color:${c}">${i.ltp?.toLocaleString()}</strong> <span style="color:${c}">${i.change_pct}%</span></span>`; });
                html += `</div><div style="margin-bottom:12px;font-size:11px">PCR: <strong>${d.put_call_ratio}</strong></div>`;
                html += `<div class="grid-2"><div><h3 style="font-size:11px;color:var(--text-muted);margin-bottom:6px">TOP GAINERS (F&O)</h3><table class="screen-table"><tr><th>Symbol</th><th>LTP</th><th>Chg%</th><th>OI Chg</th></tr>`;
                (d.top_gainers || []).forEach(s => { html += `<tr><td style="font-weight:600">${s.symbol}</td><td style="font-family:var(--font-mono)">\u20B9${s.ltp}</td><td style="color:var(--profit)">${s.change_pct}%</td><td>${s.oi_change?.toLocaleString()}</td></tr>`; });
                html += `</table></div><div><h3 style="font-size:11px;color:var(--text-muted);margin-bottom:6px">TOP LOSERS (F&O)</h3><table class="screen-table"><tr><th>Symbol</th><th>LTP</th><th>Chg%</th><th>OI Chg</th></tr>`;
                (d.top_losers || []).forEach(s => { html += `<tr><td style="font-weight:600">${s.symbol}</td><td style="font-family:var(--font-mono)">\u20B9${s.ltp}</td><td style="color:var(--loss)">${s.change_pct}%</td><td>${s.oi_change?.toLocaleString()}</td></tr>`; });
                html += '</table></div></div>';
            } else if (section === 'commodities') {
                const d = await J('/api/sections/commodities');
                html = '<table class="screen-table"><tr><th>Commodity</th><th>Price</th><th>Change%</th><th>High</th><th>Low</th><th>Exchange</th></tr>';
                (d.commodities || []).forEach(c => { const clr = c.change_pct >= 0 ? 'var(--profit)' : 'var(--loss)'; html += `<tr><td style="font-weight:600">${c.name}</td><td style="font-family:var(--font-mono)">\u20B9${c.price.toLocaleString()}/${c.unit}</td><td style="color:${clr}">${c.change_pct}%</td><td>\u20B9${c.high.toLocaleString()}</td><td>\u20B9${c.low.toLocaleString()}</td><td>${c.exchange}</td></tr>`; });
                html += '</table>';
            } else if (section === 'ipos') {
                const d = await J('/api/sections/ipos');
                html = '<table class="screen-table"><tr><th>Name</th><th>Type</th><th>Price Band</th><th>Lot</th><th>Open</th><th>Close</th><th>Size</th><th>Status</th></tr>';
                (d.ipos || []).forEach(i => { html += `<tr><td style="font-weight:600">${i.name}</td><td>${i.type}</td><td style="font-family:var(--font-mono)">${i.price_band}</td><td>${i.lot_size}</td><td>${i.open_date}</td><td>${i.close_date}</td><td>${i.size}</td><td style="color:var(--accent-cyan)">${i.status}</td></tr>`; });
                html += '</table>';
            } else if (section === 'mutual-funds') {
                const d = await J('/api/sections/mutual-funds');
                html = '<table class="screen-table"><tr><th>Name</th><th>Category</th><th>NAV</th><th>1Y</th><th>3Y</th><th>5Y</th><th>Risk</th><th>AUM</th></tr>';
                (d.funds || []).forEach(f => { const c1y = f.returns_1y >= 20 ? 'var(--profit)' : 'var(--accent-yellow)'; html += `<tr><td style="font-weight:600">${f.name}</td><td>${f.category}</td><td style="font-family:var(--font-mono)">₹${f.nav}</td><td style="color:${c1y}">${f.returns_1y}%</td><td>${f.returns_3y}%</td><td>${f.returns_5y}%</td><td style="color:${f.risk === 'Low' ? 'var(--accent-green)' : f.risk === 'Very High' ? 'var(--accent-red)' : 'var(--accent-yellow)'}">${f.risk}</td><td>${f.aum}</td></tr>`; });
                html += '</table>';
            } else if (section === 'bonds') {
                const d = await J('/api/sections/bonds');
                html = '<table class="screen-table"><tr><th>Name</th><th>Type</th><th>Coupon</th><th>Yield</th><th>Maturity</th><th>Rating</th><th>Min Invest</th></tr>';
                (d.bonds || []).forEach(b => { html += `<tr><td style="font-weight:600">${b.name}</td><td>${b.type}</td><td style="color:var(--accent-green)">${b.coupon}</td><td>${b.yield}</td><td>${b.maturity}</td><td style="color:var(--accent-cyan)">${b.rating}</td><td>${b.min_invest}</td></tr>`; });
                html += '</table>';
            } else if (section === 'corporate-fds') {
                const d = await J('/api/sections/corporate-fds');
                html = '<table class="screen-table"><tr><th>Issuer</th><th>Rating</th><th>Tenure</th><th>Rate</th><th>Min Invest</th><th>Type</th></tr>';
                (d.fds || []).forEach(f => { html += `<tr><td style="font-weight:600">${f.issuer}</td><td style="color:var(--accent-cyan)">${f.rating}</td><td>${f.tenure}</td><td style="color:var(--accent-green)">${f.rate}</td><td>${f.min_invest}</td><td>${f.type}</td></tr>`; });
                html += '</table>';
            } else if (section === 'insurance') {
                const d = await J('/api/sections/insurance');
                html = '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">';
                (d.products || []).forEach(p => { html += `<div class="signal-card hold"><strong>${p.category}</strong><div style="font-size:11px;color:var(--text-secondary);margin-top:4px">Providers: ${p.providers.join(', ')}</div><div style="font-size:11px;margin-top:2px">Premium: ${p.starting_premium} | Coverage: ${p.coverage}</div><div style="font-size:10px;color:var(--text-muted);margin-top:2px">${p.best_for}</div></div>`; });
                html += '</div>';
            } else if (section === 'pms') {
                const d = await J('/api/sections/pms');
                html = '<table class="screen-table"><tr><th>Manager</th><th>Strategy</th><th>Min Invest</th><th>1Y Return</th><th>AUM</th><th>Risk</th></tr>';
                (d.products || []).forEach(p => { html += `<tr><td style="font-weight:600">${p.manager}</td><td>${p.strategy}</td><td>${p.min_invest}</td><td style="color:var(--profit)">${p.returns_1y}%</td><td>${p.aum}</td><td style="color:var(--accent-yellow)">${p.risk}</td></tr>`; });
                html += '</table>';
            }
            $('#markets-content').innerHTML = html || '<div class="empty-state">No data</div>';
        } catch (e) { $('#markets-content').innerHTML = '<div class="empty-state">Error loading data</div>'; }
    }
    $$('.mkt-tab').forEach(b => b.addEventListener('click', () => loadMarketSection(b.dataset.mkt)));

    // ── News ──
    async function loadNews() {
        const cat = ($('#news-category') || {}).value || 'all';
        try {
            const d = await J(`/api/news?category=${cat}&limit=30`);
            if (d.news && d.news.length > 0) {
                const impactIcon = { positive: '\u25B2', negative: '\u25BC', neutral: '\u25CF' };
                const impactColor = { positive: 'var(--profit)', negative: 'var(--loss)', neutral: 'var(--text-muted)' };
                $('#news-feed').innerHTML = d.news.map(n => `<div class="stock-row" style="cursor:default;align-items:flex-start;padding:8px"><div style="flex:1"><div style="display:flex;align-items:center;gap:6px"><span style="color:${impactColor[n.impact]};font-size:12px">${impactIcon[n.impact]}</span><strong style="font-size:12px">${n.headline}</strong></div><div style="font-size:10px;color:var(--text-muted);margin-top:4px">${n.source} | ${n.time_ago} | <span style="color:var(--accent-blue)">${n.category}</span></div></div></div>`).join('');
            } else { $('#news-feed').innerHTML = '<div class="empty-state">No news</div>'; }
        } catch (e) { $('#news-feed').innerHTML = '<div class="empty-state">Error loading news</div>'; }
    }
    $('#news-load').onclick = () => loadNews();

    // ── Signals View (AI Assistant + Regime + Confluence + Alerts + Correlation + Volume) ──
    async function loadSignals() {
        const sym = ($('#sig-symbol') || {}).value || 'RELIANCE.NS';
        $('#sig-assistant').innerHTML = '<div class="loading">Analyzing...</div>';
        $('#sig-regime').innerHTML = '<div class="loading">Detecting regime...</div>';
        $('#sig-confluence').innerHTML = '<div class="loading">Checking timeframes...</div>';
        $('#sig-alerts').innerHTML = '<div class="loading">Scanning alerts...</div>';
        try {
            const [assistant, regime, confluence, alerts, correlation, volume] = await Promise.all([
                J(`/api/assistant/${sym}`),
                J(`/api/regime/${sym}`),
                J(`/api/confluence/${sym}`),
                J(`/api/smart-alerts/${sym}`),
                J('/api/correlation'),
                J(`/api/volume/${sym}`),
            ]);

            // AI Trade Assistant
            if (!assistant.error) {
                const sc = assistant.overall_signal === 'BUY' ? 'var(--profit)' : assistant.overall_signal === 'SELL' ? 'var(--loss)' : 'var(--accent-yellow)';
                let html = `<div style="text-align:center;padding:12px;background:var(--bg-primary);border-radius:4px;margin-bottom:12px"><div style="font-size:28px;font-weight:700;color:${sc}">${assistant.overall_signal}</div><div style="font-size:12px;color:var(--text-secondary)">Confidence: ${assistant.confidence}%</div></div>`;
                html += `<div style="font-size:12px;margin-bottom:12px;padding:8px;background:var(--bg-primary);border-radius:4px;line-height:1.5">${assistant.summary}</div>`;
                html += `<div class="metric-grid"><div class="metric-row"><span class="metric-label">Price</span><span class="metric-value">\u20B9${assistant.current_price}</span></div><div class="metric-row"><span class="metric-label">RSI</span><span class="metric-value">${assistant.rsi}</span></div><div class="metric-row"><span class="metric-label">Support</span><span class="metric-value" style="color:var(--accent-green)">\u20B9${assistant.support}</span></div><div class="metric-row"><span class="metric-label">Resistance</span><span class="metric-value" style="color:var(--accent-red)">\u20B9${assistant.resistance}</span></div><div class="metric-row"><span class="metric-label">Stop Loss</span><span class="metric-value">\u20B9${assistant.stop_loss}</span></div><div class="metric-row"><span class="metric-label">Target 1</span><span class="metric-value">\u20B9${assistant.target_1}</span></div></div>`;
                if (assistant.insights) {
                    html += '<div style="margin-top:12px">';
                    assistant.insights.forEach(i => {
                        const ic = i.importance === 'high' ? 'var(--accent-red)' : i.importance === 'medium' ? 'var(--accent-yellow)' : 'var(--text-muted)';
                        html += `<div style="padding:6px 8px;border-left:3px solid ${ic};margin-bottom:6px;background:var(--bg-primary);border-radius:0 3px 3px 0;font-size:11px"><strong>${i.category}:</strong> ${i.text}</div>`;
                    });
                    html += '</div>';
                }
                $('#sig-assistant').innerHTML = html;
            } else { $('#sig-assistant').innerHTML = `<div class="empty-state">${assistant.error}</div>`; }

            // Market Regime
            if (!regime.error) {
                const rc = regime.regime === 'BULL' ? 'var(--profit)' : regime.regime === 'BEAR' ? 'var(--loss)' : 'var(--accent-yellow)';
                let html = `<div style="text-align:center;padding:16px;background:var(--bg-primary);border-radius:4px;margin-bottom:12px"><div style="font-size:24px;font-weight:700;color:${rc}">${regime.regime}</div><div style="font-size:12px;color:var(--text-secondary)">${regime.description}</div><div style="font-size:11px;color:var(--text-muted)">Confidence: ${regime.confidence}% | Trend: ${regime.trend_strength}</div></div>`;
                html += `<div class="metric-grid"><div class="metric-row"><span class="metric-label">Volatility</span><span class="metric-value" style="color:${regime.volatility_regime === 'HIGH' ? 'var(--accent-red)' : 'var(--accent-green)'}">${regime.volatility_regime}</span></div><div class="metric-row"><span class="metric-label">Price Position</span><span class="metric-value">${regime.price_position}%</span></div></div>`;
                if (regime.strategies) {
                    html += '<div style="margin-top:12px"><h4 style="font-size:11px;color:var(--text-muted);margin-bottom:6px">SUGGESTED STRATEGIES</h4>';
                    regime.strategies.forEach(s => {
                        html += `<div style="padding:6px 8px;border-left:3px solid var(--accent-blue);margin-bottom:6px;background:var(--bg-primary);border-radius:0 3px 3px 0;font-size:11px"><strong>${s.name}</strong><div style="color:var(--text-secondary);margin-top:2px">${s.action}</div><div style="color:var(--text-muted);margin-top:1px;font-size:10px">Risk: ${s.risk}</div></div>`;
                    });
                    html += '</div>';
                }
                $('#sig-regime').innerHTML = html;
            } else { $('#sig-regime').innerHTML = `<div class="empty-state">${regime.error}</div>`; }

            // Multi-Timeframe Confluence
            if (!confluence.error) {
                const cc = confluence.confluence.includes('BUY') ? 'var(--profit)' : confluence.confluence.includes('SELL') ? 'var(--loss)' : 'var(--accent-yellow)';
                let html = `<div style="text-align:center;padding:12px;background:var(--bg-primary);border-radius:4px;margin-bottom:12px"><div style="font-size:20px;font-weight:700;color:${cc}">${confluence.confluence}</div><div style="font-size:11px;color:var(--text-secondary)">Score: ${confluence.score}% | Agreement: ${confluence.agreement}%</div></div>`;
                html += `<div style="font-size:11px;margin-bottom:8px;padding:6px;background:var(--bg-primary);border-radius:4px">${confluence.summary}</div>`;
                if (confluence.timeframes) {
                    html += '<table class="screen-table"><tr><th>TF</th><th>Signal</th><th>RSI</th><th>MACD</th><th>Trend</th></tr>';
                    Object.entries(confluence.timeframes).forEach(([tf, s]) => {
                        const sigColor = s.signal === 'BUY' ? 'var(--profit)' : s.signal === 'SELL' ? 'var(--loss)' : 'var(--text-muted)';
                        html += `<tr><td><strong>${tf}</strong></td><td style="color:${sigColor};font-weight:600">${s.signal}</td><td>${s.rsi}</td><td>${s.macd}</td><td>${s.trend}</td></tr>`;
                    });
                    html += '</table>';
                }
                $('#sig-confluence').innerHTML = html;
            } else { $('#sig-confluence').innerHTML = `<div class="empty-state">${confluence.error}</div>`; }

            // Smart Alerts
            if (!alerts.error) {
                const tc = alerts.overall_threat === 'HIGH' ? 'var(--accent-red)' : alerts.overall_threat === 'MEDIUM' ? 'var(--accent-yellow)' : 'var(--accent-green)';
                let html = `<div style="padding:8px;background:var(--bg-primary);border-radius:4px;margin-bottom:8px;text-align:center"><span style="font-size:11px;color:var(--text-muted)">THREAT LEVEL:</span> <strong style="color:${tc}">${alerts.overall_threat}</strong> <span style="font-size:11px;color:var(--text-muted)">(${alerts.total_alerts} alerts)</span></div>`;
                if (alerts.alerts && alerts.alerts.length > 0) {
                    alerts.alerts.forEach(a => {
                        const ac = a.severity === 'HIGH' ? 'var(--accent-red)' : 'var(--accent-yellow)';
                        html += `<div style="padding:8px;border-left:3px solid ${ac};margin-bottom:6px;background:var(--bg-primary);border-radius:0 3px 3px 0"><div style="font-weight:600;font-size:11px;color:${ac}">${a.title}</div><div style="font-size:10px;color:var(--text-secondary);margin-top:2px">${a.message}</div><div style="font-size:10px;color:var(--accent-blue);margin-top:2px">Action: ${a.action}</div></div>`;
                    });
                } else { html += '<div class="empty-state">No alerts - all clear</div>'; }
                $('#sig-alerts').innerHTML = html;
            } else { $('#sig-alerts').innerHTML = `<div class="empty-state">${alerts.error}</div>`; }

            // Correlation Matrix (Plotly heatmap)
            if (correlation && correlation.matrix && correlation.symbols) {
                Plotly.newPlot('sig-correlation', [{
                    z: correlation.matrix, x: correlation.symbols, y: correlation.symbols,
                    type: 'heatmap', colorscale: [[0, '#ef4444'], [0.5, '#1a2332'], [1, '#10b981']],
                    zmin: -1, zmax: 1,
                    text: correlation.matrix.map(row => row.map(v => v.toFixed(2))),
                    texttemplate: '%{text}', textfont: { size: 10, color: '#e2e8f0' },
                }], { ...CHART_LAYOUT, margin: { l: 60, r: 15, t: 10, b: 60 }, yaxis: { ...CHART_LAYOUT.yaxis, autorange: 'reversed' } }, CHART_CFG);
            }

            // Volume Profile + VWAP
            if (!volume.error && volume.profile) {
                const prices = volume.profile.map(p => p.price);
                const vols = volume.profile.map(p => p.volume);
                const colors = prices.map(p => p > volume.vwap ? 'rgba(16,185,129,0.4)' : 'rgba(239,68,68,0.4)');
                Plotly.newPlot('sig-volume-chart', [
                    { y: prices, x: vols, type: 'bar', orientation: 'h', marker: { color: colors } },
                ], { ...CHART_LAYOUT, margin: { l: 60, r: 15, t: 5, b: 20 }, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price' }, shapes: [{ type: 'line', x0: 0, x1: Math.max(...vols) * 1.1, y0: volume.poc, y1: volume.poc, line: { color: '#f59e0b', width: 2, dash: 'dash' } }], annotations: [{ x: Math.max(...vols) * 0.9, y: volume.poc, text: 'POC', showarrow: false, font: { color: '#f59e0b', size: 10 } }] }, CHART_CFG);
                $('#sig-volume-info').innerHTML = `<div class="metric-grid"><div class="metric-row"><span class="metric-label">VWAP</span><span class="metric-value">\u20B9${volume.vwap}</span></div><div class="metric-row"><span class="metric-label">vs VWAP</span><span class="metric-value" style="color:${volume.price_vs_vwap >= 0 ? 'var(--profit)' : 'var(--loss)'}">${volume.price_vs_vwap}%</span></div><div class="metric-row"><span class="metric-label">POC</span><span class="metric-value">\u20B9${volume.poc}</span></div><div class="metric-row"><span class="metric-label">Value Area</span><span class="metric-value">\u20B9${volume.value_area_low}-\u20B9${volume.value_area_high}</span></div><div class="metric-row"><span class="metric-label">Vol Trend</span><span class="metric-value">${volume.vol_trend_label}</span></div></div>`;
            }
        } catch (e) { console.error('Signals error:', e); }
    }
    $('#sig-load').onclick = () => loadSignals();

    // ── Options Strategy Builder ──
    async function loadOptions() {
        const strategy = $('#opt-strategy').value;
        const symbol = ($('#opt-symbol').value || 'RELIANCE.NS').toUpperCase();
        const expiry = parseInt($('#opt-expiry').value) || 30;
        const contracts = parseInt($('#opt-contracts').value) || 1;
        $('#opt-result').innerHTML = '<div class="loading">Building strategy...</div>';
        try {
            const [result, chain] = await Promise.all([
                J('/api/options/build', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ strategy, symbol, expiry_days: expiry, contracts }) }),
                J(`/api/options/chain/${symbol}`),
            ]);
            if (result.error) { $('#opt-result').innerHTML = `<div class="empty-state">${result.error}</div>`; return; }
            const mc = result.max_profit === 'Unlimited' || result.max_profit === 'Variable' ? 'var(--profit)' : 'var(--text-primary)';
            const mlc = typeof result.max_loss === 'number' && result.max_loss < 0 ? 'var(--loss)' : 'var(--text-primary)';
            let html = `<div style="padding:8px;background:var(--bg-primary);border-radius:4px;margin-bottom:8px"><strong style="font-size:14px">${result.name}</strong> <span style="color:var(--text-muted);font-size:11px">${result.category}</span></div>`;
            html += `<div style="font-size:11px;color:var(--text-secondary);margin-bottom:8px">${result.description}</div>`;
            html += `<div class="metric-grid">`;
            html += `<div class="metric-row"><span class="metric-label">Spot</span><span class="metric-value">₹${result.spot}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Max Profit</span><span class="metric-value" style="color:${mc}">${typeof result.max_profit === 'number' ? '₹' + result.max_profit.toLocaleString() : result.max_profit}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Max Loss</span><span class="metric-value" style="color:${mlc}">${typeof result.max_loss === 'number' ? '₹' + result.max_loss.toLocaleString() : result.max_loss}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Risk:Reward</span><span class="metric-value">${result.risk_reward}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Breakeven</span><span class="metric-value">${result.breakeven.map(b => '₹' + b).join(', ')}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">IV</span><span class="metric-value">${result.iv}%</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Qty</span><span class="metric-value">${result.quantity}</span></div>`;
            html += `<div class="metric-row"><span class="metric-label">Strikes</span><span class="metric-value">${result.strikes_used.join(', ')}</span></div>`;
            html += `</div>`;
            if (result.greeks) {
                html += `<div style="margin-top:8px;font-size:11px"><strong>Greeks (ATM):</strong> `;
                html += `Delta: ${result.greeks.delta} | Gamma: ${result.greeks.gamma} | Theta: ${result.greeks.theta} | Vega: ${result.greeks.vega}`;
                html += `</div>`;
            }
            html += `<div style="margin-top:8px;padding:6px;background:var(--bg-primary);border-radius:4px;font-size:11px;color:var(--accent-blue)">💡 ${result.recommendation}</div>`;
            if (result.best_for) html += `<div style="margin-top:4px;font-size:11px;color:var(--text-muted)">Best for: ${result.best_for}</div>`;
            $('#opt-result').innerHTML = html;

            // P&L chart
            if (result.pnl_diagram) {
                const prices = result.pnl_diagram.map(p => p.price);
                const pnls = result.pnl_diagram.map(p => p.pnl);
                const colors = pnls.map(v => v >= 0 ? 'rgba(16,185,129,0.7)' : 'rgba(239,68,68,0.7)');
                Plotly.newPlot('opt-pnl-chart', [
                    { x: prices, y: pnls, type: 'bar', marker: { color: colors } },
                ], { ...CHART_LAYOUT, margin: { l: 50, r: 15, t: 5, b: 30 }, xaxis: { ...CHART_LAYOUT.xaxis, title: 'Stock Price' }, yaxis: { ...CHART_LAYOUT.yaxis, title: 'P&L per share' }, shapes: [{ type: 'line', x0: prices[0], x1: prices[prices.length-1], y0: 0, y1: 0, line: { color: '#64748b', width: 1, dash: 'dash' } }] }, CHART_CFG);
            }

            // Option chain
            if (chain.calls && chain.puts) {
                let ct = `<div style="font-size:11px;color:var(--text-muted);margin-bottom:4px">Spot: ₹${chain.spot} | P/C Ratio: ${chain.put_call_ratio} | IV: ${chain.iv}%</div>`;
                ct += '<table class="screen-table"><tr><th colspan="5" style="color:var(--profit)">CALLS</th><th>Strike</th><th colspan="5" style="color:var(--loss)">PUTS</th></tr>';
                ct += '<tr><th>Premium</th><th>Delta</th><th>Theta</th><th>IV</th><th>TV</th><th></th><th>Premium</th><th>Delta</th><th>Theta</th><th>IV</th><th>TV</th></tr>';
                for (let i = 0; i < chain.calls.length; i++) {
                    const c = chain.calls[i], p = chain.puts[i];
                    const isATM = c.strike === Math.round(chain.spot / 5) * 5;
                    const bg = isATM ? 'background:var(--bg-tertiary)' : '';
                    ct += `<tr style="${bg}"><td>${c.premium}</td><td>${c.delta}</td><td style="color:var(--loss)">${c.theta}</td><td>${c.iv}%</td><td>${c.time_value}</td>`;
                    ct += `<td style="font-weight:700">${c.strike}</td>`;
                    ct += `<td>${p.premium}</td><td>${p.delta}</td><td style="color:var(--loss)">${p.theta}</td><td>${p.iv}%</td><td>${p.time_value}</td></tr>`;
                }
                ct += '</table>';
                $('#opt-chain').innerHTML = ct;
            }
        } catch (e) { console.error('Options error:', e); $('#opt-result').innerHTML = '<div class="empty-state">Error building strategy</div>'; }
    }
    $('#opt-build').onclick = () => loadOptions();

    // ── Earnings Calendar ──
    async function loadEarnings() {
        const symbol = ($('#earn-symbol').value || 'RELIANCE.NS').toUpperCase();
        $('#earn-calendar').innerHTML = '<div class="loading">Loading earnings...</div>';
        try {
            const [upcoming, detail, heatmap] = await Promise.all([
                J('/api/earnings?days=60'),
                J(`/api/earnings/${symbol}`),
                J('/api/earnings/heatmap'),
            ]);
            // Upcoming list
            if (upcoming.earnings && upcoming.earnings.length > 0) {
                let html = '<table class="screen-table"><tr><th>Symbol</th><th>Date</th><th>Days</th><th>Sector</th><th>Exp Move</th><th>Quarter</th></tr>';
                upcoming.earnings.forEach(e => {
                    const dc = e.days_until <= 7 ? 'var(--accent-red)' : e.days_until <= 14 ? 'var(--accent-yellow)' : 'var(--text-primary)';
                    html += `<tr><td><strong>${e.symbol.replace('.NS','')}</strong></td><td>${e.date}</td><td style="color:${dc}">${e.days_until}d</td><td>${e.sector}</td><td>${e.expected_move}%</td><td>${e.quarter}</td></tr>`;
                });
                html += '</table>';
                $('#earn-calendar').innerHTML = html;
            } else { $('#earn-calendar').innerHTML = '<div class="empty-state">No earnings in next 60 days</div>'; }

            // Detail
            if (!detail.error) {
                let dh = `<div style="padding:8px;background:var(--bg-primary);border-radius:4px;margin-bottom:8px">`;
                dh += `<strong>${detail.company_name}</strong> <span style="color:var(--text-muted);font-size:11px">${detail.sector}</span>`;
                if (detail.is_upcoming) dh += `<span style="color:var(--accent-red);font-size:11px;margin-left:8px">⚡ ${detail.days_until} days until earnings</span>`;
                dh += `</div>`;
                dh += `<div class="metric-grid">`;
                dh += `<div class="metric-row"><span class="metric-label">Next Earnings</span><span class="metric-value">${detail.next_earnings} (${detail.quarter})</span></div>`;
                dh += `<div class="metric-row"><span class="metric-label">Implied Move</span><span class="metric-value" style="color:var(--accent-yellow)">${detail.implied_move}%</span></div>`;
                dh += `<div class="metric-row"><span class="metric-label">Hist. Avg Move</span><span class="metric-value">${detail.historical_avg_move}%</span></div>`;
                dh += `<div class="metric-row"><span class="metric-label">Analyst Target</span><span class="metric-value">₹${detail.price_target_low} - ₹${detail.price_target_high}</span></div>`;
                dh += `<div class="metric-row"><span class="metric-label">Consensus</span><span class="metric-value">${detail.analyst_rating} (${detail.analyst_count})</span></div>`;
                dh += `<div class="metric-row"><span class="metric-label">P/E Ratio</span><span class="metric-value">${detail.pe_ratio}</span></div>`;
                dh += `</div>`;
                if (detail.strategy_suggestions) {
                    dh += '<div style="margin-top:8px;font-size:11px;color:var(--text-muted);margin-bottom:4px">STRATEGY SUGGESTIONS</div>';
                    detail.strategy_suggestions.forEach(s => {
                        dh += `<div style="padding:6px;border-left:3px solid var(--accent-blue);margin-bottom:4px;background:var(--bg-primary);border-radius:0 3px 3px 0;font-size:11px"><strong>${s.strategy}</strong>: ${s.description} <span style="color:var(--text-muted)">Risk: ${s.risk}</span></div>`;
                    });
                }
                $('#earn-detail').innerHTML = dh;
            }

            // Heatmap
            if (heatmap.sectors) {
                let hh = '<div style="display:flex;flex-wrap:wrap;gap:4px">';
                heatmap.sectors.forEach(s => {
                    const intensity = Math.min(s.avg_move / 4, 1);
                    const bg = `rgba(${Math.round(239 * intensity)}, ${Math.round(185 * (1-intensity))}, 68, ${0.3 + intensity * 0.5})`;
                    hh += `<div style="padding:6px 10px;background:${bg};border-radius:4px;font-size:10px;text-align:center"><strong>${s.sector}</strong><br>${s.count} stocks<br>${s.avg_move}% avg</div>`;
                });
                hh += '</div>';
                $('#earn-heatmap').innerHTML = hh;
            }
        } catch (e) { console.error('Earnings error:', e); }
    }
    $('#earn-search').onclick = () => loadEarnings();

    // ── Sentiment Dashboard ──
    async function loadSentiment() {
        const symbol = ($('#sent-symbol').value || 'RELIANCE.NS').toUpperCase();
        $('#sent-stock').innerHTML = '<div class="loading">Analyzing sentiment...</div>';
        try {
            const [stock, market, trending] = await Promise.all([
                J(`/api/sentiment/${symbol}`),
                J('/api/sentiment/market'),
                J('/api/sentiment/trending'),
            ]);
            // Stock sentiment
            if (!stock.error) {
                const sc = stock.overall_sentiment === 'Bullish' ? 'var(--profit)' : stock.overall_sentiment === 'Bearish' ? 'var(--loss)' : 'var(--accent-yellow)';
                let sh = `<div style="text-align:center;padding:12px;background:var(--bg-primary);border-radius:4px;margin-bottom:8px">`;
                sh += `<div style="font-size:24px;font-weight:700;color:${sc}">${stock.overall_sentiment}</div>`;
                sh += `<div style="font-size:11px;color:var(--text-secondary)">Score: ${stock.overall_score} | Fear & Greed: ${stock.fear_greed_index}</div></div>`;
                sh += '<div class="metric-grid">';
                ['news', 'social', 'analysts'].forEach(k => {
                    const c = stock.components[k];
                    const color = c.label === 'Positive' ? 'var(--profit)' : c.label === 'Negative' ? 'var(--loss)' : 'var(--text-muted)';
                    sh += `<div class="metric-row"><span class="metric-label">${k.charAt(0).toUpperCase()+k.slice(1)}</span><span class="metric-value" style="color:${color}">${c.score} (${c.label})</span></div>`;
                });
                sh += '</div>';
                if (stock.insights) {
                    stock.insights.forEach(i => {
                        const ic = i.type === 'opportunity' ? 'var(--profit)' : i.type === 'warning' ? 'var(--accent-yellow)' : i.type === 'positive' ? 'var(--accent-green)' : i.type === 'negative' ? 'var(--loss)' : 'var(--text-muted)';
                        sh += `<div style="padding:6px;border-left:3px solid ${ic};margin-top:6px;background:var(--bg-primary);border-radius:0 3px 3px 0;font-size:11px">${i.text}</div>`;
                    });
                }
                // News
                if (stock.news && stock.news.length) {
                    sh += '<div style="margin-top:12px;font-size:11px;color:var(--text-muted);margin-bottom:4px">RECENT NEWS</div>';
                    stock.news.forEach(n => {
                        const nc = n.sentiment === 'positive' ? 'var(--profit)' : n.sentiment === 'negative' ? 'var(--loss)' : 'var(--text-muted)';
                        sh += `<div style="padding:4px 6px;border-left:2px solid ${nc};margin-bottom:4px;font-size:10px"><strong>${n.source}</strong> ${n.headline} <span style="color:var(--text-muted)">${n.time.split(' ')[0]}</span></div>`;
                    });
                }
                // Analysts
                if (stock.analysts && stock.analysts.ratings) {
                    sh += '<div style="margin-top:12px;font-size:11px;color:var(--text-muted);margin-bottom:4px">ANALYST RATINGS</div>';
                    stock.analysts.ratings.forEach(a => {
                        const ac = a.rating.includes('Buy') ? 'var(--profit)' : a.rating.includes('Sell') ? 'var(--loss)' : 'var(--text-muted)';
                        sh += `<div style="padding:3px 6px;font-size:10px;display:flex;justify-content:space-between"><span style="color:${ac};font-weight:600">${a.rating}</span><span>${a.house}</span><span>₹${a.target}</span><span style="color:var(--text-muted)">${a.date}</span></div>`;
                    });
                }
                $('#sent-stock').innerHTML = sh;
            }

            // Market sentiment
            if (!market.error) {
                let mh = `<div class="metric-grid" style="margin-bottom:8px">`;
                mh += `<div class="metric-row"><span class="metric-label">FII Flow</span><span class="metric-value" style="color:${market.market_overview.fii_flow >= 0 ? 'var(--profit)' : 'var(--loss)'}">₹${market.market_overview.fii_flow.toLocaleString()} Cr</span></div>`;
                mh += `<div class="metric-row"><span class="metric-label">DII Flow</span><span class="metric-value" style="color:${market.market_overview.dii_flow >= 0 ? 'var(--profit)' : 'var(--loss)'}">₹${market.market_overview.dii_flow.toLocaleString()} Cr</span></div>`;
                mh += `<div class="metric-row"><span class="metric-label">India VIX</span><span class="metric-value">${market.market_overview.india_vix}</span></div>`;
                mh += `<div class="metric-row"><span class="metric-label">P/C Ratio</span><span class="metric-value">${market.market_overview.put_call_ratio}</span></div>`;
                mh += `<div class="metric-row"><span class="metric-label">Advance/Decline</span><span class="metric-value">${market.market_overview.advance}/${market.market_overview.decline}</span></div>`;
                mh += `<div class="metric-row"><span class="metric-label">Market Trend</span><span class="metric-value">${market.trend}</span></div>`;
                mh += `</div>`;
                if (market.sector_sentiments) {
                    mh += '<div style="display:flex;flex-wrap:wrap;gap:4px">';
                    market.sector_sentiments.forEach(s => {
                        const bg = s.sentiment > 15 ? 'rgba(16,185,129,0.3)' : s.sentiment < -15 ? 'rgba(239,68,68,0.3)' : 'rgba(250,204,21,0.2)';
                        mh += `<div style="padding:4px 8px;background:${bg};border-radius:3px;font-size:10px"><strong>${s.sector}</strong> ${s.sentiment > 0 ? '+' : ''}${s.sentiment}</div>`;
                    });
                    mh += '</div>';
                }
                $('#sent-market').innerHTML = mh;
            }

            // Social trending
            if (trending.trending) {
                let th = '<table class="screen-table"><tr><th>Symbol</th><th>Mentions</th><th>Change</th><th>Sentiment</th></tr>';
                trending.trending.forEach(t => {
                    const sc = t.sentiment === 'positive' ? 'var(--profit)' : t.sentiment === 'negative' ? 'var(--loss)' : 'var(--text-muted)';
                    th += `<tr><td><strong>${t.symbol.replace('.NS','')}</strong></td><td>${t.mentions}</td><td style="color:${t.change_pct >= 0 ? 'var(--profit)' : 'var(--loss)'}">${t.change_pct > 0 ? '+' : ''}${t.change_pct}%</td><td style="color:${sc}">${t.sentiment}</td></tr>`;
                });
                th += '</table>';
                $('#sent-social').innerHTML = th;
            }
        } catch (e) { console.error('Sentiment error:', e); }
    }
    $('#sent-search').onclick = () => loadSentiment();

    // ── Tax Optimizer ──
    async function loadTaxHarvest() {
        const account = await J('/api/paper/account');
        if (account.error) { $('#tax-harvest').innerHTML = '<div class="empty-state">No portfolio data</div>'; return; }
        const positions = account.positions || [];
        if (positions.length === 0) {
            $('#tax-harvest').innerHTML = '<div class="empty-state">No positions to analyze</div>';
            return;
        }
        const portfolio = positions.map(p => ({
            symbol: p.symbol, buy_price: p.avg_price || p.buy_price || 0,
            current_price: p.current_price || p.avg_price || 0,
            quantity: p.quantity, buy_date: p.buy_date || '2024-01-15',
        }));
        try {
            const result = await J('/api/tax/harvest', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ portfolio }) });
            if (result.summary) {
                let html = `<div class="metric-grid" style="margin-bottom:8px">`;
                html += `<div class="metric-row"><span class="metric-label">Unrealized Gains</span><span class="metric-value" style="color:var(--profit)">₹${result.summary.total_unrealized_gains.toLocaleString()}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Unrealized Losses</span><span class="metric-value" style="color:var(--loss)">₹${result.summary.total_unrealized_losses.toLocaleString()}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Net P&L</span><span class="metric-value" style="color:${result.summary.net_unrealized >= 0 ? 'var(--profit)' : 'var(--loss)'}">₹${result.summary.net_unrealized.toLocaleString()}</span></div>`;
                html += `</div>`;
                if (result.suggestions && result.suggestions.length > 0) {
                    html += '<div style="font-size:11px;color:var(--text-muted);margin-bottom:4px">HARVESTING SUGGESTIONS</div>';
                    result.suggestions.forEach(s => {
                        const pc = s.priority === 'HIGH' ? 'var(--accent-red)' : 'var(--accent-yellow)';
                        html += `<div style="padding:6px;border-left:3px solid ${pc};margin-bottom:6px;background:var(--bg-primary);border-radius:0 3px 3px 0;font-size:11px">`;
                        html += `<strong>${s.action}</strong><div style="color:var(--text-secondary);margin-top:2px">${s.description}</div>`;
                        html += `<div style="color:var(--profit);margin-top:2px">Save: ₹${s.potential_tax_saving.toLocaleString()}</div></div>`;
                    });
                }
                $('#tax-harvest').innerHTML = html;
            }
        } catch (e) { console.error('Tax harvest error:', e); }
    }
    $('#tax-run').onclick = () => loadTaxHarvest();

    async function loadTaxRegime() {
        const income = parseInt($('#tax-income').value) || 1000000;
        try {
            const r = await J(`/api/tax/regime?income=${income}`);
            if (!r.error) {
                let html = '<div class="metric-grid">';
                html += `<div class="metric-row"><span class="metric-label">Old Regime Tax</span><span class="metric-value">₹${r.old_regime.total.toLocaleString()}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">New Regime Tax</span><span class="metric-value">₹${r.new_regime.total.toLocaleString()}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Recommendation</span><span class="metric-value" style="color:var(--profit);font-size:16px">${r.recommendation}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Savings</span><span class="metric-value" style="color:var(--accent-green)">₹${r.savings.toLocaleString()}</span></div>`;
                html += '</div>';
                html += `<div style="margin-top:8px;font-size:11px;color:var(--text-muted)">Old: Tax ₹${r.old_regime.tax.toLocaleString()} + Cess ₹${r.old_regime.cess.toLocaleString()} | New: Tax ₹${r.new_regime.tax.toLocaleString()} + Cess ₹${r.new_regime.cess.toLocaleString()}</div>`;
                $('#tax-regime').innerHTML = html;
            }
        } catch (e) { console.error('Tax regime error:', e); }
    }
    $('#tax-regime-btn').onclick = () => loadTaxRegime();

    async function loadTaxCost() {
        const value = parseInt($('#tax-tcv').value) || 100000;
        try {
            const r = await J('/api/tax/transaction-cost', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ trade_value: value, quantity: 100, is_sell: true }) });
            if (!r.error) {
                let html = '<div class="metric-grid">';
                html += `<div class="metric-row"><span class="metric-label">Brokerage</span><span class="metric-value">₹${r.brokerage}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">STT</span><span class="metric-value">₹${r.stt}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Exchange Txn</span><span class="metric-value">₹${r.exchange_txn}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">GST</span><span class="metric-value">₹${r.gst}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">SEBI Charges</span><span class="metric-value">₹${r.sebi_charges}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Stamp Duty</span><span class="metric-value">₹${r.stamp_duty}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">Total Charges</span><span class="metric-value" style="color:var(--accent-red);font-weight:700">₹${r.total_charges}</span></div>`;
                html += `<div class="metric-row"><span class="metric-label">% of Trade</span><span class="metric-value">${r.charge_percentage}%</span></div>`;
                html += '</div>';
                $('#tax-tc').innerHTML = html;
            }
        } catch (e) { console.error('Tax cost error:', e); }
    }
    $('#tax-tc-btn').onclick = () => loadTaxCost();

    // ── Clock + Timer ──
    function updateClock() { const now = new Date(); $('#clock').textContent = now.toLocaleTimeString('en-IN', { hour12: false }); const h = now.getHours(), m = now.getMinutes(), d = now.getDay(); const isOpen = d > 0 && d < 6 && ((h === 9 && m >= 15) || (h > 9 && h < 15) || (h === 15 && m <= 30)); const s = $('#market-status'); s.textContent = isOpen ? 'LIVE' : 'Closed'; s.className = 'market-status' + (isOpen ? ' open' : ''); }
    function updateTimer() { updateCount++; $('#update-timer').textContent = ((updateCount * 0.003579) % 1).toFixed(3) + 's'; }

    // ── Live data refresh ──
    function startLiveRefresh() {
        // Per-second: clock + timer (already running via setInterval)
        // Per-3.579s: update counter
        // Per-10s: live ticker + risk on dashboard
        setInterval(async () => {
            const activeView = document.querySelector('.view.active');
            if (!activeView) return;
            const v = activeView.id.replace('view-', '');
            if (v === 'dashboard') { loadMarketTicker(); loadQuickRisk(); }
            else if (v === 'risk') loadRisk();
            else if (v === 'sentiment') loadSentiment();
        }, 10000);
        // Per-60s: chart data refresh
        setInterval(async () => {
            const activeView = document.querySelector('.view.active');
            if (!activeView) return;
            const v = activeView.id.replace('view-', '');
            if (v === 'dashboard') loadMainChart();
            else if (v === 'charts') { loadChart(1); loadChart(2); }
        }, 60000);
        // Per-5min: portfolio + paper refresh
        setInterval(async () => {
            const activeView = document.querySelector('.view.active');
            if (!activeView) return;
            const v = activeView.id.replace('view-', '');
            if (v === 'portfolio') loadPortfolio();
            else if (v === 'paper') loadPaper();
        }, 300000);
        // Per-15min: heatmap + market sections
        setInterval(async () => {
            const activeView = document.querySelector('.view.active');
            if (!activeView) return;
            const v = activeView.id.replace('view-', '');
            if (v === 'heatmap') loadHeatmap();
        }, 900000);
    }

    // ── Patterns View ──
    async function loadPatterns() {
        const sym = ($('#pat-symbol') || {}).value || 'RELIANCE.NS';
        const period = ($('#pat-period') || {}).value || '3mo';
        try {
            const [hist, patterns] = await Promise.all([
                J(`/api/stocks/${sym}/history?period=${period}`),
                J(`/api/patterns/${sym}`)
            ]);
            if (hist.error) return;
            const traces = [candleTrace(hist, sym)];
            const showBull = $('#pat-show-bull') && $('#pat-show-bull').checked;
            const showBear = $('#pat-show-bear') && $('#pat-show-bear').checked;
            const annotations = [];
            const shapes = [];
            if (patterns.patterns) {
                const filtered = patterns.patterns.filter(p => {
                    if (p.type === 'bullish' && !showBull) return false;
                    if (p.type === 'bearish' && !showBear) return false;
                    return true;
                });
                filtered.forEach(p => {
                    if (p.date && hist.dates.includes(p.date)) {
                        const color = p.type === 'bullish' ? '#10b981' : p.type === 'bearish' ? '#ef4444' : '#f59e0b';
                        annotations.push({
                            x: p.date, y: hist.high[p.index] || 0, yshift: 15,
                            text: p.name, showarrow: true, arrowhead: 2, arrowcolor: color,
                            font: { color: color, size: 9 }, bgcolor: 'rgba(10,14,23,0.8)',
                            bordercolor: color, borderwidth: 1, borderpad: 2
                        });
                    }
                });
            }
            const layout = { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Price' }, annotations, shapes };
            Plotly.newPlot('pattern-chart', traces, layout, CHART_CFG);
            // Summary
            const s = patterns;
            $('#pattern-summary').innerHTML = `<div class="stat-grid"><div class="stat-item"><div class="stat-value" style="color:var(--accent-green);font-size:20px">${s.bullish || 0}</div><div class="stat-label">Bullish</div></div><div class="stat-item"><div class="stat-value" style="color:var(--accent-red);font-size:20px">${s.bearish || 0}</div><div class="stat-label">Bearish</div></div><div class="stat-item"><div class="stat-value" style="color:var(--accent-yellow);font-size:20px">${s.neutral || 0}</div><div class="stat-label">Neutral</div></div><div class="stat-item"><div class="stat-value" style="color:var(--accent-cyan);font-size:20px">${s.dominant_signal || 'NEUTRAL'}</div><div class="stat-label">Signal</div></div></div><div style="margin-top:8px;font-size:11px;color:var(--text-secondary)">Total: ${s.total || 0} patterns | Avg confidence: ${s.avg_confidence || 0}%</div>`;
            // Pattern list
            if (patterns.patterns && patterns.patterns.length > 0) {
                const filtered = patterns.patterns.filter(p => {
                    if (p.type === 'bullish' && !showBull) return false;
                    if (p.type === 'bearish' && !showBear) return false;
                    return true;
                });
                $('#pattern-list').innerHTML = filtered.map(p => {
                    const cls = p.type === 'bullish' ? 'buy' : p.type === 'bearish' ? 'sell' : 'hold';
                    return `<div class="signal-card ${cls}"><div style="display:flex;justify-content:space-between"><strong style="font-size:11px">${p.name}</strong><span style="font-size:10px;color:var(--text-muted)">${p.date}</span></div><div style="font-size:10px;color:var(--text-secondary);margin-top:2px">${p.description}</div><div style="font-size:10px;margin-top:2px"><span style="color:${p.signal === 'BUY' ? 'var(--profit)' : p.signal === 'SELL' ? 'var(--loss)' : 'var(--text-muted)'};font-family:var(--font-mono)">${p.signal}</span> <span style="color:var(--text-muted)">${p.confidence}%</span></div></div>`;
                }).join('');
            } else { $('#pattern-list').innerHTML = '<div class="empty-state">No patterns found</div>'; }
        } catch (e) { console.error('Pattern error:', e); }
    }
    $('#pat-scan').onclick = () => loadPatterns();

    // ── Calendar View ──
    async function loadCalendar() {
        const days = ($('#cal-days') || {}).value || 14;
        try {
            const [events, today, holidays] = await Promise.all([
                J(`/api/calendar?days=${days}`),
                J('/api/calendar/today'),
                J('/api/calendar/holidays')
            ]);
            // All events
            if (events.events && events.events.length > 0) {
                const impactColor = { high: 'var(--accent-red)', medium: 'var(--accent-yellow)', low: 'var(--text-muted)' };
                let lastDate = '';
                let html = '';
                events.events.forEach(e => {
                    if (e.date !== lastDate) {
                        lastDate = e.date;
                        const dt = new Date(e.date);
                        const dayName = dt.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
                        html += `<div style="padding:6px 8px;font-size:11px;font-weight:600;color:var(--accent-blue);border-bottom:1px solid var(--border);background:var(--bg-primary)">${dayName}</div>`;
                    }
                    const color = impactColor[e.impact] || 'var(--text-muted)';
                    html += `<div class="stock-row" style="cursor:default"><div><span style="font-size:11px;color:${color};font-weight:600">${e.time || ''}</span> <span style="font-size:12px">${e.title}</span></div><div style="font-size:10px;color:var(--text-secondary)">${e.country} | ${e.category?.replace(/_/g, ' ')}</div></div>`;
                });
                $('#calendar-events').innerHTML = html;
            } else { $('#calendar-events').innerHTML = '<div class="empty-state">No events</div>'; }
            // Today
            if (today.events && today.events.length > 0) {
                $('#calendar-today').innerHTML = today.events.map(e => `<div style="padding:6px 0;border-bottom:1px solid var(--border);font-size:12px"><span style="color:var(--accent-yellow)">${e.time}</span> ${e.title}</div>`).join('');
            } else { $('#calendar-today').innerHTML = '<div class="empty-state">No events today</div>'; }
            // Holidays
            if (holidays.holidays && holidays.holidays.length > 0) {
                $('#calendar-holidays').innerHTML = holidays.holidays.map(h => `<div class="stock-row" style="cursor:default"><span style="font-size:11px">${h.name}</span><span style="font-size:10px;color:var(--text-muted)">${h.date}</span></div>`).join('');
            } else { $('#calendar-holidays').innerHTML = '<div class="empty-state">No holidays</div>'; }
        } catch (e) { console.error('Calendar error:', e); }
    }
    $('#cal-load').onclick = () => loadCalendar();

    // ── Paper Trading View ──
    async function loadPaper() {
        try {
            const [account, positions, history] = await Promise.all([
                J('/api/paper/account'),
                J('/api/paper/positions'),
                J('/api/paper/history')
            ]);
            const ret = account.initial_capital > 0 ? ((account.total_value - account.initial_capital) / account.initial_capital * 100) : 0;
            const val = account.capital + (account.total_invested || 0);
            $('#paper-account').innerHTML = `<div class="stat-grid"><div class="stat-item"><div class="stat-value" style="font-size:18px">\u20B9${(val / 100000).toFixed(1)}L</div><div class="stat-label">Portfolio Value</div></div><div class="stat-item"><div class="stat-value" style="font-size:18px">\u20B9${(account.capital / 100000).toFixed(1)}L</div><div class="stat-label">Cash</div></div><div class="stat-item"><div class="stat-value" style="font-size:18px">${account.positions_count}</div><div class="stat-label">Positions</div></div><div class="stat-item"><div class="stat-value" style="font-size:18px">${account.total_trades}</div><div class="stat-label">Trades</div></div></div>`;
            // Positions
            if (positions.positions && positions.positions.length > 0) {
                $('#paper-positions').innerHTML = `<table class="screen-table"><tr><th>Symbol</th><th>Qty</th><th>Avg Price</th><th>Invested</th></tr>${positions.positions.map(p => `<tr><td style="font-weight:600">${p.symbol}</td><td>${p.qty}</td><td style="font-family:var(--font-mono)">\u20B9${p.avg_price}</td><td style="font-family:var(--font-mono)">\u20B9${p.invested.toLocaleString()}</td></tr>`).join('')}</table>`;
            } else { $('#paper-positions').innerHTML = '<div class="empty-state">No positions</div>'; }
            // History
            if (history.trades && history.trades.length > 0) {
                $('#paper-history').innerHTML = `<table class="screen-table"><tr><th>Time</th><th>Side</th><th>Symbol</th><th>Qty</th><th>Price</th><th>Total</th></tr>${history.trades.reverse().slice(0, 20).map(t => `<tr><td style="font-size:10px">${t.timestamp?.split('T')[1]?.split('.')[0] || '--'}</td><td style="color:${t.side === 'BUY' ? 'var(--profit)' : 'var(--loss)'};font-weight:600">${t.side}</td><td>${t.symbol}</td><td>${t.qty}</td><td style="font-family:var(--font-mono)">\u20B9${t.price}</td><td style="font-family:var(--font-mono)">\u20B9${t.total?.toLocaleString()}</td></tr>`).join('')}</table>`;
            } else { $('#paper-history').innerHTML = '<div class="empty-state">No trades yet</div>'; }
        } catch (e) { console.error('Paper error:', e); }
    }
    $('#paper-submit').onclick = async () => {
        const symbol = ($('#paper-symbol') || {}).value?.trim().toUpperCase();
        const side = ($('#paper-side') || {}).value;
        const qty = parseInt(($('#paper-qty') || {}).value);
        const price = parseFloat(($('#paper-price') || {}).value);
        if (!symbol || !qty || !price) return alert('Fill all fields');
        const result = await J('/api/paper/order', { method: 'POST', headers: AH(), body: JSON.stringify({ symbol, side, qty, price }) });
        if (result.error) { alert(result.error); return; }
        $('#paper-symbol').value = ''; $('#paper-qty').value = ''; $('#paper-price').value = '';
        loadPaper();
    };
    $('#paper-reset').onclick = async () => {
        if (!confirm('Reset account to ₹10,00,000?')) return;
        await J('/api/paper/reset', { method: 'POST', headers: AH() });
        loadPaper();
    };

    // ── Backtest View ──
    async function loadBacktestStrategies() {
        try {
            const d = await J('/api/backtest/strategies');
            if (d.strategies) {
                const sel = $('#bt-strategy');
                if (sel && sel.options.length === 0) {
                    Object.entries(d.strategies).forEach(([k, v]) => {
                        sel.add(new Option(v.name, k));
                    });
                }
                // Show strategy info
                const current = d.strategies[$('#bt-strategy')?.value || 'sma_crossover'];
                if (current) {
                    $('#backtest-strategy-info').innerHTML = `<div style="font-size:11px"><div style="font-weight:600;margin-bottom:4px">${current.name}</div><div style="color:var(--text-secondary);margin-bottom:6px">${current.description}</div><div style="font-size:10px;color:var(--text-muted)">Params: ${JSON.stringify(current.params)}</div></div>`;
                }
            }
        } catch (e) {}
    }

    async function runBacktest() {
        const sym = ($('#bt-symbol') || {}).value || 'RELIANCE.NS';
        const strategy = ($('#bt-strategy') || {}).value || 'sma_crossover';
        const capital = parseFloat(($('#bt-capital') || {}).value) || 1000000;
        $('#backtest-results').innerHTML = '<div class="loading">Running backtest...</div>';
        try {
            const result = await J('/api/backtest/run', {
                method: 'POST', headers: AH(),
                body: JSON.stringify({ symbol: sym, strategy, initial_capital: capital })
            });
            if (result.error) { $('#backtest-results').innerHTML = `<div style="color:var(--accent-red)">${result.error}</div>`; return; }
            // Results
            const retColor = result.total_return_pct >= 0 ? 'var(--profit)' : 'var(--loss)';
            $('#backtest-results').innerHTML = `<div class="stat-grid"><div class="stat-item"><div class="stat-value" style="color:${retColor};font-size:18px">${result.total_return_pct}%</div><div class="stat-label">Return</div></div><div class="stat-item"><div class="stat-value" style="font-size:18px">${result.win_rate}%</div><div class="stat-label">Win Rate</div></div><div class="stat-item"><div class="stat-value" style="font-size:18px">${result.total_trades}</div><div class="stat-label">Trades</div></div><div class="stat-item"><div class="stat-value" style="color:var(--accent-red);font-size:18px">${result.max_drawdown_pct}%</div><div class="stat-label">Max DD</div></div></div><div style="margin-top:8px;font-size:11px;color:var(--text-secondary)">Capital: \u20B9${capital.toLocaleString()} → \u20B9${result.final_equity?.toLocaleString()} | W/L: ${result.win_trades}/${result.lose_trades}</div>`;
            // Equity chart
            if (result.equity_curve && result.equity_curve.length > 0) {
                Plotly.newPlot('backtest-equity', [
                    { y: result.equity_curve, type: 'scatter', mode: 'lines', fill: 'tozeroy', fillcolor: result.total_return_pct >= 0 ? 'rgba(16,185,129,0.1)' : 'rgba(239,68,68,0.1)', line: { color: result.total_return_pct >= 0 ? '#10b981' : '#ef4444', width: 1.5 } }
                ], { ...CHART_LAYOUT, yaxis: { ...CHART_LAYOUT.yaxis, title: 'Equity' }, margin: { l: 50, r: 15, t: 0, b: 20 } }, CHART_CFG);
            }
            // Trade log
            if (result.trades && result.trades.length > 0) {
                $('#backtest-trades').innerHTML = `<table class="screen-table"><tr><th>#</th><th>Side</th><th>Price</th><th>P&L</th></tr>${result.trades.map(t => `<tr><td>${t.index}</td><td style="color:${t.side === 'BUY' ? 'var(--profit)' : 'var(--loss)'};font-weight:600">${t.side}</td><td style="font-family:var(--font-mono)">\u20B9${t.price}</td><td style="font-family:var(--font-mono);color:${(t.pnl || 0) >= 0 ? 'var(--profit)' : 'var(--loss)'}">${t.pnl !== undefined ? '\u20B9' + t.pnl : '--'}</td></tr>`).join('')}</table>`;
            }
        } catch (e) { $('#backtest-results').innerHTML = `<div style="color:var(--accent-red)">${e.message}</div>`; }
    }
    $('#bt-run').onclick = () => runBacktest();
    $('#bt-strategy').onchange = () => loadBacktestStrategies();

    // ── Init ──
    $$('.nav-btn').forEach(b => b.addEventListener('click', () => switchView(b.dataset.view)));
    $('#login-close').onclick = () => $('#login-modal').style.display = 'none';
    $('#login-submit').onclick = () => login($('#login-user').value, $('#login-pass').value);
    if (token) fetch('/api/auth/me', { headers: AH() }).then(r => r.json()).then(d => { if (d.username) { currentUser = d; updateUserUI(); } else logout(); }).catch(() => logout());
    updateClock(); setInterval(updateClock, 1000);
    setInterval(updateTimer, 3.579);
    updateUserUI();
    // Load all stock symbols into datalist for autocomplete
    J('/api/stocks/symbols').then(d => {
        if (d.symbols) {
            const dl = $('#stock-list');
            if (dl) { dl.innerHTML = d.symbols.map(s => `<option value="${s}">`).join(''); }
        }
    }).catch(() => {});
    loadDashboard();
    startLiveRefresh();
})();
