// Student Placement Management System - Dark Theme & Animation Helpers

// Configure Chart.js dark theme defaults
if (typeof Chart !== 'undefined') {
  Chart.defaults.color = '#cbd5e1';
  Chart.defaults.borderColor = 'rgba(148, 163, 184, 0.14)';
  Chart.defaults.plugins.legend.labels.color = '#cbd5e1';
  Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(15, 23, 42, 0.95)';
  Chart.defaults.plugins.tooltip.titleColor = '#f8fafc';
  Chart.defaults.plugins.tooltip.bodyColor = '#cbd5e1';
  Chart.defaults.plugins.tooltip.borderColor = 'rgba(56, 189, 248, 0.35)';
  Chart.defaults.plugins.tooltip.borderWidth = 1;
}

document.addEventListener('DOMContentLoaded', () => {
  // Staggered smooth fade-in animation for cards and stat tiles
  const animatedCards = document.querySelectorAll('.stat-card, .card-modern');
  animatedCards.forEach((card, index) => {
    card.classList.add('spms-animate-in');
    card.style.animationDelay = `${Math.min(index * 55, 380)}ms`;
  });

  // Smooth count-up animation for integer KPI numbers on dashboard cards
  document.querySelectorAll('.stat-card .fs-2.fw-bold').forEach((el) => {
    const raw = el.textContent.trim();
    if (!/^\d+$/.test(raw)) return;
    const target = parseInt(raw, 10);
    if (target <= 0) return;

    const duration = 550;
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
 * Helper to render a Chart.js chart cleanly with smooth animation.
 */
function renderSpmsChart(canvasId, config) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  config.options = config.options || {};
  config.options.animation = config.options.animation || { duration: 750, easing: 'easeOutQuart' };
  return new Chart(el, config);
}
