// Student Placement Management System - Dual Theme Switcher & Smooth Animations

window.__spmsCharts = window.__spmsCharts || [];

function getActiveTheme() {
  return document.documentElement.getAttribute('data-bs-theme') === 'light' ? 'light' : 'dark';
}

function applyChartTheme(theme) {
  if (typeof Chart === 'undefined') return;
  const isLight = theme === 'light';
  const textColor = isLight ? '#334155' : '#cbd5e1';
  const gridColor = isLight ? 'rgba(15, 23, 42, 0.08)' : 'rgba(148, 163, 184, 0.14)';

  Chart.defaults.color = textColor;
  Chart.defaults.borderColor = gridColor;
  Chart.defaults.plugins.legend.labels.color = textColor;
  Chart.defaults.plugins.tooltip.backgroundColor = isLight ? 'rgba(15, 23, 42, 0.92)' : 'rgba(15, 23, 42, 0.95)';
  Chart.defaults.plugins.tooltip.titleColor = '#f8fafc';
  Chart.defaults.plugins.tooltip.bodyColor = '#e2e8f0';
  Chart.defaults.plugins.tooltip.borderColor = 'rgba(56, 189, 248, 0.35)';
  Chart.defaults.plugins.tooltip.borderWidth = 1;

  window.__spmsCharts.forEach((chart) => {
    if (chart.options?.plugins?.legend?.labels) {
      chart.options.plugins.legend.labels.color = textColor;
    }
    if (chart.options?.scales) {
      Object.values(chart.options.scales).forEach((scale) => {
        if (scale.ticks) scale.ticks.color = textColor;
        if (scale.grid) scale.grid.color = gridColor;
      });
    }
    chart.update('none');
  });
}

function syncThemeToggleUI(theme, animateIcon = false) {
  const icon = document.getElementById('themeToggleIcon');
  const text = document.getElementById('themeToggleText');
  if (!icon || !text) return;

  if (theme === 'light') {
    icon.className = 'bi bi-moon-stars-fill theme-toggle-icon';
    text.textContent = 'Dark';
  } else {
    icon.className = 'bi bi-sun-fill theme-toggle-icon text-warning';
    text.textContent = 'Light';
  }

  if (animateIcon) {
    icon.classList.remove('spms-icon-pop');
    void icon.offsetWidth; // trigger reflow for replay
    icon.classList.add('spms-icon-pop');
  }
}

// Initialize Chart.js theme defaults before inline chart scripts execute
applyChartTheme(getActiveTheme());

document.addEventListener('DOMContentLoaded', () => {
  const toggleBtn = document.getElementById('themeToggleBtn');
  syncThemeToggleUI(getActiveTheme(), false);

  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const nextTheme = getActiveTheme() === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-bs-theme', nextTheme);
      try {
        localStorage.setItem('spms-theme', nextTheme);
      } catch (e) {
        // Ignore storage errors in restricted browsing modes
      }
      syncThemeToggleUI(nextTheme, true);
      applyChartTheme(nextTheme);
    });
  }

  // Staggered smooth fade-in animation for cards and stat tiles
  const animatedCards = document.querySelectorAll('.stat-card, .card-modern');
  animatedCards.forEach((card, index) => {
    card.classList.add('spms-animate-in');
    card.style.animationDelay = `${Math.min(index * 55, 385)}ms`;
  });

  // Staggered sidebar nav link entrance
  document.querySelectorAll('.sidebar .nav-link').forEach((link, index) => {
    link.style.animationDelay = `${Math.min(index * 35, 280)}ms`;
  });

  // Smooth count-up animation for integer KPI numbers
  document.querySelectorAll('.stat-card .fs-2.fw-bold').forEach((el) => {
    const raw = el.textContent.trim();
    if (!/^\d+$/.test(raw)) return;
    const target = parseInt(raw, 10);
    if (target <= 0) return;

    const duration = 600;
    const startTime = performance.now();
    const step = (now) => {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = Math.round(target * eased).toString();
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        el.textContent = target.toString();
      }
    };
    requestAnimationFrame(step);
  });

  // Auto-dismiss info/success alerts after 6 seconds
  document.querySelectorAll('.alert-dismissible.auto-dismiss').forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
        bsAlert.close();
      }
    }, 6000);
  });

  // Confirm destructive actions
  document.querySelectorAll('[data-confirm]').forEach((btn) => {
    btn.addEventListener('click', (event) => {
      const msg = btn.getAttribute('data-confirm') || 'Are you sure you want to proceed?';
      if (!confirm(msg)) {
        event.preventDefault();
      }
    });
  });

  // Live client-side table search helper
  document.querySelectorAll('[data-table-filter]').forEach((input) => {
    const targetSelector = input.getAttribute('data-table-filter');
    const table = document.querySelector(targetSelector);
    if (!table) return;
    input.addEventListener('input', () => {
      const term = input.value.trim().toLowerCase();
      table.querySelectorAll('tbody tr').forEach((row) => {
        row.style.display = row.textContent.toLowerCase().includes(term) ? '' : 'none';
      });
    });
  });
});

/**
 * Helper to render a Chart.js chart cleanly with smooth animation and theme tracking.
 */
function renderSpmsChart(canvasId, config) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  config.options = config.options || {};
  config.options.animation = config.options.animation || { duration: 750, easing: 'easeOutQuart' };
  const chart = new Chart(el, config);
  window.__spmsCharts.push(chart);
  applyChartTheme(getActiveTheme());
  return chart;
}
