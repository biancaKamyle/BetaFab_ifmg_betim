const API_BASE = '';

// Login / Logout (same approach as before)
async function login() {
    const usernameInput = document.getElementById('username');
    const passwordInput = document.getElementById('password');
    const errorMsg = document.getElementById('error-msg');

    const username = usernameInput.value;
    const password = passwordInput.value;

    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);

    try {
        const response = await fetch(`${API_BASE}/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });

        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('token', data.access_token);
            window.location.href = 'index.html';
        } else {
            errorMsg.innerText = "Login failed. Check credentials.";
            errorMsg.style.display = "block";
        }
    } catch (error) {
        console.error("Login error:", error);
        errorMsg.innerText = "Network error.";
        errorMsg.style.display = "block";
    }
}

function logout() {
    localStorage.removeItem('token');
    window.location.href = 'login.html';
}

// Dashboard state
const machines = {  };
let history = []; // last 50
let oeeSeries = []; // {t: timestamp_ms, value: oee}

// Chart instances
let gaugeCharts = {};
let globalGauge;
let oeeLineChart;
let barChart;

function initDashboard() {
    // Initialize gauges for M1..M3 and global (guard if elements missing)
    ['M1', 'M2', 'M3'].forEach(id => {
        const el = document.getElementById(`gauge_${id}`);
        if (!el) {
            console.warn(`Gauge element gauge_${id} not found`);
            return;
        }
        const ctx = el.getContext('2d');
        gaugeCharts[id] = new Chart(ctx, {
            type: 'doughnut',
            data: { datasets: [{ data: [0, 100], backgroundColor: ['#10B981', '#444'], hoverOffset: 0 }] },
            options: { cutout: '80%', rotation: -90, circumference: 180, plugins: { legend: { display: false } } }
        });
    });

    const elG = document.getElementById('gauge_global');
    if (!elG) {
        console.warn('Gauge element gauge_global not found');
    } else {
        const ctxG = elG.getContext('2d');
        globalGauge = new Chart(ctxG, {
            type: 'doughnut',
            data: { datasets: [{ data: [0, 100], backgroundColor: ['#1E3A8A', '#444'] }] },
            options: { cutout: '75%', rotation: -90, circumference: 180, plugins: { legend: { display: false } } }
        });
    }

    // OEE line chart
    const elLine = document.getElementById('oeeLine');
    if (!elLine) {
        console.warn('Line chart element oeeLine not found');
    }
    const ctxLine = elLine && elLine.getContext('2d');
    oeeLineChart = new Chart(ctxLine, {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'OEE Global', data: [], borderColor: '#ff9800', backgroundColor: 'rgba(255,152,0,0.2)', tension: 0.2 }] },
        options: { animation: { duration: 0 }, scales: { x: { type: 'category' }, y: { min: 0, max: 100 } } }
    });

    // Bar chart for availability/performance/quality (current averages)
    const elBar = document.getElementById('barchart');
    if (!elBar) {
        console.warn('Bar chart element barchart not found');
    }
    const ctxBar = elBar && elBar.getContext('2d');
    if (ctxBar) {
        barChart = new Chart(ctxBar, {
        type: 'bar',
        data: { labels: ['Availability', 'Performance', 'Quality'], datasets: [{ label: '%', data: [0,0,0], backgroundColor: ['#4caf50','#2196f3','#9c27b0'] }] },
        options: { animation: { duration: 0 }, scales: { y: { min: 0, max: 100 } }, plugins: { legend: { display: false } } }
        });
    }

    connectWebSocket();
}

function connectWebSocket() {
    const token = localStorage.getItem('token');
    if (!token) return;

    // Build websocket URL compatible with http/https
    const origin = window.location.origin;
    const wsProto = origin.startsWith('https') ? 'wss' : 'ws';
    const wsUrl = `${wsProto}://${window.location.host}/ws/monitor?token=${token}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => console.log('WS connected');
    ws.onmessage = (ev) => { 
        try { 
            const d = JSON.parse(ev.data); 
            if (Array.isArray(d)) {
                // Handle array of offline machine records
                d.forEach(rec => handleRecord(rec));
            } else {
                // Handle single record
                handleRecord(d);
            }
        } catch(e){console.error(e);} 
    };
    ws.onclose = () => setTimeout(connectWebSocket, 3000);
    ws.onerror = (e) => console.error('WS error', e);
}

function handleRecord(rec) {
    // rec contains id,timestamp,machine_id,status,planned_pieces,real_pieces,defective_pieces,ideal_cycle_time,stop_time,availability,performance,quality,oee
    // can have sensors_offline=true flag (shown when no data received in 500ms timeout)

    const offlineBanner = document.getElementById('offline-banner');
    
    if (rec.sensors_offline) {
        // Show offline banner once for any offline record
        if (offlineBanner && offlineBanner.style.display !== 'block') {
            offlineBanner.style.display = 'block'; 
            offlineBanner.innerText = 'Sensores offline — mostrando último registro disponível'; 
        }
        // Mark specific machine(s) offline visually
        if (rec.machine_id && gaugeCharts[rec.machine_id]) {
            gaugeCharts[rec.machine_id].data.datasets[0].data = [0, 100];
            gaugeCharts[rec.machine_id].data.datasets[0].backgroundColor = ['#EF4444', '#444'];
            gaugeCharts[rec.machine_id].update('none');
            const el = document.getElementById(`oee_${rec.machine_id}`);
            if (el) el.innerText = 'OFFLINE';
        }
    } else {
        // Hide offline banner when normal data arrives
        if (offlineBanner) offlineBanner.style.display = 'none';
    }
    const t = new Date(rec.timestamp);
    const machine = rec.machine_id || 'unknown';
    // update machine last
    machines[machine] = machines[machine] || {};
    machines[machine].last = rec;

    // update gauges
    const oeePct = Math.round((rec.oee || 0) * 100);
    if (gaugeCharts[machine]) {
        gaugeCharts[machine].data.datasets[0].data = [oeePct, Math.max(0,100-oeePct)];
        // restore normal color when data arrives
        gaugeCharts[machine].data.datasets[0].backgroundColor = ['#4caf50', '#444'];
        gaugeCharts[machine].update('none');
        const el = document.getElementById(`oee_${machine}`);
        if (el) el.innerText = `${oeePct}%`;
    }

    // global
    const machineList = Object.keys(machines);
    let sumOee = 0; let count=0;
    machineList.forEach(m=>{ if (machines[m] && machines[m].last) { sumOee += (machines[m].last.oee||0); count++; } });
    const globalOee = count>0 ? (sumOee/count) : 0;
    const globalPct = Math.round(globalOee*100);
    if (globalGauge) {
        globalGauge.data.datasets[0].data = [globalPct, Math.max(0,100-globalPct)];
        globalGauge.data.datasets[0].backgroundColor = ['#1976d2', '#444'];
        globalGauge.update('none');
    }
    const globalEl = document.getElementById('oee_global');
    if (globalEl) globalEl.innerText = `${globalPct}%`;

    // push to oeeSeries (time-based) - keep last 30 minutes
    oeeSeries.push({ t: t.getTime(), value: globalPct });
    const cutoff = Date.now() - (30*60*1000);
    oeeSeries = oeeSeries.filter(p=>p.t >= cutoff);
    // update line chart
    if (oeeLineChart) {
        oeeLineChart.data.labels = oeeSeries.map(p=>new Date(p.t).toLocaleTimeString());
        oeeLineChart.data.datasets[0].data = oeeSeries.map(p=>p.value);
        oeeLineChart.update('none');
    }

    // update bar chart with average availability/performance/quality percentages
    let sumA=0,sumP=0,sumQ=0,cnt=0;
    machineList.forEach(m=>{ const l = machines[m] && machines[m].last; if(l){ sumA += (l.availability||0); sumP += (l.performance||0); sumQ += (l.quality||0); cnt++; }});
    const avgA = cnt? Math.round((sumA/cnt)*100):0;
    const avgP = cnt? Math.round((sumP/cnt)*100):0;
    const avgQ = cnt? Math.round((sumQ/cnt)*100):0;
    if (barChart) {
        barChart.data.datasets[0].data = [avgA, avgP, avgQ];
        barChart.update('none');
    }

    // history table (most recent first)
    history.unshift({ time: t.toLocaleString(), machine, oee: oeePct, ava: Math.round((rec.availability||0)*100), perf: Math.round((rec.performance||0)*100), qual: Math.round((rec.quality||0)*100) });
    if (history.length > 50) history.pop();
    renderHistory();

    // Alerts: any machine with OEE < 75%
    const low = machineList.filter(m=>machines[m] && (machines[m].last.oee || 0) < 0.75);
    const alertEl = document.getElementById('alert');
    if (low.length > 0) {
        alertEl.style.display = 'block';
        alertEl.innerText = `ALERTA: OEE abaixo de 75% em: ${low.join(', ')}`;
    } else {
        alertEl.style.display = 'none';
    }
}

function renderHistory() {
    const tbody = document.querySelector('#historyTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    history.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${row.time}</td><td>${row.machine}</td><td>${row.oee}%</td><td>${row.ava}%</td><td>${row.perf}%</td><td>${row.qual}%</td>`;
        tbody.appendChild(tr);
    });
}
