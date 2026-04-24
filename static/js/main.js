/**
 * TurfBook – Main JavaScript
 * Handles: auto-dismiss alerts, form UX, responsive nav
 */

document.addEventListener('DOMContentLoaded', function () {

  // ── Auto-dismiss flash alerts after 5 seconds ──
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(function (alert) {
    setTimeout(function () {
      alert.style.transition = 'opacity .5s ease, transform .5s ease';
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-10px)';
      setTimeout(function () { alert.remove(); }, 500);
    }, 5000);
  });

  // ── Confirm delete actions ──
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(el.dataset.confirm)) {
        e.preventDefault();
      }
    });
  });

  // ── Active nav link highlighting ──
  const currentPath = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(function (link) {
    if (link.getAttribute('href') === currentPath) {
      link.style.color = 'var(--green)';
      link.style.fontWeight = '700';
    }
  });

  // ── Booking form: validate date is today or future ──
  const dateInput = document.getElementById('booking_date');
  if (dateInput) {
    const today = new Date().toISOString().split('T')[0];
    dateInput.setAttribute('min', today);
  }

  // ── Number input: prevent negative values ──
  document.querySelectorAll('input[type="number"]').forEach(function (input) {
    input.addEventListener('input', function () {
      if (this.value < 0) this.value = 0;
    });
  });

});
