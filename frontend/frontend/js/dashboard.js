/* Personal dashboard: overview, projects CRUD, saved items, profile and settings. */
document.addEventListener('DOMContentLoaded', async () => {
  const root = $('#dash'); if (!root) return; await App.ready;
  if (!App.user) { location.href = 'login.html?next=dashboard.html'; return; }
  let projects = [];
  const VIEWS = ['overview', 'profile', 'projects', 'designs', 'plans', 'favorites', 'settings'];
  $('#welcome').textContent = 'Welcome back, ' + App.user.full_name.split(' ')[0] + '!';
  $('#side-logout').onclick = logout; $('#set-logout').onclick = logout;

  function route() {
    let v = location.hash.slice(1); if (!VIEWS.includes(v)) v = 'overview';
    VIEWS.forEach((n) => $('#v-' + n).classList.toggle('on', n === v)); $$('#side a').forEach((a) => a.classList.toggle('on', a.getAttribute('href') === '#' + v));
  }
  window.addEventListener('hashchange', route);

  const projRow = (p, full) => `<div class="proj"><div class="info"><strong>${esc(p.name)}</strong> <span class="badge">${esc(p.status)}</span><br><small>Updated ${esc(p.updated_at.slice(0, 10))}</small>
    <div class="bar" role="progressbar" aria-valuenow="${p.progress}" aria-valuemin="0" aria-valuemax="100"><i data-w="${p.progress}"></i></div><small>${p.progress}% planned</small></div>
    ${full ? `<div class="card-actions"><button class="btn sm ghost" data-act="view" data-id="${p.id}" type="button">View</button><a class="btn sm ghost" href="planner.html?id=${p.id}">Edit</a>
    <button class="btn sm ghost" data-act="rename" data-id="${p.id}" type="button">Rename</button><select data-act="status" data-id="${p.id}" aria-label="Status" class="inline-select">${['Draft', 'In progress', 'Completed'].map((s) => `<option${s === p.status ? ' selected' : ''}>${s}</option>`).join('')}</select>
    <button class="btn sm danger" data-act="delete" data-id="${p.id}" type="button">Delete</button></div>` : ''}</div>`;
  const fills = () => $$('.bar i[data-w]').forEach((i) => (i.style.width = i.dataset.w + '%'));

  function renderProjects() {
    $('#stat-projects').textContent = projects.length;
    const avg = projects.length ? Math.round(projects.reduce((a, p) => a + p.progress, 0) / projects.length) : 0;
    $('#stat-progress').textContent = avg + '%';
    $('#recent').innerHTML = projects.slice(0, 3).map((p) => projRow(p, false)).join('') || '<div class="empty">No projects yet. <a href="planner.html"><u>Start your first plan</u></a>.</div>';
    $('#project-list').innerHTML = projects.map((p) => projRow(p, true)).join('') || '<div class="empty">No projects yet.</div>'; fills();
  }
  function renderFavs() {
    const by = (t) => App.favs.filter((f) => f.item_type === t);
    $('#stat-favs').textContent = App.favs.length;
    const mk = (t, fn, el, msg) => { $(el).innerHTML = by(t).map((f) => fn(f.item)).join('') || `<div class="empty">${msg}</div>`; };
    mk('design', designCard, '#fav-designs', 'No saved designs yet. <a href="explore.html"><u>Explore designs</u></a>.');
    mk('floorplan', floorplanCard, '#fav-plans', 'No saved floor plans yet. <a href="floor-plans.html"><u>Find floor plans</u></a>.');
    $('#fav-all').innerHTML = App.favs.map((f) => ({ design: designCard, floorplan: floorplanCard, material: materialCard }[f.item_type](f.item))).join('') || '<div class="empty">No favorites yet.</div>';
    $('#overview-favs').innerHTML = by('design').slice(0, 3).map((f) => designCard(f.item)).join('') || '<div class="empty">No favorite designs yet.</div>';
    paintSwatches(); paintAllFavs();
  }
  // Un-favoriting in the dashboard should refresh lists
  document.addEventListener('click', (e) => { if (e.target.closest('.fav-btn')) setTimeout(renderFavs, 600); });

  async function load() {
    try { projects = (await API.get('/api/projects')).projects; App.favs = (await API.get('/api/favorites')).favorites; } catch (e) { toast(e.message, 'bad'); }
    renderProjects(); renderFavs();
  }
  $('#project-list').addEventListener('click', async (e) => {
    const b = e.target.closest('[data-act]'); if (!b || b.tagName === 'SELECT') return; const id = b.dataset.id, p = projects.find((x) => x.id == id);
    try {
      if (b.dataset.act === 'delete') { if (!confirm('Delete this project permanently?')) return; await API.del('/api/projects/' + id); toast('Project deleted.'); await load(); }
      if (b.dataset.act === 'rename') { const n = prompt('New project name', p.name); if (n && n.trim().length >= 2) { await API.put('/api/projects/' + id, { name: n.trim() }); toast('Renamed.'); await load(); } }
      if (b.dataset.act === 'view') { const g = await API.post('/api/planner/generate', { data: p.data }); $('#proj-brief').innerHTML = renderBrief(g.brief); $('#proj-dlg').showModal(); }
    } catch (er) { toast(er.message + ' ' + Object.values(er.details || {}).join(' '), 'bad'); }
  });
  $('#project-list').addEventListener('change', async (e) => {
    if (e.target.dataset.act !== 'status') return;
    try { await API.put('/api/projects/' + e.target.dataset.id, { status: e.target.value }); toast('Status updated.'); await load(); } catch (er) { toast(er.message, 'bad'); }
  });
  $('#close-dlg').onclick = () => $('#proj-dlg').close();

  // Profile
  const pf = $('#profile-form'); const fillProfile = () => { pf.full_name.value = App.user.full_name; pf.email.value = App.user.email; pf.phone.value = App.user.phone || ''; pf.location.value = App.user.location || ''; $('#member').textContent = App.user.created_at.slice(0, 10); };
  fillProfile();
  pf.addEventListener('submit', async (e) => {
    e.preventDefault(); const out = $('#profile-alert'), d = Object.fromEntries(new FormData(pf)); delete d.email;
    try { const r = await API.put('/api/me', d); App.user = r.user; setAlert(out, 'Profile updated.', 'ok'); showErrors(pf, {}); $('#welcome').textContent = 'Welcome back, ' + App.user.full_name.split(' ')[0] + '!'; }
    catch (er) { showErrors(pf, er.details); setAlert(out, er.message, 'bad'); }
  });
  route(); load();
});
