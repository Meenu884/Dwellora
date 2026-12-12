/* Shared helpers, navigation, auth state, favorites and public pages. */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const App = { user: null, favs: [] };

function toast(msg, type = '') {
  let box = $('.toast-box'); if (!box) { box = document.createElement('div'); box.className = 'toast-box'; box.setAttribute('role', 'status'); document.body.append(box); }
  const t = document.createElement('div'); t.className = 'toast ' + type; t.textContent = msg; box.append(t); setTimeout(() => t.remove(), 3500);
}
function showErrors(form, details) {
  $$('.field', form).forEach((f) => { f.classList.remove('invalid'); const e = $('.err', f); if (e) e.textContent = ''; });
  Object.entries(details || {}).forEach(([k, m]) => {
    const inp = form.elements[k]; const f = inp && inp.closest ? inp.closest('.field') : null;
    if (f) { f.classList.add('invalid'); const e = $('.err', f); if (e) e.textContent = m; }
  });
}
function setAlert(el, msg, type) { if (!el) return; el.className = 'alert ' + type; el.textContent = msg; el.hidden = !msg; }
const inr = (n) => '₹' + Number(n).toLocaleString('en-IN');
const lakh = (n) => '₹' + Number(n).toLocaleString('en-IN') + ' lakh';

App.ready = (async () => {
  try { const r = await API.get('/api/me'); App.user = r.user; API.csrf = r.csrf; } catch (e) { App.user = null; }
  if (App.user) { try { App.favs = (await API.get('/api/favorites')).favorites; } catch (e) { App.favs = []; } }
  renderNavAuth();
})();

function renderNavAuth() {
  const box = $('#nav-cta'); if (!box) return;
  if (App.user) {
    box.innerHTML = '<a class="btn ghost sm hide-sm" href="dashboard.html">Dashboard</a><button class="btn sm" id="nav-logout" type="button">Logout</button>';
    $('#nav-logout').onclick = logout;
  } else {
    box.innerHTML = '<a class="btn ghost sm hide-sm" href="login.html">Sign In</a><a class="btn sm" href="register.html">Get Started</a>';
  }
}
async function logout() {
  try { await API.post('/api/logout'); } catch (e) { /* ignore */ }
  App.user = null; API.csrf = null; location.href = 'index.html';
}

/* ---- favorites ---- */
const findFav = (type, id) => App.favs.find((f) => f.item_type === type && f.item_id === id);
async function toggleFav(btn) {
  if (!App.user) { toast('Please sign in to save favorites.', 'bad'); setTimeout(() => (location.href = 'login.html'), 900); return; }
  const type = btn.dataset.type, id = Number(btn.dataset.id), ex = findFav(type, id);
  try {
    if (ex) { await API.del('/api/favorites/' + ex.id); App.favs = App.favs.filter((f) => f !== ex); toast('Removed from favorites.'); }
    else { const r = await API.post('/api/favorites', { item_type: type, item_id: id }); App.favs.push(r.favorite); toast('Saved to favorites.'); }
    $$(`.fav-btn[data-type="${type}"][data-id="${id}"]`).forEach(paintFav);
  } catch (e) { toast(e.message, 'bad'); }
}
function paintFav(b) { const on = !!findFav(b.dataset.type, Number(b.dataset.id)); b.classList.toggle('on', on); b.textContent = on ? '♥ Saved' : '♡ Save'; b.setAttribute('aria-pressed', on); }
function favBtn(type, id) { return `<button class="fav-btn" type="button" data-type="${type}" data-id="${id}" aria-pressed="false">♡ Save</button>`; }
document.addEventListener('click', (e) => { const b = e.target.closest('.fav-btn'); if (b) toggleFav(b); });
function paintAllFavs() { $$('.fav-btn').forEach(paintFav); }

/* ---- card renderers (shared) ---- */
function designCard(d) {
  return `<article class="card"><img loading="lazy" src="${esc(d.image)}" alt="${esc(d.title)} - illustrative preview" width="800" height="500">
  <div class="card-body"><span class="badge">${esc(d.category)}</span><h3>${esc(d.title)}</h3><p>${esc(d.description)}</p>
  <div class="meta"><span>🛏 ${d.bedrooms} BR</span><span>📐 ${d.area_sqft} sq ft</span><span>💰 ~${lakh(d.budget_lakh)}</span></div>
  <div class="card-actions"><button class="btn sm ghost" data-detail="${d.id}" type="button">View details</button>${favBtn('design', d.id)}</div></div></article>`;
}
function floorplanCard(f) {
  return `<article class="card"><img loading="lazy" src="${esc(f.image)}" alt="Sample floor plan diagram for ${esc(f.title)}" width="800" height="500">
  <div class="card-body"><span class="badge green">${esc(f.category)}</span><h3>${esc(f.title)}</h3><p>${esc(f.description)}</p>
  <div class="meta"><span>🛏 ${f.bedrooms}</span><span>🛁 ${f.bathrooms}</span><span>🏢 ${f.floors} floor(s)</span><span>🚗 ${f.parking ? 'Parking' : 'No parking'}</span></div>
  <div class="meta"><span>Plot ${f.plot_width}×${f.plot_length} ft (${f.plot_area} sq ft)</span><span>Built-up ${f.built_up} sq ft</span><span>~${lakh(f.budget_lakh)}</span></div>
  <div class="card-actions">${favBtn('floorplan', f.id)}</div></div></article>`;
}
function materialCard(m) {
  return `<article class="card"><div class="swatch" data-color="${esc(m.swatch)}" role="img" aria-label="Colour swatch for ${esc(m.name)}"></div>
  <div class="card-body"><span class="badge">${esc(m.category)}</span><h3>${esc(m.name)}</h3><p>${esc(m.description)}</p><p><strong>Best for:</strong> ${esc(m.best_for)}</p>
  <div class="card-actions">${favBtn('material', m.id)}<a class="btn sm ghost" href="https://materialdepot.in/" target="_blank" rel="noopener noreferrer">Material Depot ↗</a></div></div></article>`;
}
function paintSwatches(root = document) { $$('.swatch[data-color]', root).forEach((s) => (s.style.background = s.dataset.color)); }
function renderBrief(b) {
  const li = (a) => a.map((x) => `<li>${esc(x)}</li>`).join('');
  return `<div class="brief"><h2>${esc(b.title)}</h2><p>${esc(b.summary)}</p>
  <h3>Plot &amp; built-up estimate</h3><ul><li>Plot area: ${b.plot.area_sqft.toLocaleString('en-IN')} sq ft</li><li>Assumed ground coverage: ${b.plot.assumed_coverage_percent}%</li><li>Estimated footprint: ${b.plot.estimated_footprint_sqft} sq ft</li><li>Estimated built-up area: ${b.plot.estimated_built_up_sqft} sq ft</li></ul>
  <h3>Rooms</h3><ul>${b.rooms.map((r) => `<li>${esc(r.item)}: ${esc(r.value)}</li>`).join('')}</ul>
  <h3>Style</h3><ul><li>Architecture: ${esc(b.style.architecture)}</li><li>Interior: ${esc(b.style.interior)}</li></ul>
  <h3>Budget (INR)</h3><ul><li>Total: ${esc(b.budget.total)}</li><li>Construction: ${esc(b.budget.construction)} (≈ ${esc(b.budget.construction_per_sqft)} per built-up sq ft)</li><li>Interior: ${esc(b.budget.interior)}</li><li>Contingency &amp; other: ${esc(b.budget.contingency_and_other)}</li></ul>
  <h3>Recommendations</h3><ul>${li(b.recommendations)}</ul><h3>Points to watch</h3><ul>${li(b.risks)}</ul><h3>Suggested next steps</h3><ol>${li(b.next_steps)}</ol>
  <p class="disc"><strong>Important:</strong> ${esc(b.disclaimer)}</p><p><small>Generated ${esc(b.generated_at)}</small></p></div>`;
}

/* ---- nav, reveal ---- */
document.addEventListener('DOMContentLoaded', () => {
  const btn = $('.menu-btn'), nav = $('.nav-links');
  if (btn) btn.onclick = () => { const o = nav.classList.toggle('open'); btn.setAttribute('aria-expanded', o); };
  const page = document.body.dataset.page;
  $$('.nav-links a').forEach((a) => { if (a.dataset.page === page) a.classList.add('active'); });
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('show'); io.unobserve(e.target); } }), { threshold: .1 }) : null;
  $$('.reveal').forEach((el) => (io ? io.observe(el) : el.classList.add('show')));
  const init = { home: initHome, explore: initExplore, materials: initMaterials, tools: initTools, contact: initContact }[page];
  if (init) init();
});

/* ---- Home ---- */
const GALLERY = [['Exterior architecture', 'exterior'], ['Interior design', 'interior'], ['Living room', 'living'], ['Bedroom', 'bedroom'], ['Kitchen', 'kitchen'], ['Bathroom', 'bathroom'], ['Garden', 'garden'], ['Landscape', 'landscape']];
async function initHome() {
  const g = $('#gallery');
  g.innerHTML = GALLERY.map(([n, k]) => `<figure><img loading="lazy" src="assets/images/gallery-${k}.svg" alt="${n} - static illustrative preview" width="800" height="600"><figcaption>${n}</figcaption></figure>`).join('');
  try { const r = await API.get('/api/designs'); $('#featured').innerHTML = r.designs.slice(0, 6).map(designCard).join(''); await App.ready; paintAllFavs(); bindDetails(r.designs); } catch (e) { $('#featured').innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
}

/* ---- Explore designs ---- */
async function initExplore() {
  const grid = $('#design-grid'), chips = $('#chips'), search = $('#search'); let cat = '', timer;
  async function load() {
    const qs = new URLSearchParams(); if (cat) qs.set('category', cat); if (search.value.trim()) qs.set('q', search.value.trim());
    try {
      const r = await API.get('/api/designs?' + qs);
      if (!chips.children.length) { chips.innerHTML = ['All', ...r.categories].map((c, i) => `<button type="button" class="chip${i ? '' : ' on'}" data-cat="${i ? esc(c) : ''}">${esc(c)}</button>`).join(''); }
      grid.innerHTML = r.designs.length ? r.designs.map(designCard).join('') : '<div class="empty">No designs match your search.</div>';
      await App.ready; paintAllFavs(); bindDetails(r.designs);
    } catch (e) { grid.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  }
  chips.onclick = (e) => { const c = e.target.closest('.chip'); if (!c) return; cat = c.dataset.cat; $$('.chip', chips).forEach((x) => x.classList.toggle('on', x === c)); load(); };
  search.oninput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  load();
}
function bindDetails(list) {
  $$('[data-detail]').forEach((b) => (b.onclick = () => {
    const d = list.find((x) => x.id === Number(b.dataset.detail)); if (!d) return; const dlg = $('#detail');
    $('#detail-body').innerHTML = `<img src="${esc(d.image)}" alt="${esc(d.title)} - illustrative preview"><span class="badge">${esc(d.category)}</span><h2>${esc(d.title)}</h2><p>${esc(d.description)}</p>
      <ul><li>Bedrooms: ${d.bedrooms}</li><li>Typical built-up area: ${d.area_sqft} sq ft</li><li>Indicative budget: ${lakh(d.budget_lakh)}</li></ul><p><small>Images are illustrative previews. Budgets are indicative only.</small></p>
      <div class="card-actions">${favBtn('design', d.id)}<button class="btn sm" id="dlg-close" type="button">Close</button></div>`;
    paintAllFavs(); $('#dlg-close').onclick = () => dlg.close(); dlg.showModal();
  }));
}

/* ---- Materials ---- */
async function initMaterials() {
  const grid = $('#mat-grid'), chips = $('#chips'), search = $('#search'); let cat = '', timer;
  async function load() {
    const qs = new URLSearchParams(); if (cat) qs.set('category', cat); if (search.value.trim()) qs.set('q', search.value.trim());
    try {
      const r = await API.get('/api/materials?' + qs);
      if (!chips.children.length) chips.innerHTML = ['All', ...r.categories].map((c, i) => `<button type="button" class="chip${i ? '' : ' on'}" data-cat="${i ? esc(c) : ''}">${esc(c)}</button>`).join('');
      grid.innerHTML = r.materials.length ? r.materials.map(materialCard).join('') : '<div class="empty">No materials match your search.</div>';
      paintSwatches(grid); await App.ready; paintAllFavs();
    } catch (e) { grid.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
  }
  chips.onclick = (e) => { const c = e.target.closest('.chip'); if (!c) return; cat = c.dataset.cat; $$('.chip', chips).forEach((x) => x.classList.toggle('on', x === c)); load(); };
  search.oninput = () => { clearTimeout(timer); timer = setTimeout(load, 250); };
  load();
}

/* ---- AI tools directory (external links only; no API integration is claimed) ---- */
const TOOLS = [
  { key: 'planfinder', name: 'PlanFinder', url: 'https://planfinder.xyz/', purpose: 'Discover floor plan ideas.', desc: 'An external website for browsing floor plan ideas. Dwellora links out only; it does not call PlanFinder.' },
  { key: 'lexica', name: 'Lexica AI', url: 'https://lexica.art/', purpose: 'Explore AI-generated architectural inspiration.', desc: 'Search and browse AI-generated images for architectural mood boards.' },
  { key: 'arko', name: 'Arko AI', url: 'https://arko.ai/', purpose: 'Explore AI architectural rendering.', desc: 'An external AI rendering service for turning sketches and models into visuals.' },
  { key: 'hypar', name: 'Hypar', url: 'https://hypar.io/', purpose: 'Computational building design workflows.', desc: 'A platform for automated, computational building design workflows.' },
  { key: 'materialdepot', name: 'Material Depot', url: 'https://materialdepot.in/', purpose: 'Explore building and interior materials.', desc: 'An Indian marketplace for building and interior materials.' },
];
function initTools() {
  $('#tool-grid').innerHTML = TOOLS.map((t) => `<article class="card"><div class="logo-tile"><img loading="lazy" src="assets/logos/${t.key}.svg" alt="${esc(t.name)} logo mark" width="72" height="72"></div>
  <div class="card-body"><span class="badge">External website</span><h3>${esc(t.name)}</h3><p><strong>${esc(t.purpose)}</strong></p><p>${esc(t.desc)}</p><p><small>${esc(t.url)}</small></p>
  <div class="card-actions"><a class="btn sm" href="${esc(t.url)}" target="_blank" rel="noopener noreferrer">Explore Tool ↗</a></div></div></article>`).join('');
}

/* ---- Contact ---- */
function initContact() {
  const form = $('#contact-form'), out = $('#contact-alert'); const emailRe = /^[^\s@]+@[^\s@]+\.[A-Za-z]{2,}$/;
  App.ready.then(() => { if (App.user) { form.full_name.value = App.user.full_name; form.email.value = App.user.email; form.phone.value = App.user.phone || ''; form.location.value = App.user.location || ''; } });
  form.addEventListener('submit', async (e) => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(form)); const errs = {};
    if (d.full_name.trim().length < 2) errs.full_name = 'Please enter your full name.';
    if (!emailRe.test(d.email.trim())) errs.email = 'Enter a valid email address.';
    if (d.phone && !/^[0-9+\-\s()]{7,20}$/.test(d.phone)) errs.phone = 'Enter a valid phone number.';
    if (d.message.trim().length < 10) errs.message = 'Message must be at least 10 characters.';
    showErrors(form, errs); if (Object.keys(errs).length) { setAlert(out, 'Please fix the errors below.', 'bad'); return; }
    const btn = $('button[type=submit]', form); btn.disabled = true;
    try { const r = await API.post('/api/contact', d); setAlert(out, r.message, 'ok'); form.reset(); }
    catch (er) { showErrors(form, er.details); setAlert(out, er.message, 'bad'); } finally { btn.disabled = false; }
  });
}
