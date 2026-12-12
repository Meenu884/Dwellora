/* Thin Fetch wrapper for the Dwellora backend. Sends cookies + CSRF header on every request. */
const API = {
  csrf: null,
  async request(method, url, body) {
    const opts = { method, credentials: 'same-origin', headers: {} };
    if (method !== 'GET') { opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(body || {}); }
    if (this.csrf) opts.headers['X-CSRF-Token'] = this.csrf;
    let res;
    try { res = await fetch(url, opts); } catch (e) { throw { status: 0, message: 'Cannot reach the server. Is it running?', details: {} }; }
    let data = {};
    try { data = await res.json(); } catch (e) { /* non-JSON */ }
    if (!res.ok) throw { status: res.status, message: data.error || 'Something went wrong.', details: data.details || {} };
    return data;
  },
  get: (u) => API.request('GET', u),
  post: (u, b) => API.request('POST', u, b),
  put: (u, b) => API.request('PUT', u, b),
  del: (u) => API.request('DELETE', u),
  /* Integration-ready hook for future official third-party APIs (none are called today). */
  external: { planfinder: null, lexica: null, arko: null, hypar: null, materialDepot: null },
};
