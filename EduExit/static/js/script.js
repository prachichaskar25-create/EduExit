// EduExit — Main JavaScript

document.addEventListener('DOMContentLoaded', function () {
  // Auto-dismiss alerts
  setTimeout(() => {
    document.querySelectorAll('.alert').forEach(a => fadeOut(a));
  }, 5000);

  document.querySelectorAll('.alert-close').forEach(btn => {
    btn.addEventListener('click', () => fadeOut(btn.closest('.alert')));
  });

  // Active sidebar link
  const path = window.location.pathname;
  document.querySelectorAll('.sidebar-nav a').forEach(link => {
    if (link.getAttribute('href') === path) {
      link.classList.add('active');
    }
  });

  // Confirm dangerous actions
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', function (e) {
      if (!confirm(this.dataset.confirm || 'Are you sure?')) {
        e.preventDefault();
      }
    });
  });
});

function fadeOut(el) {
  if (!el) return;
  el.style.transition = 'opacity 0.4s, transform 0.4s';
  el.style.opacity = '0';
  el.style.transform = 'translateX(20px)';
  setTimeout(() => el.remove(), 400);
}
