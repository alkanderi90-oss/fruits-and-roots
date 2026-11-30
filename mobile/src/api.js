// Address of the store server. Set EXPO_PUBLIC_API_URL in mobile/.env
// (on a phone use the computer's network address, e.g. http://192.168.1.20:5050;
// after launch use the real site, e.g. https://www.fruitsandrootskw.com).
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || 'http://localhost:5050').replace(/\/$/, '');

async function call(path, opts = {}) {
  const res = await fetch(API_URL + path, {
    ...opts,
    headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
  });
  let data = null;
  try { data = await res.json(); } catch (e) { /* non-JSON */ }
  return { ok: res.ok, status: res.status, data };
}

export const api = {
  store: () => call('/api/store'),
  checkout: body => call('/api/checkout', { method: 'POST', body: JSON.stringify(body) }),
  order: id => call(`/api/order/${encodeURIComponent(id)}`),
  payAgain: id => call(`/api/order/${encodeURIComponent(id)}/pay`, { method: 'POST' }),
  pushToken: (publicId, token) => call('/api/push-token', { method: 'POST', body: JSON.stringify({ publicId, token }) }),
};
