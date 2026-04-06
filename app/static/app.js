// Core state
let token = localStorage.getItem("token");
let currentUser = null;
let categoryChart = null;

// DOM Elements
const authView = document.getElementById("auth-view");
const dashboardView = document.getElementById("dashboard-view");
const authForm = document.getElementById("auth-form");
const loginTab = document.getElementById("login-tab");
const registerTab = document.getElementById("register-tab");
const emailGroup = document.getElementById("email-group");
const roleGroup = document.getElementById("role-group");
const authSubmit = document.getElementById("auth-submit");
const authError = document.getElementById("auth-error");
const logoutBtn = document.getElementById("logout-btn");

const personalDash = document.getElementById("personal-dashboard");
const adminDash = document.getElementById("admin-dashboard");
const tabDashboard = document.getElementById("tab-dashboard");
const tabAdmin = document.getElementById("tab-admin");
const navTabs = document.getElementById("nav-tabs");

// Initialize application
async function init() {
    setupEventListeners();
    lucide.createIcons();
    
    if (token) {
        const user = await fetchCurrentUser();
        if (user) {
            await showDashboard(user);
        } else {
            showAuth();
        }
    } else {
        showAuth();
    }
}

function setupEventListeners() {
    // Tab Switching
    tabDashboard.onclick = () => {
        personalDash.classList.remove("hidden");
        adminDash.classList.add("hidden");
        tabDashboard.classList.add("active");
        tabAdmin.classList.remove("active");
        lucide.createIcons();
    };

    tabAdmin.onclick = () => {
        personalDash.classList.add("hidden");
        adminDash.classList.remove("hidden");
        tabAdmin.classList.add("active");
        tabDashboard.classList.remove("active");
        fetchAdminUsers();
        lucide.createIcons();
    };

    // Password Toggles
    document.querySelectorAll(".toggle-pw").forEach(btn => {
        btn.onclick = (e) => {
            const wrap = e.target.closest(".pw-wrap");
            const input = wrap.querySelector("input");
            const icon = wrap.querySelector("i");
            const isPw = input.type === "password";
            input.type = isPw ? "text" : "password";
            icon.setAttribute("data-lucide", isPw ? "eye-off" : "eye");
            lucide.createIcons();
        };
    });

    // Settings Popover Toggle
    const settingsBtn = document.getElementById("show-settings");
    const settingsPopover = document.getElementById("settings-popover");
    
    settingsBtn.onclick = (e) => {
        e.stopPropagation();
        settingsPopover.classList.toggle("hidden");
    };

    document.getElementById("opt-change-pw").onclick = () => {
        settingsPopover.classList.add("hidden");
        document.getElementById("change-pw-modal").classList.remove("hidden");
    };

    // Global click to close popovers
    document.addEventListener("click", (e) => {
        if (!settingsPopover.contains(e.target) && e.target !== settingsBtn) {
            settingsPopover.classList.add("hidden");
        }
    });

    document.getElementById("close-modal").onclick = () => {
        document.getElementById("change-pw-modal").classList.add("hidden");
    };

    document.getElementById("change-pw-form").onsubmit = async (e) => {
        e.preventDefault();
        const current_password = document.getElementById("cur-pw").value;
        const new_password = document.getElementById("new-pw").value;

        try {
            const response = await fetch("/users/me/password", {
                method: "PATCH",
                headers: { 
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ current_password, new_password })
            });
            if (response.ok) {
                alert("Password updated successfully!");
                document.getElementById("close-modal").click();
                document.getElementById("change-pw-form").reset();
            } else {
                const err = await response.json();
                alert(err.detail);
            }
        } catch (err) {
            alert("Failed to update password");
        }
    };
}

// UI state management
function showAuth() {
    authView.classList.remove("hidden");
    dashboardView.classList.add("hidden");
    lucide.createIcons();
}

async function showDashboard(user) {
    currentUser = user;
    authView.classList.add("hidden");
    dashboardView.classList.remove("hidden");
    
    const roleBadge = document.getElementById("user-role-badge");
    roleBadge.innerText = user.role.charAt(0).toUpperCase() + user.role.slice(1);
    roleBadge.className = `badge ${user.role}`;
    
    // Show nav tabs for admins and analysts
    if (user.role === 'admin' || user.role === 'analyst') {
        navTabs.classList.remove("hidden");
        // Update tab header based on role
        tabAdmin.innerHTML = `<i data-lucide="${user.role === 'admin' ? 'shield' : 'pie-chart'}"></i> ${user.role === 'admin' ? 'Admin' : 'Analyst'} Console`;
        document.querySelector("#admin-dashboard h3").innerText = `${user.role === 'admin' ? 'User' : 'Transaction'} Management`;
    } else {
        navTabs.classList.add("hidden");
    }

    const actionForm = document.querySelector(".actions");
    if (user.role === 'analyst') {
        actionForm.classList.add("hidden");
    } else {
        actionForm.classList.remove("hidden");
    }
    
    if (user.role === 'admin' || user.role === 'analyst') {
        document.getElementById("user-filter-group").classList.remove("hidden");
        await populateUserDropdown();
    }
    
    await updateSummary();
    fetchTransactions();
    lucide.createIcons();
}

// Auth Logic
let isLogin = true;

loginTab.onclick = () => {
    isLogin = true;
    loginTab.classList.add("active");
    registerTab.classList.remove("active");
    emailGroup.classList.add("hidden");
    roleGroup.classList.add("hidden");
    authSubmit.querySelector("span").innerText = "Sign In";
};

registerTab.onclick = () => {
    isLogin = false;
    registerTab.classList.add("active");
    loginTab.classList.remove("active");
    emailGroup.classList.remove("hidden");
    roleGroup.classList.remove("hidden");
    authSubmit.querySelector("span").innerText = "Create Account";
};

authForm.onsubmit = async (e) => {
    e.preventDefault();
    authError.innerText = "";
    
    const username = document.getElementById("username").value;
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    
    try {
        if (isLogin) {
            const formData = new FormData();
            formData.append("username", username);
            formData.append("password", password);
            
            const response = await fetch("/login", {
                method: "POST",
                body: formData
            });
            
            if (!response.ok) throw new Error("Invalid username or password");
            const data = await response.json();
            token = data.access_token;
            localStorage.setItem("token", token);
            const user = await fetchCurrentUser();
            await showDashboard(user);
        } else {
            const role = document.getElementById("role").value;
            
            const response = await fetch("/users", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, email, password, role })
            });
            
            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || "Registration failed");
            }
            alert("Registration successful! Please login.");
            loginTab.click();
        }
    } catch (err) {
        authError.innerText = err.message;
    }
};

logoutBtn.onclick = () => {
    localStorage.removeItem("token");
    token = null;
    showAuth();
};

async function populateUserDropdown() {
    const userSelect = document.getElementById("filter-user");
    if (!userSelect) return;
    
    try {
        const response = await fetch("/users", {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (!response.ok) return;
        const users = await response.json();
        
        userSelect.innerHTML = '<option value="">All Users</option>';
        users.forEach(u => {
            const opt = document.createElement("option");
            opt.value = u.id;
            opt.textContent = `${u.username} (${u.role})`;
            userSelect.appendChild(opt);
        });
        
        userSelect.onchange = () => fetchTransactions();
    } catch (err) {}
}

async function fetchCurrentUser() {
    try {
        const response = await fetch("/users/me", {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (!response.ok) return null;
        return await response.json();
    } catch (err) { return null; }
}

// Dashboard Data
async function updateSummary() {
    try {
        const isGlobal = currentUser.role === 'admin' || currentUser.role === 'analyst';
        const response = await fetch(`/summary/all?is_global=${isGlobal}`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (!response.ok) return;
        const data = await response.json();
        
        document.getElementById("total-balance").innerText = formatCurrency(data.balance);
        document.getElementById("total-income").innerText = `+${formatCurrency(data.total_income)}`;
        document.getElementById("total-expense").innerText = `-${formatCurrency(data.total_expense)}`;
        document.getElementById("debt-investment").innerText = `${formatCurrency(data.total_debt)} / ${formatCurrency(data.total_investment)}`;
        
        renderChart(data.category_breakdown);
    } catch (err) {}
}

function renderChart(breakdown) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    if (categoryChart) categoryChart.destroy();
    
    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(breakdown),
            datasets: [{
                data: Object.values(breakdown),
                backgroundColor: ['#6366f1', '#10b981', '#ef4444', '#0ea5e9', '#f59e0b', '#8b5cf6'],
                hoverOffset: 15,
                borderWidth: 0
            }]
        },
        options: {
            cutout: '75%',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#94a3b8', usePointStyle: true, font: { weight: '600' } } }
            }
        }
    });
}

async function fetchTransactions() {
    const filterType = document.getElementById("filter-type").value;
    const sortVal = document.getElementById("sort-options").value;
    const [sort_by, sort_dir] = sortVal.split(":");
    const isGlobal = currentUser.role === 'admin' || currentUser.role === 'analyst';
    const selectedUserId = document.getElementById("filter-user")?.value || "";
    
    let url = `/transactions/?limit=50&sort_by=${sort_by}&sort_dir=${sort_dir}&is_global=${isGlobal}`;
    if (selectedUserId) url += `&user_id=${selectedUserId}`;
    if (filterType) url += `&transaction_type=${filterType}`;
    
    try {
        const response = await fetch(url, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const data = await response.json();
        renderTransactions(data);
    } catch (err) {}
}

function renderTransactions(transactions) {
    const tbody = document.querySelector("#transaction-table tbody");
    tbody.innerHTML = "";
    
    transactions.forEach(t => {
        const tr = document.createElement("tr");
        tr.className = "animate-in";
        if (t.is_deleted) tr.classList.add("soft-deleted");
        
        const dateStr = new Date(t.date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
        
        tr.innerHTML = `
            <td><div class="date-chip">${dateStr}</div></td>
            <td>
                <div class="user-info">
                    <div class="avatar-xs">${t.owner_username ? t.owner_username[0].toUpperCase() : '?'}</div>
                    <span>${t.owner_username || 'System'}</span>
                </div>
            </td>
            <td><span class="cat-tag">${t.category}</span></td>
            <td><span class="badge ${t.type}">${t.type}</span></td>
            <td class="${t.type === 'income' ? 'income' : 'expense'}" style="font-weight:700">
                ${t.type === 'income' ? '+' : '-'}${formatCurrency(t.amount)}
            </td>
            <td>
                ${t.is_deleted ? 
                    `<span class="deleted-msg" title="Deleted by ${t.deleted_by_username}">
                        <i data-lucide="info" style="width:14px"></i> Deleted
                    </span>` : 
                    (currentUser.role === 'admin' ? `
                        <button onclick="deleteTransaction(${t.id})" class="btn-icon" style="border:none; color:var(--expense)">
                            <i data-lucide="trash-2" style="width:18px"></i>
                        </button>` : '<i data-lucide="lock" style="width:14px; opacity:0.3"></i>')
                }
            </td>
        `;
        tbody.appendChild(tr);
    });
    lucide.createIcons();
}

async function deleteTransaction(id) {
    if (!confirm("Remove this entry permanently?")) return;
    try {
        const response = await fetch(`/transactions/${id}`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (response.ok) { await fetchTransactions(); await updateSummary(); }
    } catch (err) {}
}

// Admin Logic
async function fetchAdminUsers() {
    try {
        const response = await fetch("/admin/users", {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (!response.ok) return;
        const users = await response.json();
        
        document.getElementById("admin-total-users").innerText = users.length;
        const totalTx = users.reduce((acc, u) => acc + u.transaction_count, 0);
        document.getElementById("admin-total-tx").innerText = totalTx;
        
        const tbody = document.querySelector("#admin-user-table tbody");
        tbody.innerHTML = "";
        
        users.forEach(u => {
            const tr = document.createElement("tr");
            tr.className = "animate-in";
            tr.innerHTML = `
                <td>
                    <div class="user-cell">
                        <div class="avatar">${u.username.charAt(0).toUpperCase()}</div>
                        <div>
                            <strong>${u.username}</strong>
                            <p style="font-size:0.75rem; color:var(--text-muted)">${u.email || 'No email'}</p>
                        </div>
                    </div>
                </td>
                <td><span class="badge ${u.role}">${u.role}</span></td>
                <td>${u.transaction_count}</td>
                <td>
                    <span class="income">+${formatCurrency(u.total_earned)}</span><br>
                    <span class="expense">-${formatCurrency(u.total_spent)}</span>
                </td>
                <td>
                    <button onclick="viewUserHistory(${u.id}, '${u.username}')" class="btn-primary" style="padding: 6px 12px; font-size: 0.75rem;">
                        View History
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {}
}

async function viewUserHistory(userId, username) {
    try {
        const response = await fetch(`/admin/users/${userId}/transactions`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        if (!response.ok) return;
        const data = await response.json();
        
        // Temporarily switch back to dashboard view but showing THIS data
        tabDashboard.click();
        document.querySelector("#transaction-table tbody").innerHTML = "";
        
        data.forEach(t => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${new Date(t.date).toLocaleDateString()}</td>
                <td>${t.category} (${username})</td>
                <td><span class="badge ${t.type}">${t.type}</span></td>
                <td class="${t.type === 'income' ? 'income' : 'expense'}">${formatCurrency(t.amount)}</td>
                <td><i data-lucide="eye" style="width:14px; opacity:0.3"></i></td>
            `;
            document.querySelector("#transaction-table tbody").appendChild(tr);
        });
        alert(`Now viewing history for user: ${username}`);
        lucide.createIcons();
    } catch (err) {}
}

const tForm = document.getElementById("transaction-form");
tForm.onsubmit = async (e) => {
    e.preventDefault();
    const payload = {
        amount: document.getElementById("t-amount").value,
        type: document.getElementById("t-type").value,
        category: document.getElementById("t-category").value,
        description: document.getElementById("t-desc").value
    };
    
    try {
        const response = await fetch("/transactions/", {
            method: "POST",
            headers: { "Content-Type": "application/json", "Authorization": `Bearer ${token}` },
            body: JSON.stringify(payload)
        });
        if (response.ok) { tForm.reset(); await fetchTransactions(); await updateSummary(); }
        else { 
            const err = await response.json();
            alert(err.detail || "Transaction failed. Please check your inputs."); 
        }
    } catch (err) {}
};

document.getElementById("filter-type").onchange = fetchTransactions;
document.getElementById("sort-options").onchange = fetchTransactions;

function formatCurrency(amt) {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(amt);
}

init();
