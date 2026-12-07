// Progressive enhancement; all mutations also work without JavaScript.
document.addEventListener('submit', event => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  if (/\/(approve|return|submit)$/.test(form.action) && !window.confirm('Confirm this handover action?')) { event.preventDefault(); return; }
  if (form.method.toLowerCase() === 'post') {
    const button = form.querySelector('button');
    if (button) { button.disabled = true; button.textContent = 'Saving…'; }
  }
});
window.addEventListener('pageshow', event => { if (event.persisted) window.location.reload(); });
