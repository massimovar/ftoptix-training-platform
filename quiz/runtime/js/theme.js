// Colour theme. Loaded in the head, so every page is drawn once and in the right colours.
(() => {
  const root = document.documentElement;
  const system = matchMedia('(prefers-color-scheme: dark)');
  let choice = 'auto'; // 'light', 'dark' or 'auto' (follow the system)

  function apply() {
    try { choice = localStorage.getItem('quiz-theme') || 'auto'; } catch { /* storage blocked */ }
    root.dataset.theme = choice !== 'auto' ? choice : system.matches ? 'dark' : 'light';
    document.querySelectorAll('[data-theme-choice]').forEach(button => button.setAttribute('aria-pressed', button.dataset.themeChoice === choice));
  }
  document.addEventListener('click', event => {
    const button = event.target.closest('[data-theme-choice]');
    if (!button) return;
    choice = button.dataset.themeChoice;
    try { localStorage.setItem('quiz-theme', choice); } catch { /* storage blocked */ }
    apply();
  });
  system.addEventListener('change', apply);
  addEventListener('DOMContentLoaded', apply); // the theme buttons now exist
  addEventListener('pageshow', apply); // page brought back by the Back button, as it was left
  addEventListener('storage', apply); // theme changed in another tab
  apply();
})();
