/* Login, registration and password feedback. */
document.addEventListener('DOMContentLoaded', () => {
  const form = $('#auth-form'); if (!form) return; const mode = form.dataset.mode, out = $('#auth-alert');
  App.ready.then(() => { if (App.user) location.href = 'dashboard.html'; });
  const rules = (p) => [[p.length >= 8, 'at least 8 characters'], [/[a-z]/.test(p), 'a lowercase letter'], [/[A-Z]/.test(p), 'an uppercase letter'], [/\d/.test(p), 'a digit']];
  const pw = form.password, hint = $('#pw-hint');
  if (mode === 'register' && hint) pw.addEventListener('input', () => { const miss = rules(pw.value).filter((r) => !r[0]).map((r) => r[1]); hint.textContent = miss.length ? 'Needs ' + miss.join(', ') + '.' : 'Strong enough ✓'; });
  form.addEventListener('submit', async (e) => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(form)); const errs = {};
    if (!/^[^\s@]+@[^\s@]+\.[A-Za-z]{2,}$/.test(d.email.trim())) errs.email = 'Enter a valid email address.';
    if (mode === 'register') {
      if (d.full_name.trim().length < 2) errs.full_name = 'Please enter your full name.';
      const miss = rules(d.password).filter((r) => !r[0]); if (miss.length) errs.password = 'Password needs ' + miss.map((r) => r[1]).join(', ') + '.';
      if (d.password !== d.confirm) errs.confirm = 'Passwords do not match.';
    } else if (!d.password) errs.password = 'Password is required.';
    showErrors(form, errs); if (Object.keys(errs).length) { setAlert(out, 'Please fix the errors below.', 'bad'); return; }
    const btn = $('button[type=submit]', form); btn.disabled = true;
    try {
      delete d.confirm; const r = await API.post(mode === 'register' ? '/api/register' : '/api/login', d);
      API.csrf = r.csrf; setAlert(out, 'Success! Redirecting…', 'ok');
      const next = new URLSearchParams(location.search).get('next');
      location.href = next && /^[a-z\-]+\.html$/.test(next) ? next : 'dashboard.html';
    } catch (er) { showErrors(form, er.details); setAlert(out, er.message, 'bad'); btn.disabled = false; }
  });
});
