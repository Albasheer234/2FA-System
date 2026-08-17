/**
 * 2FA System — Main JavaScript
 * Theme toggling · Sidebar (collapsible + mobile) · Form validation
 */

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initFormValidation();
});

/* ============================================================
   THEME  (dark / light)
   ============================================================ */
function initTheme() {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;

    const saved  = localStorage.getItem('theme');
    const sysDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const isDark  = saved === 'dark' || (!saved && sysDark);

    applyTheme(isDark);

    btn.addEventListener('click', () => {
        const dark = document.documentElement.getAttribute('data-theme') === 'dark';
        applyTheme(!dark);
        localStorage.setItem('theme', !dark ? 'dark' : 'light');
    });
}

function applyTheme(dark) {
    const btn = document.getElementById('theme-toggle');
    if (dark) {
        document.documentElement.setAttribute('data-theme', 'dark');
        if (btn) btn.textContent = '☀️';
    } else {
        document.documentElement.removeAttribute('data-theme');
        if (btn) btn.textContent = '🌙';
    }
}

/* ============================================================
   SIDEBAR  (desktop collapse ↔ expand  +  mobile slide)
   ============================================================ */
function initSidebar() {
    const sidebar        = document.getElementById('sidebar');
    const mainWrapper    = document.getElementById('main-wrapper');
    const desktopToggle  = document.getElementById('sidebar-toggle-btn');
    const mobileToggle   = document.getElementById('mobile-toggle');
    const overlay        = document.getElementById('sidebar-overlay');

    if (!sidebar) return;   // not on authenticated pages

    /* --- Restore desktop collapsed state --- */
    const isCollapsed = localStorage.getItem('sidebar') === 'collapsed';
    if (isCollapsed && window.innerWidth > 992) {
        sidebar.classList.add('collapsed');
        mainWrapper?.classList.add('collapsed');
    }

    /* --- Desktop: collapse / expand on toggle button --- */
    if (desktopToggle) {
        desktopToggle.addEventListener('click', () => {
            if (window.innerWidth <= 992) return; // handled by mobile toggle
            const collapsed = sidebar.classList.toggle('collapsed');
            mainWrapper?.classList.toggle('collapsed', collapsed);
            localStorage.setItem('sidebar', collapsed ? 'collapsed' : 'expanded');
        });
    }

    /* --- Mobile: open / close on hamburger --- */
    function openMobile()  {
        sidebar.classList.add('open');
        overlay?.classList.add('active');
        document.body.style.overflow = 'hidden'; // prevent background scroll
    }
    function closeMobile() {
        sidebar.classList.remove('open');
        overlay?.classList.remove('active');
        document.body.style.overflow = '';
    }

    if (mobileToggle) {
        mobileToggle.addEventListener('click', () => {
            sidebar.classList.contains('open') ? closeMobile() : openMobile();
        });
    }

    // Close when clicking overlay
    overlay?.addEventListener('click', closeMobile);

    // Close when clicking a nav link on mobile
    sidebar.querySelectorAll('.sidebar-link').forEach(link => {
        link.addEventListener('click', () => {
            if (window.innerWidth <= 992) closeMobile();
        });
    });

    // Re-evaluate on window resize
    window.addEventListener('resize', () => {
        if (window.innerWidth > 992) {
            closeMobile();
            // Restore desktop collapsed state if needed
            const c = localStorage.getItem('sidebar') === 'collapsed';
            sidebar.classList.toggle('collapsed', c);
            mainWrapper?.classList.toggle('collapsed', c);
        } else {
            // On mobile, never keep collapsed class
            sidebar.classList.remove('collapsed');
            mainWrapper?.classList.remove('collapsed');
        }
    });
}

/* ============================================================
   FORM VALIDATION
   ============================================================ */
function initFormValidation() {
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', e => {
            let valid = true;
            form.querySelectorAll('input[required]').forEach(input => {
                if (!input.value.trim()) {
                    showFieldError(input, 'This field is required');
                    valid = false;
                }
            });
            if (!valid) e.preventDefault();
        });
    });

    document.querySelectorAll('input[required]').forEach(input => {
        input.addEventListener('blur',  () => validateField(input));
        input.addEventListener('focus', () => clearFieldError(input));
    });

    // Password strength
    document.querySelectorAll('input[type="password"]').forEach(input => {
        input.addEventListener('input', () => checkPasswordStrength(input));
    });
}

function validateField(input) {
    const v = input.value.trim();
    if (!v) { showFieldError(input, 'This field is required'); return; }
    if (input.type === 'email' && !isEmail(v))  { showFieldError(input, 'Enter a valid email'); return; }
    if (input.type === 'password' && v.length < 8) { showFieldError(input, 'Password must be at least 8 characters'); return; }
    if (input.name === 'username' && v.length < 3) { showFieldError(input, 'Username must be at least 3 characters'); return; }
    clearFieldError(input);
}

function isEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); }

function checkPasswordStrength(input) {
    const bar = input.parentElement.querySelector('.password-strength');
    if (!bar) return;
    const p = input.value;
    let label = 'Weak', color = 'var(--color-danger)';
    if (p.length >= 8)  { label = 'Fair';   color = 'var(--color-warning)'; }
    if (p.length >= 12 && /[A-Z]/.test(p) && /[0-9]/.test(p)) { label = 'Strong'; color = 'var(--color-success)'; }
    bar.textContent = `Strength: ${label}`;
    bar.style.color = color;
}

function showFieldError(input, msg) {
    clearFieldError(input);
    const el = document.createElement('div');
    el.className = 'field-error';
    el.textContent = msg;
    el.style.cssText = 'color:var(--color-danger);font-size:0.8rem;margin-top:0.25rem;';
    input.style.borderColor = 'var(--color-danger)';
    input.parentElement.appendChild(el);
}
function clearFieldError(input) {
    input.parentElement.querySelector('.field-error')?.remove();
    input.style.borderColor = '';
}

/* ============================================================
   NOTIFICATIONS
   ============================================================ */
function showNotification(message, type = 'info') {
    const colors = { success:'var(--color-success)', error:'var(--color-danger)', info:'var(--color-primary)' };
    const el = document.createElement('div');
    el.textContent = message;
    el.style.cssText = `
        position:fixed; top:20px; right:20px;
        padding:0.85rem 1.4rem;
        background:${colors[type] || colors.info};
        color:#fff; border-radius:10px;
        z-index:9999; font-weight:600;
        box-shadow:0 8px 24px rgba(0,0,0,0.18);
        animation:slideInToast 0.3s ease;
    `;
    document.body.appendChild(el);
    setTimeout(() => {
        el.style.animation = 'slideOutToast 0.3s ease forwards';
        setTimeout(() => el.remove(), 320);
    }, 3000);
}

// Toast keyframes injected once
(function injectToastStyles() {
    const s = document.createElement('style');
    s.textContent = `
        @keyframes slideInToast  { from{transform:translateX(120%);opacity:0} to{transform:translateX(0);opacity:1} }
        @keyframes slideOutToast { from{transform:translateX(0);opacity:1}   to{transform:translateX(120%);opacity:0} }
    `;
    document.head.appendChild(s);
})();

/* ============================================================
   UTILITIES
   ============================================================ */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text)
        .then(() => showNotification('Copied!', 'success'))
        .catch(() => showNotification('Copy failed', 'error'));
}
