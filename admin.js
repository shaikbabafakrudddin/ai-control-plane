const API_BASE = "http://127.0.0.1:8000";

// State
let allRequests = [];

async function refresh() {
    try {
        const res = await fetch(`${API_BASE}/admin/requests`);
        if (!res.ok) throw new Error("Failed to fetch");
        allRequests = await res.json();
        render();
    } catch (e) {
        console.error("Polling error:", e);
    }
}

function render() {
    updateStats();
    renderPending();
    renderHistory();
}

function updateStats() {
    const total = allRequests.length;
    const pending = allRequests.filter(r => r.status === "PENDING").length;
    // Count rejected or those with high risk? Let's say rejected or flagged high risk. 
    // Actually simplicity: 'Rejected' status.
    const rejected = allRequests.filter(r => r.status === "REJECTED").length;
    const totalCost = allRequests.reduce((acc, r) => acc + (r.token_cost || 0), 0);

    document.getElementById('stat-total').innerText = total;
    document.getElementById('stat-pending').innerText = pending;
    document.getElementById('stat-rejected').innerText = rejected;
    document.getElementById('stat-cost').innerText = `$${totalCost.toFixed(4)}`; // High precision for tokens

    const badge = document.getElementById('pending-count-badge');
    badge.innerText = `${pending} Pending`;
    badge.className = pending > 0 
        ? "bg-amber-100 text-amber-800 text-xs font-semibold px-2.5 py-0.5 rounded border border-amber-200"
        : "bg-slate-100 text-slate-500 text-xs font-semibold px-2.5 py-0.5 rounded border border-slate-200";
}

function getPromptText(request) {
    try {
        const msgs = JSON.parse(request.prompt_preview);
        // Find last user message
        const userMsg = msgs.slice().reverse().find(m => m.role === 'user');
        return userMsg ? userMsg.content : JSON.stringify(msgs);
    } catch (e) {
        return request.prompt_preview;
    }
}

function renderPending() {
    const container = document.getElementById('pending-container');
    const pendingRequests = allRequests.filter(r => r.status === "PENDING").sort((a,b) => new Date(b.timestamp) - new Date(a.timestamp));

    if (pendingRequests.length === 0) {
        container.innerHTML = `
            <div class="flex flex-col items-center justify-center h-full text-slate-400">
                <svg class="w-12 h-12 mb-3 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                <p>All caught up! No pending requests.</p>
            </div>`;
        return;
    }

    container.innerHTML = '';
    const template = document.getElementById('pending-item-template');

    pendingRequests.forEach(req => {
        const clone = template.content.cloneNode(true);
        
        clone.querySelector('.request-id').innerText = req.request_id.substring(0, 8);
        clone.querySelector('.request-time').innerText = moment(req.timestamp).fromNow();
        clone.querySelector('.risk-badge').innerText = `Risk: ${req.risk_score.toFixed(2)}`;
        clone.querySelector('.cost-badge').innerText = `$${(req.token_cost || 0).toFixed(4)}`;
        clone.querySelector('.prompt-text').innerText = getPromptText(req);
        
        // Color code risk
        const riskBadge = clone.querySelector('.risk-badge');
        if(req.risk_score > 0.8) {
            riskBadge.className = "px-2 py-1 rounded-full text-xs font-bold bg-rose-100 text-rose-700 border border-rose-200";
        } else if (req.risk_score > 0.5) {
            riskBadge.className = "px-2 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-700 border border-amber-200";
        } else {
            riskBadge.className = "px-2 py-1 rounded-full text-xs font-bold bg-slate-100 text-slate-600 border border-slate-200";
        }

        clone.querySelector('.btn-approve').onclick = () => handleApprove(req.request_id);
        clone.querySelector('.btn-reject').onclick = () => handleReject(req.request_id);

        container.appendChild(clone);
    });
}

function renderHistory() {
    const tbody = document.getElementById('history-table-body');
    // filters out pending, or shows all? Let's show all for log, but sorted
    const history = allRequests.sort((a,b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    let html = '';
    history.forEach(req => {
        let statusColor = "text-slate-500 bg-slate-100";
        if(req.status === 'COMPLETED' || req.status === 'APPROVED') statusColor = "text-emerald-700 bg-emerald-50 border border-emerald-100";
        if(req.status === 'PENDING') statusColor = "text-amber-700 bg-amber-50 border border-amber-100";
        if(req.status === 'REJECTED') statusColor = "text-rose-700 bg-rose-50 border border-rose-100";

        html += `
            <tr class="hover:bg-slate-50 transition-colors">
                <td class="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                    <div class="flex flex-col">
                        <span class="font-medium text-slate-700">${moment(req.timestamp).format('HH:mm:ss')}</span>
                        <span class="text-xs text-slate-400">${moment(req.timestamp).format('MMM D')}</span>
                    </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                    <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${statusColor}">
                        ${req.status}
                    </span>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-slate-500">
                    <div class="flex items-center">
                        <div class="h-1.5 w-16 bg-slate-200 rounded-full overflow-hidden mr-2">
                            <div class="h-full ${req.risk_score > 0.8 ? 'bg-rose-500' : 'bg-emerald-500'}" style="width: ${req.risk_score * 100}%"></div>
                        </div>
                        <span>${req.risk_score.toFixed(2)}</span>
                    </div>
                </td>
                <td class="px-6 py-4 text-sm text-slate-500 max-w-xs truncate">
                    ${getPromptText(req)}
                </td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

async function handleApprove(id) {
    if(!confirm('Approve this request? It will be executed immediately.')) return;
    try {
        const res = await fetch(`${API_BASE}/admin/approve/${id}`, { method: 'POST' });
        if(!res.ok) {
            const err = await res.json();
            alert('Error: ' + err.detail);
            return;
        }
        refresh();
    } catch(e) {
        alert('Network error');
    }
}

async function handleReject(id) {
    if(!confirm('Reject this request?')) return;
    try {
        const res = await fetch(`${API_BASE}/admin/reject/${id}`, { method: 'POST' });
        if(!res.ok) {
            alert('Error rejecting');
            return;
        }
        refresh();
    } catch(e) {
        alert('Network error');
    }
}

// Initial load & Polling
refresh();
setInterval(refresh, 2000);
