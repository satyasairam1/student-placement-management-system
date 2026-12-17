// Student Placement Management System - Frontend Helpers

document.addEventListener('DOMContentLoaded', () => {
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

  // Live client-side table search helper (for tables with data-table-filter)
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
 * Helper to render a Chart.js chart cleanly if canvas exists.
 */
function renderSpmsChart(canvasId, config) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === 'undefined') return null;
  return new Chart(el, config);
}
