document.addEventListener('DOMContentLoaded', () => {
    const letterForm = document.getElementById('letter-form');
    
    if (letterForm) {
        letterForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(letterForm);
            
            // Trigger animation
            const container = document.getElementById('letter-container');
            container.classList.add('sealing');
            
            try {
                const response = await fetch('/api/letters', {
                    method: 'POST',
                    body: formData
                });
                
                if (response.ok) {
                    setTimeout(() => {
                        container.classList.remove('sealing');
                        letterForm.classList.add('hidden');
                        const successMsg = document.getElementById('success-message');
                        successMsg.classList.remove('hidden');
                        setTimeout(() => successMsg.classList.remove('opacity-0'), 50);
                    }, 1500); // Wait for animation
                }
            } catch (err) {
                console.error("Error sending letter:", err);
                alert("Failed to send letter.");
                container.classList.remove('sealing');
            }
        });
    }

    // Login Form
    const loginForm = document.getElementById('login-form');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(loginForm);
            try {
                const res = await fetch('/api/login', {
                    method: 'POST',
                    body: formData
                });
                if (res.ok) {
                    window.location.href = '/dashboard';
                } else {
                    document.getElementById('login-error').classList.remove('hidden');
                }
            } catch(e) {
                console.error(e);
            }
        });
    }

    // Dashboard Data Fetching
    if (window.location.pathname === '/dashboard') {
        fetchDashboardData();
    }
});

async function fetchDashboardData() {
    try {
        const res = await fetch('/api/dashboard-data');
        if (res.status === 401) {
            window.location.href = '/login';
            return;
        }
        const data = await res.json();
        renderAnalytics(data.analytics);
        renderLetters(data.letters);
    } catch (e) {
        console.error("Failed to load dashboard data", e);
    }
}

function renderAnalytics(analytics) {
    document.getElementById('stat-total-visits').textContent = analytics.total_visits;
    document.getElementById('stat-unique-visitors').textContent = analytics.unique_visitors;
    document.getElementById('stat-total-letters').textContent = analytics.total_letters;
    document.getElementById('stat-active-letters').textContent = analytics.active_letters;

    const recentVisitsContainer = document.getElementById('recent-visits');
    if (recentVisitsContainer) {
        recentVisitsContainer.innerHTML = '';
        analytics.recent_visits.forEach(visit => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="py-2 px-4 border-b border-slate-700/50 text-xs">${new Date(visit.visited_at).toLocaleString()}</td>
                <td class="py-2 px-4 border-b border-slate-700/50 truncate max-w-[100px]" title="${visit.ip_address}">${visit.ip_address}</td>
                <td class="py-2 px-4 border-b border-slate-700/50 truncate max-w-[80px]" title="${visit.page}">${visit.page}</td>
            `;
            recentVisitsContainer.appendChild(tr);
        });
    }
}

function renderLetters(letters) {
    const container = document.getElementById('letters-container');
    const archiveContainer = document.getElementById('archive-container');
    if (!container) return;
    
    container.innerHTML = '';
    archiveContainer.innerHTML = '';

    if (letters.filter(l => l.status !== 'archived').length === 0) {
        container.innerHTML = '<p class="text-slate-500 italic">No new letters waiting.</p>';
    }
    
    if (letters.filter(l => l.status === 'archived').length === 0) {
        archiveContainer.innerHTML = '<p class="text-slate-500 italic">Archive is empty.</p>';
    }

    letters.forEach(letter => {
        const isArchived = letter.status === 'archived';
        
        const card = document.createElement('div');
        card.className = 'envelope-card w-full';
        
        const stampEmoji = letter.stamp === 'Ocean' ? '🌊' : (letter.stamp === 'Moon' ? '🌙' : '🌹');
        
        const senderName = letter.sender_name ? letter.sender_name : 'Anonymous';
        
        card.innerHTML = `
            <div class="glass rounded-xl p-6 border-t-4 border-t-indigo-500 relative">
                <div class="flex justify-between items-center" onclick="toggleEnvelope(this)">
                    <div class="flex items-center gap-4">
                        <span class="text-3xl">${stampEmoji}</span>
                        <div>
                            <h3 class="font-serif font-semibold text-lg text-slate-200">${senderName}</h3>
                            <p class="text-xs text-slate-400 mt-1">${new Date(letter.created_at).toLocaleString()}</p>
                        </div>
                    </div>
                    <span class="text-slate-400 transform transition-transform duration-300 chevron text-2xl font-bold">⌄</span>
                </div>
                
                <div class="envelope-closed mt-4 border-t border-slate-700/50 pt-6" onclick="event.stopPropagation()">
                    <p class="text-slate-200 whitespace-pre-wrap font-serif italic text-lg leading-relaxed bg-slate-900/40 p-6 rounded-lg shadow-inner">${letter.content}</p>
                    
                    <div class="mt-6 flex gap-3 justify-end">
                        ${!isArchived ? `<button onclick="archiveLetter(${letter.id})" class="px-4 py-2 text-sm bg-slate-800 hover:bg-slate-700 rounded text-slate-300 transition">Archive</button>` : ''}
                        <button onclick="burnLetter(${letter.id})" class="px-4 py-2 text-sm bg-red-900/50 hover:bg-red-800/80 rounded text-red-200 transition">🔥 Burn</button>
                    </div>
                </div>
            </div>
        `;
        
        if (isArchived) {
            archiveContainer.appendChild(card);
        } else {
            container.appendChild(card);
        }
    });
}

function toggleEnvelope(element) {
    const content = element.nextElementSibling;
    const chevron = element.querySelector('.chevron');
    
    if (content.classList.contains('envelope-closed')) {
        content.classList.remove('envelope-closed');
        content.classList.add('envelope-open');
        chevron.style.transform = 'rotate(180deg)';
    } else {
        content.classList.add('envelope-closed');
        content.classList.remove('envelope-open');
        chevron.style.transform = 'rotate(0deg)';
    }
}

async function archiveLetter(id) {
    if(!confirm("Archive this letter?")) return;
    try {
        await fetch(`/api/letters/${id}/archive`, { method: 'PUT' });
        fetchDashboardData();
    } catch (e) {
        console.error(e);
    }
}

async function burnLetter(id) {
    if(!confirm("Permanently burn this letter? This cannot be undone.")) return;
    try {
        await fetch(`/api/letters/${id}`, { method: 'DELETE' });
        fetchDashboardData();
    } catch (e) {
        console.error(e);
    }
}
