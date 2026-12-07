// Apply the stored theme before the first page paint; no server data changes.
(() => {
  const root = document.documentElement;
  const key = 'handover360-theme';
  const readTheme = () => {
    try { return localStorage.getItem(key) === 'light' ? 'light' : 'dark'; }
    catch (_) { return 'dark'; }
  };
  const applyTheme = (value) => {
    const light = value === 'light';
    root.dataset.theme = light ? 'light' : 'dark';
    document.querySelectorAll('[data-theme-toggle]').forEach(button => {
      button.setAttribute('aria-label', light ? 'Switch to dark mode' : 'Switch to light mode');
      button.setAttribute('aria-pressed', String(light));
      button.querySelector('.theme-label').textContent = light ? 'Dark mode' : 'Light mode';
    });
  };
  applyTheme(readTheme());
  document.addEventListener('DOMContentLoaded', () => applyTheme(readTheme()));
  document.addEventListener('click', event => {
    const button = event.target.closest?.('[data-theme-toggle]');
    if (!button) return;
    const next = root.dataset.theme === 'light' ? 'dark' : 'light';
    applyTheme(next);
    try { localStorage.setItem(key, next); } catch (_) {}
  });
  window.addEventListener('storage', event => {
    if (event.key === key) applyTheme(readTheme());
  });
})();
// Progressive enhancement; all mutations also work without JavaScript.
document.addEventListener('submit', event => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  if (/\/(approve|return|submit|finalize)$/.test(form.action)) {
    const message = form.querySelector('[name="acknowledge_missing"]') ? 'Approve this incomplete handover? Missing information will remain recorded.' : 'Confirm this handover action?';
    if (!window.confirm(message)) { event.preventDefault(); return; }
  }
  if (form.method.toLowerCase() === 'post') {
    const button = form.querySelector('button');
    if (button) { button.disabled = true; button.textContent = 'Saving…'; }
  }
});
window.addEventListener('pageshow', event => { if (event.persisted) window.location.reload(); });
