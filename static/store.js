// Storefront: product grid, search, cart drawer and checkout.
// PRODUCTS, CATS, CDN and S (delivery settings) are injected by the page.
const byId = Object.fromEntries(PRODUCTS.map(p => [p.id, p]));
const ar = n => n.toLocaleString('ar-KW');
const kd = n => n.toLocaleString('ar-KW', { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + ' د.ك';
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

let active = 'all', query = '';
let cart = {};
try { cart = JSON.parse(localStorage.getItem('fr_cart') || '{}'); } catch (e) { cart = {}; }
// cart keys: "fr1" for a normal item, "pk1|fr1.vg2..." for a bundle the customer built
const lineProduct = key => byId[key.split('|')[0]];
const lineChoices = key => (key.split('|')[1] || '').split('.').filter(Boolean);
function validLine(key) {
  const p = lineProduct(key);
  if (!p || !p.in_stock) return false;
  if (!p.builder) return !key.includes('|');
  const ch = lineChoices(key);
  return ch.length === p.builder.pick && new Set(ch).size === ch.length &&
    ch.every(id => byId[id] && byId[id].in_stock && p.builder.from.includes(byId[id].cat));
}
// drop items that no longer exist or are out of stock
for (const k of Object.keys(cart)) if (!validLine(k)) delete cart[k];

// ---- static sections ----
$('#catGrid').innerHTML = CATS.map(c => `<a class="cat" href="#shop" data-tab="${c.id}"><div class="ph-img"><img src="static/cats/${c.icon}.svg" alt="${esc(c.name)}"></div><b>${esc(c.name)}</b></a>`).join('');
$('#fcats').innerHTML = CATS.map(c => `<li><a href="#shop" data-tab="${c.id}">${esc(c.name)}</a></li>`).join('');
$('#tabs').innerHTML = `<button class="tab active" data-t="all">الكل</button>` + CATS.map(c => `<button class="tab" data-t="${c.id}">${esc(c.name)}</button>`).join('');
$('#kwPics').innerHTML = PRODUCTS.filter(p => p.cat === 'kw').slice(0, 6).map(p => `<img loading="lazy" src="${p.img}" alt="${esc(p.name)}">`).join('');

function pickTab(id, scroll = true) {
  active = id;
  document.querySelectorAll('.tab[data-t]').forEach(t => t.classList.toggle('active', t.dataset.t === id));
  renderGrid();
  if (scroll) document.getElementById('shop').scrollIntoView({ behavior: 'smooth' });
}
window.pickTab = pickTab;

function control(p) {
  if (!p.in_stock) return `<button class="add" disabled aria-label="غير متوفر">+</button>`;
  if (p.builder) return `<button class="add build" data-build="${p.id}">اختر</button>`;
  const q = cart[p.id] || 0;
  return q
    ? `<div class="stepper"><button data-inc="${p.id}" aria-label="زيادة">+</button><span>${ar(q)}</span><button data-dec="${p.id}" aria-label="نقص">−</button></div>`
    : `<button class="add" data-add="${p.id}" aria-label="أضف ${esc(p.name)}">+</button>`;
}

function renderGrid() {
  const q = query.trim();
  const list = PRODUCTS.filter(p => (active === 'all' || p.cat === active) && (!q || p.name.includes(q)));
  $('#countTxt').textContent = ar(list.length) + ' منتج';
  $('#grid').innerHTML = list.length ? list.map(p => {
    const pct = p.old ? Math.round((1 - p.price / p.old) * 100) : 0;
    const tag = !p.in_stock ? '<span class="tag out">غير متوفر</span>'
      : pct ? `<span class="tag sale">خصم ${ar(pct)}٪</span>`
      : p.origin === 'الكويت' ? '<span class="tag kw">🇰🇼 كويتي</span>' : '';
    return `<article class="card"><div class="img"${p.builder ? ` data-build="${p.id}" style="cursor:pointer"` : ''}>${tag}<img loading="lazy" src="${p.img}" alt="${esc(p.name)}"></div>
      <div class="body"><h4>${esc(p.name)}</h4>${p.builder ? `<div class="origin build-hint">🧺 اختر ${ar(p.builder.pick)} صنف من الخضار والفواكه والورقيات</div>` : p.origin ? `<div class="origin">المنشأ: ${esc(p.origin)}</div>` : ''}
      <div class="foot"><div class="price">${p.old ? `<span class="old">${kd(p.old)}</span>` : ''}${kd(p.price)}</div><div data-ctl="${p.id}">${control(p)}</div></div></div></article>`;
  }).join('') : `<div class="empty">ما لقينا نتائج لـ «${esc(q)}» 🥲</div>`;
}

function setQty(id, q) {
  if (q <= 0) delete cart[id]; else cart[id] = Math.min(q, 50);
  localStorage.setItem('fr_cart', JSON.stringify(cart));
  if (byId[id]) document.querySelectorAll(`[data-ctl="${id}"]`).forEach(el => el.innerHTML = control(byId[id]));
  renderCart();
}

function totals() {
  const ids = Object.keys(cart);
  const count = ids.reduce((s, id) => s + cart[id], 0);
  const sub = Math.round(ids.reduce((s, id) => s + lineProduct(id).price * cart[id], 0) * 1000) / 1000;
  const del = sub === 0 || sub >= S.freeOver ? 0 : S.fee;
  return { ids, count, sub, del, total: sub + del };
}

function renderCart() {
  const { ids, count, sub, del, total } = totals();
  $('#badge').textContent = ar(count); $('#badge').classList.toggle('show', count > 0);
  $('#mbar').classList.toggle('show', count > 0);
  $('#mbarCount').textContent = ar(count) + ' منتجات'; $('#mbarTotal').textContent = kd(total);
  $('#items').innerHTML = ids.length ? ids.map(id => {
    const p = lineProduct(id), ch = lineChoices(id);
    const picks = ch.length ? `<small class="picks">${ch.map(c => esc(byId[c].name)).join('، ')}</small>` : '';
    return `<div class="item"><img src="${p.img}" alt=""><div class="t">${esc(p.name)}<span>${kd(p.price * cart[id])}</span>${picks}</div><div class="stepper"><button data-inc="${id}">+</button><span>${ar(cart[id])}</span><button data-dec="${id}">−</button></div></div>`;
  }).join('') : `<div class="empty">سلتك فاضية 🧺<br>ابدأ بإضافة منتجاتك</div>`;
  const left = S.freeOver - sub;
  $('#prog').innerHTML = sub === 0 ? '🚚 توصيل مجاني للطلبات فوق ' + kd(S.freeOver)
    : left > 0 ? `باقي <b>${kd(left)}</b> وتحصل توصيل مجاني 🚚<div class="bar"><i style="width:${sub / S.freeOver * 100}%"></i></div>`
    : `🎉 طلبك عليه توصيل مجاني<div class="bar"><i style="width:100%"></i></div>`;
  $('#sub').textContent = kd(sub); $('#del').textContent = del ? kd(del) : 'مجاني';
  $('#tot').textContent = kd(total); $('#tot2').textContent = kd(total);
  const belowMin = sub > 0 && sub < S.minOrder;
  $('#minWarn').textContent = belowMin ? `الحد الأدنى للطلب ${kd(S.minOrder)} — باقي ${kd(S.minOrder - sub)}` : '';
  $('#toCheckout').disabled = sub === 0 || belowMin;
  if (!ids.length) showView('vCart');
}

// ---- events ----
document.addEventListener('click', e => {
  const a = e.target.closest('[data-add]'), i = e.target.closest('[data-inc]'), d = e.target.closest('[data-dec]');
  const t = e.target.closest('[data-tab]'), tab = e.target.closest('.tab[data-t]'), c = e.target.closest('[data-close]');
  const b = e.target.closest('[data-build]');
  if (b) { openBuilder(b.dataset.build); return; }
  if (a) { setQty(a.dataset.add, (cart[a.dataset.add] || 0) + 1); toast('انضاف للسلة ✓'); }
  if (i) setQty(i.dataset.inc, cart[i.dataset.inc] + 1);
  if (d) setQty(d.dataset.dec, cart[d.dataset.dec] - 1);
  if (t) { e.preventDefault(); pickTab(t.dataset.tab); }
  if (tab) pickTab(tab.dataset.t, false);
  if (c) openCart(false);
});

function showView(id) { document.querySelectorAll('.drawer .view').forEach(v => v.classList.toggle('on', v.id === id)); }
function openCart(o) {
  $('#drawer').classList.toggle('open', o); $('#overlay').classList.toggle('open', o);
  if (o) showView('vCart');
}
$('#cartBtn').onclick = () => openCart(true);
$('#mbar').onclick = () => openCart(true);
$('#overlay').onclick = () => openCart(false);
document.addEventListener('keydown', e => { if (e.key === 'Escape') openCart(false); });
$('#toCheckout').onclick = () => { showView('vForm'); restoreForm(); };
$('#backToCart').onclick = () => showView('vCart');

$('#q').addEventListener('input', e => { query = e.target.value; if (active !== 'all') pickTab('all', false); else renderGrid(); });
$('#q').addEventListener('keydown', e => { if (e.key === 'Enter') document.getElementById('shop').scrollIntoView({ behavior: 'smooth' }); });

let tt;
function toast(m) { const t = $('#toast'); t.textContent = m; t.classList.add('show'); clearTimeout(tt); tt = setTimeout(() => t.classList.remove('show'), 1800); }

// ---- checkout ----
const form = $('#vForm');
const FIELDS = ['name', 'phone', 'area', 'block', 'street', 'avenue', 'house', 'notes'];
function restoreForm() {
  try {
    const saved = JSON.parse(localStorage.getItem('fr_customer') || '{}');
    FIELDS.forEach(f => { if (saved[f] && !form.elements[f].value) form.elements[f].value = saved[f]; });
  } catch (e) { /* ignore */ }
}
form.elements.phone.addEventListener('input', e => { e.target.value = e.target.value.replace(/\D/g, '').slice(0, 8); });

function showErrors(errors) {
  document.querySelectorAll('.field').forEach(f => { f.classList.remove('err'); const m = f.querySelector('.msg'); if (m) m.textContent = ''; });
  let first = null;
  for (const [k, msg] of Object.entries(errors)) {
    const f = document.querySelector(`.field[data-f="${k}"]`);
    if (f) { f.classList.add('err'); f.querySelector('.msg').textContent = msg; first = first || f; }
  }
  const general = errors.cart || errors.payment;
  $('#formErr').textContent = general || ''; $('#formErr').classList.toggle('on', !!general);
  if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

form.addEventListener('submit', async e => {
  e.preventDefault();
  const data = Object.fromEntries(new FormData(form).entries());
  // quick client checks; the server validates everything again
  const errs = {};
  if ((data.name || '').trim().length < 2) errs.name = 'اكتب الاسم';
  if (!/^[4569]\d{7}$/.test(data.phone || '')) errs.phone = 'رقم الهاتف لازم يكون ٨ أرقام';
  if (!data.area) errs.area = 'اختار المنطقة';
  ['block', 'street', 'house'].forEach(k => { if (!(data[k] || '').trim()) errs[k] = 'مطلوب'; });
  if (!data.slot) errs.slot = 'اختار وقت التوصيل';
  showErrors(errs);
  if (Object.keys(errs).length) return;

  const btn = $('#payBtn'); btn.disabled = true; btn.textContent = 'جاري التحويل لصفحة الدفع…';
  try {
    const res = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...data, cart }) });
    const out = await res.json();
    if (!out.ok) { showErrors(out.errors || { payment: 'صار خطأ، حاول مرة ثانية' }); return; }
    const keep = {}; FIELDS.forEach(f => { if (f !== 'notes') keep[f] = data[f]; });
    localStorage.setItem('fr_customer', JSON.stringify(keep));
    localStorage.setItem('fr_pending_cart', JSON.stringify(cart));
    window.location.href = out.url;
  } catch (err) {
    showErrors({ payment: 'تأكد من اتصال الإنترنت وحاول مرة ثانية' });
  } finally {
    btn.disabled = false; btn.textContent = 'ادفع الحين 🔒';
  }
});

// ---- bundle builder ("pick 20 items") ----
const BT = { vg: 'خضار', kw: 'خضروات كويتية', fr: 'فواكه', lv: 'ورقيات' };
let bp = null, chosen = new Set(), bTab = 'all';
function openBuilder(id) {
  bp = byId[id]; chosen = new Set(); bTab = 'all';
  $('#bTitle').textContent = bp.name;
  $('#bSub').textContent = `اختر ${ar(bp.builder.pick)} صنف مختلف — السعر ${kd(bp.price)}`;
  $('#bTabs').innerHTML = `<button class="tab active" data-bt="all">الكل</button>` +
    bp.builder.from.map(c => `<button class="tab" data-bt="${c}">${BT[c] || c}</button>`).join('');
  renderBuilder();
  $('#builder').classList.add('open'); $('#bOverlay').classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeBuilder() {
  $('#builder').classList.remove('open'); $('#bOverlay').classList.remove('open');
  document.body.style.overflow = '';
}
function eligible() { return PRODUCTS.filter(p => bp.builder.from.includes(p.cat) && p.in_stock); }
function renderBuilder() {
  const n = chosen.size, max = bp.builder.pick, full = n >= max;
  const list = eligible().filter(p => bTab === 'all' || p.cat === bTab);
  $('#bGrid').innerHTML = list.map(p => {
    const on = chosen.has(p.id);
    return `<button class="pick${on ? ' on' : ''}" data-pick="${p.id}" ${!on && full ? 'disabled' : ''} aria-pressed="${on}">
      <span class="chk">✓</span><img src="${p.img}" alt="" loading="lazy"><b>${esc(p.name)}</b>${p.origin ? `<small>${esc(p.origin)}</small>` : ''}</button>`;
  }).join('');
  $('#bCount').innerHTML = full ? `✅ اخترت ${ar(max)} صنف` : `اخترت <b>${ar(n)}</b> من ${ar(max)}`;
  $('#bBar').style.width = (n / max * 100) + '%';
  $('#bAdd').disabled = !full;
  $('#bAdd').textContent = full ? `أضف للسلة — ${kd(bp.price)}` : `باقي ${ar(max - n)} صنف`;
  $('#bClear').hidden = n === 0;
}
$('#bTabs').addEventListener('click', e => {
  const t = e.target.closest('[data-bt]'); if (!t) return;
  bTab = t.dataset.bt; document.querySelectorAll('#bTabs .tab').forEach(x => x.classList.toggle('active', x === t)); renderBuilder();
});
$('#bGrid').addEventListener('click', e => {
  const t = e.target.closest('[data-pick]'); if (!t || t.disabled) return;
  const id = t.dataset.pick; chosen.has(id) ? chosen.delete(id) : chosen.add(id); renderBuilder();
});
$('#bRandom').onclick = () => {
  const rest = eligible().filter(p => !chosen.has(p.id)).sort(() => Math.random() - .5);
  while (chosen.size < bp.builder.pick && rest.length) chosen.add(rest.pop().id);
  renderBuilder();
};
$('#bClear').onclick = () => { chosen.clear(); renderBuilder(); };
$('#bAdd').onclick = () => {
  if (chosen.size !== bp.builder.pick) return;
  const key = bp.id + '|' + [...chosen].sort().join('.');
  setQty(key, (cart[key] || 0) + 1); closeBuilder(); toast('انضافت المجموعة للسلة ✓');
};
$('#bClose').onclick = closeBuilder; $('#bOverlay').onclick = closeBuilder;
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeBuilder(); });

renderGrid(); renderCart();
