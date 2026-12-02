/**
 * Charity Donation Management System - Main JS
 * University of Narowal DBMS Project
 */

document.addEventListener('DOMContentLoaded', function () {
    // Smooth scrolling for internal anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const targetId = this.getAttribute('href');
            if (targetId && targetId !== '#') {
                const targetElement = document.querySelector(targetId);
                if (targetElement) {
                    e.preventDefault();
                    targetElement.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                    
                    // Close mobile navbar if open
                    const navbarCollapse = document.getElementById('navbarContent');
                    if (navbarCollapse && navbarCollapse.classList.contains('show')) {
                        const bsCollapse = bootstrap.Collapse.getInstance(navbarCollapse);
                        if (bsCollapse) {
                            bsCollapse.hide();
                        }
                    }
                }
            }
        });
    });

    // Dynamic navbar shadow on scroll
    const navbar = document.querySelector('.navbar-custom');
    if (navbar) {
        window.addEventListener('scroll', function () {
            if (window.scrollY > 50) {
                navbar.style.boxShadow = '0 6px 25px rgba(23, 107, 80, 0.12)';
            } else {
                navbar.style.boxShadow = '0 4px 20px rgba(23, 107, 80, 0.05)';
            }
        });
    }

    // Load live MySQL notifications on click when dropdown is lazily populated
    document.querySelectorAll('.notification-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            const menu = this.parentElement ? this.parentElement.querySelector('.dropdown-menu') : null;
            if (!menu) return;
            const listWrap = menu.querySelector('div[style*="overflow-y"]');
            if (!listWrap || listWrap.dataset.loaded === '1' || listWrap.querySelector('a.dropdown-item')) {
                return;
            }
            fetch('/api/notifications')
                .then(res => res.json())
                .then(data => {
                    if (!data.success || !data.notifications || data.notifications.length === 0) {
                        return;
                    }
                    listWrap.replaceChildren();
                    data.notifications.forEach(n => {
                        const a = document.createElement('a');
                        a.href = n.url;
                        a.className = 'dropdown-item py-2 px-3 border-bottom text-wrap';

                        const row = document.createElement('div');
                        row.className = 'd-flex align-items-start gap-2';

                        const icon = document.createElement('i');
                        icon.className = 'bi ' + n.icon + ' mt-1';

                        const body = document.createElement('div');
                        body.className = 'flex-grow-1';

                        const title = document.createElement('div');
                        title.className = 'fw-semibold small text-dark';
                        title.textContent = n.title;

                        const sub = document.createElement('div');
                        sub.className = 'text-muted';
                        sub.style.fontSize = '0.75rem';
                        sub.textContent = n.subtitle + ' • ' + n.date;

                        body.appendChild(title);
                        body.appendChild(sub);
                        row.appendChild(icon);
                        row.appendChild(body);
                        a.appendChild(row);
                        listWrap.appendChild(a);
                    });
                    const badge = menu.querySelector('.badge');
                    if (badge) badge.textContent = data.notifications.length + ' Alerts';
                    listWrap.dataset.loaded = '1';
                })
                .catch(() => {});
        });
    });
});
