/* 7-step house planning wizard. Data is validated here and again by the Python backend. */
document.addEventListener('DOMContentLoaded', async () => {
  const form = $('#wizard'); if (!form) return;
  await App.ready;
  if (!App.user) { location.href = 'login.html?next=planner.html'; return; }
  const TOTAL = 7, steps = $$('.step', form), dots = $$('#stepper li'); let cur = 0, projectId = null;
  const out = $('#wiz-alert'), prev = $('#prev'), next = $('#next'), save = $('#save'), gen = $('#gen');
  const NUM = ['plot_width', 'plot_length', 'plot_area', 'floors', 'bedrooms', 'bathrooms', 'budget_total', 'budget_construction', 'budget_interior'];
  const BOOL = ['kitchen', 'living_room', 'dining_room', 'parking'];
  const LABELS = { plot_width: 'Plot width', plot_length: 'Plot length', plot_area: 'Plot area', plot_unit: 'Plot unit', location: 'Location', house_type: 'House type', floors: 'Floors', bedrooms: 'Bedrooms', bathrooms: 'Bathrooms', kitchen: 'Kitchen', living_room: 'Living room', dining_room: 'Dining room', parking: 'Parking', arch_style: 'Architecture style', interior_style: 'Interior style', budget_total: 'Total budget', budget_construction: 'Construction budget', budget_interior: 'Interior budget', extras: 'Additional requirements' };

  function collect() {
    const fd = new FormData(form), d = {};
    NUM.forEach((k) => { const v = fd.get(k); if (v !== null && v !== '') d[k] = Number(v); });
    ['plot_unit', 'location', 'house_type', 'arch_style', 'interior_style'].forEach((k) => (d[k] = (fd.get(k) || '').toString().trim()));
    BOOL.forEach((k) => (d[k] = form.elements[k].checked));
    d.extras = fd.getAll('extras');
    return d;
  }
  function fill(d) {
    Object.entries(d).forEach(([k, v]) => {
      if (k === 'extras') $$('input[name=extras]', form).forEach((c) => (c.checked = v.includes(c.value)));
      else if (BOOL.includes(k)) form.elements[k].checked = !!v;
      else if (['arch_style', 'interior_style'].includes(k)) $$(`input[name=${k}]`, form).forEach((r) => (r.checked = r.value === v));
      else if (form.elements[k]) form.elements[k].value = v ?? '';
    });
  }
  function validate(i) {
    const d = collect(), e = {};
    if (i === 0) {
      if (!(d.plot_width > 0)) e.plot_width = 'Enter plot width.'; if (!(d.plot_length > 0)) e.plot_length = 'Enter plot length.';
      if (d.location.length < 2) e.location = 'Enter the location.';
    }
    if (i === 1) { if (!(d.floors >= 1 && d.floors <= 5)) e.floors = '1 to 5 floors.'; if (!(d.bedrooms >= 1)) e.bedrooms = 'At least 1 bedroom.'; if (!(d.bathrooms >= 1)) e.bathrooms = 'At least 1 bathroom.'; }
    if (i === 4) {
      if (!(d.budget_total >= 100000)) e.budget_total = 'Enter a total budget of at least ₹1,00,000.';
      if ((d.budget_construction || 0) + (d.budget_interior || 0) > (d.budget_total || 0)) e.budget_construction = 'Construction + interior cannot exceed total budget.';
    }
    showErrors(form, e); return Object.keys(e).length === 0;
  }
  function show(i) {
    cur = i; steps.forEach((s, n) => s.classList.toggle('on', n === i));
    dots.forEach((d, n) => { d.classList.toggle('on', n === i); d.classList.toggle('done', n < i); });
    prev.hidden = i === 0; next.hidden = i === TOTAL - 1; save.hidden = gen.hidden = i !== TOTAL - 1;
    if (i === TOTAL - 1) renderSummary(); window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  function renderSummary() {
    const d = collect(), rows = [];
    for (const [k, label] of Object.entries(LABELS)) {
      let v = d[k]; if (v === undefined || v === '' ) v = '—';
      else if (BOOL.includes(k)) v = v ? 'Yes' : 'No';
      else if (k === 'extras') v = v.length ? v.join(', ') : 'None';
      else if (k.startsWith('budget')) v = inr(v);
      else if (k === 'plot_width' || k === 'plot_length') v = v + ' ' + d.plot_unit;
      else if (k === 'plot_area') v = v + ' sq ' + d.plot_unit;
      rows.push(`<tr><td>${label}</td><td>${esc(v)}</td></tr>`);
    }
    $('#summary').innerHTML = rows.join('');
  }
  function autoArea() { const w = form.plot_width.value, l = form.plot_length.value; if (w && l && form.plot_area.dataset.manual !== '1') form.plot_area.value = Math.round(w * l * 100) / 100; }
  form.plot_width.oninput = form.plot_length.oninput = autoArea; form.plot_area.oninput = () => (form.plot_area.dataset.manual = '1');
  prev.onclick = () => show(cur - 1);
  next.onclick = () => { if (validate(cur)) show(cur + 1); };
  form.addEventListener('submit', (e) => e.preventDefault());

  async function saveProject() {
    for (const i of [0, 1, 4]) if (!validate(i)) { show(i); setAlert(out, 'Please complete the required fields in this step.', 'bad'); return null; }
    const name = form.project_name.value.trim() || `${collect().house_type} - ${collect().location}`; const body = { name, data: collect() };
    try {
      const r = projectId ? await API.put('/api/projects/' + projectId, body) : await API.post('/api/projects', body);
      projectId = r.project.id; setAlert(out, `Project "${r.project.name}" saved (${r.project.progress}% complete).`, 'ok'); toast('Project saved.'); return r.project;
    } catch (e) { showErrors(form, e.details); setAlert(out, e.message + ' ' + Object.values(e.details || {}).join(' '), 'bad'); return null; }
  }
  save.onclick = saveProject;
  gen.onclick = async () => {
    try {
      const r = await API.post('/api/planner/generate', { data: collect() }); $('#brief').innerHTML = renderBrief(r.brief); $('#brief-wrap').hidden = false;
      $('#brief-wrap').scrollIntoView({ behavior: 'smooth' }); setAlert(out, '', 'ok');
    } catch (e) { setAlert(out, e.message + ' ' + Object.values(e.details || {}).join(' '), 'bad'); }
  };
  $('#print-brief').onclick = () => window.print();

  const id = new URLSearchParams(location.search).get('id');
  if (id && /^\d+$/.test(id)) {
    try { const r = await API.get('/api/projects/' + id); projectId = r.project.id; form.project_name.value = r.project.name; fill(r.project.data); form.plot_area.dataset.manual = '1'; $('#wiz-title').textContent = 'Edit project: ' + r.project.name; }
    catch (e) { setAlert(out, e.message, 'bad'); }
  }
  show(0);
});
