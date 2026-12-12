/* Floor plan finder: sends requirements to the backend and renders matching sample plans. */
document.addEventListener('DOMContentLoaded', () => {
  const form = $('#fp-form'); if (!form) return; const grid = $('#fp-grid'), count = $('#fp-count'); let category = '';
  const CATS = ['All', '1 BHK', '2 BHK', '3 BHK', '4 BHK', 'Duplex', 'Villa'];
  $('#fp-chips').innerHTML = CATS.map((c, i) => `<button type="button" class="chip${i ? '' : ' on'}" data-cat="${i ? c : ''}">${c}</button>`).join('');
  $('#fp-chips').onclick = (e) => { const c = e.target.closest('.chip'); if (!c) return; category = c.dataset.cat; $$('#fp-chips .chip').forEach((x) => x.classList.toggle('on', x === c)); search(); };
  async function search() {
    const d = Object.fromEntries(new FormData(form)); const qs = new URLSearchParams(); const errs = {};
    for (const [k, v] of Object.entries(d)) { if (v === '' || v == null) continue; if (k !== 'parking' && Number(v) <= 0) { errs[k] = 'Must be greater than 0.'; continue; } qs.set(k, v); }
    if (form.parking.checked) qs.set('parking', '1'); else qs.delete('parking');
    if (category) qs.set('category', category);
    showErrors(form, errs); if (Object.keys(errs).length) { toast('Please correct the highlighted filters.', 'bad'); return; }
    grid.innerHTML = '<div class="empty">Searching…</div>';
    try {
      const r = await API.get('/api/floorplans?' + qs); count.textContent = `${r.floorplans.length} matching sample plan(s)`;
      grid.innerHTML = r.floorplans.length ? r.floorplans.map(floorplanCard).join('') : '<div class="empty">No sample plans match. Try a larger plot or budget, or explore PlanFinder below.</div>';
      await App.ready; paintAllFavs();
    } catch (e) { showErrors(form, e.details); grid.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  }
  form.addEventListener('submit', (e) => { e.preventDefault(); search(); });
  form.addEventListener('reset', () => setTimeout(() => { category = ''; $$('#fp-chips .chip').forEach((x, i) => x.classList.toggle('on', i === 0)); search(); }));
  search();
});
