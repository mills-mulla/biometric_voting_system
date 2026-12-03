/* BVS — global JS */

// Nav shadow on scroll
(function () {
  const nav = document.querySelector('.nav');
  if (!nav) return;
  const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 8);
  window.addEventListener('scroll', onScroll, { passive: true });
})();

// Auto-dismiss alerts after 6 s
(function () {
  document.querySelectorAll('.alert').forEach(el => {
    setTimeout(() => {
      el.style.transition = 'opacity .4s';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 400);
    }, 6000);
  });
})();

// Candidate card — keep selected state in sync with radio
(function () {
  document.querySelectorAll('.candidate-card input[type="radio"]').forEach(radio => {
    // Set initial state
    if (radio.checked) radio.closest('.candidate-card').classList.add('selected');
    radio.addEventListener('change', function () {
      const name = this.name;
      document.querySelectorAll(`input[name="${name}"]`).forEach(r => {
        r.closest('.candidate-card').classList.toggle('selected', r.checked);
      });
    });
  });
})();
