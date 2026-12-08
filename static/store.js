// Storefront: product grid, search, cart drawer, size/choice pickers and checkout.
// LANG, L (texts), PRODUCTS, CATS, CDN and S (delivery settings) come from the page.
const EN = LANG === 'en';
const byId = Object.fromEntries(PRODUCTS.map(p => [p.id, p]));
const ar = n => n.toLocaleString(EN ? 'en-US' : 'ar-KW');
const kd = n => EN
  ? 'KD ' + n.toLocaleString('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 })
  : n.toLocaleString('ar-KW', { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + ' د.ك';
const f = (key, vars = {}) => L[key].replace(/\{(\w+)\}/g, (_, k) => vars[k]);
const SEP = EN ? ', ' : '، ';
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const inCat = (p, c) => p.cats.includes(c);

// ---- cart lines ----
// "<id>" plain product · "<id>:<variant id>" a size · "<id>|<choice>.<choice>" chosen items
function parseKey(key) {
  const m = /^(\d+)(?:([:|])(.*))?$/.exec(key) || [];
  const p = byId[m[1]];
  const variant = p && m[2] === ':' ? p.variants.find(v => v.id === m[3]) : null;
  const choices = p && m[2] === '|' && p.options
    ? m[3].split('.').filter(Boolean).map(id => p.options.choices.find(c => c.id === id)).filter(Boolean) : [];
  return { p, sep: m[2] || '', variant, choices, raw: m[3] || '' };
}
const r3 = n => Math.round(n * 1000) / 1000;
// a box's discount (e.g. 5%) comes off after adding up the picks; the box minimum is checked after it
const applyDiscount = (p, price) => (p.options && p.options.discount_pct ? r3(price * (100 - p.options.discount_pct) / 100) : r3(price));
function linePriceBefore(l) { return r3(l.p.price + l.choices.reduce((s, c) => s + c.price, 0)); }
// already sold below its normal price (box, sale, today's deal, build-your-own discount): no subscription % on top
function alreadyOff(l) {
  if (l.variant) return !!(l.variant.old && l.variant.old > l.variant.price);
  return l.p.old > l.p.price || !!(l.p.options && l.p.options.discount_pct);
}
function linePrice(l) {
  if (l.variant) return l.variant.price;
  return applyDiscount(l.p, linePriceBefore(l));
}
function validLine(key) {
  const l = parseKey(key);
  if (!l.p || !l.p.in_stock) return false;
  if (l.p.variants.length) return !!(l.variant && l.variant.in_stock);
  if (l.p.options) {
    const ids = l.raw.split('.').filter(Boolean), o = l.p.options;
    return l.sep === '|' && l.choices.length === ids.length && (o.repeat || new Set(ids).size === ids.length) &&
      ids.length >= o.min && ids.length <= (o.max || 50) && linePrice(l) >= (o.min_total || 0);
  }
  return !l.sep;
}
function lineName(l) { return l.p.name + (l.variant ? ` – ${l.variant.label}` : ''); }
// ["موز","موز","كيوي"] -> "موز ×2، كيوي"
function groupNames(names) {
  const counts = new Map(); names.forEach(n => counts.set(n, (counts.get(n) || 0) + 1));
  return [...counts].map(([n, k]) => k > 1 ? `${n} ×${ar(k)}` : n).join(SEP);
}

let active = 'all', query = '';
let cart = {};
try { cart = JSON.parse(localStorage.getItem('fr_cart') || '{}'); } catch (e) { cart = {}; }
for (const k of Object.keys(cart)) if (!validLine(k)) delete cart[k];   // drop old/out-of-stock lines
const pickedSize = {};  // product id -> chosen variant id on its card

// ---- static sections ----
$('#catGrid').innerHTML = CATS.map(c => `<a class="cat" href="#shop" data-tab="${c.id}"><div class="ph-img"><img src="static/cats/${c.icon}.svg" alt="${esc(c.name)}"></div><b>${esc(c.name)}</b></a>`).join('');
$('#fcats').innerHTML = CATS.map(c => `<li><a href="#shop" data-tab="${c.id}">${esc(c.name)}</a></li>`).join('');
$('#tabs').innerHTML = `<button class="tab active" data-t="all">${L.all}</button>` + CATS.map(c => `<button class="tab" data-t="${c.id}">${esc(c.name)}</button>`).join('');
$('#kwPics').innerHTML = PRODUCTS.filter(p => p.cat === 'kw').slice(0, 6).map(p => `<img loading="lazy" src="${p.img}" alt="${esc(p.name)}">`).join('');

function pickTab(id, scroll = true) {
  active = id;
  document.querySelectorAll('.tab[data-t]').forEach(t => t.classList.toggle('active', t.dataset.t === id));
  renderGrid();
  if (scroll) document.getElementById('shop').scrollIntoView({ behavior: 'smooth' });
}
window.pickTab = pickTab;

function cardKey(p) {
  if (!p.variants.length) return p.id;
  const v = p.variants.find(x => x.id === pickedSize[p.id]) || p.variants.find(x => x.in_stock) || p.variants[0];
  return `${p.id}:${v.id}`;
}
function control(p) {
  if (!p.in_stock) return `<button class="add" disabled aria-label="${L.out}">+</button>`;
  if (p.options) return `<button class="add build" data-build="${p.id}">${L.choose}</button>`;
  const key = cardKey(p), q = cart[key] || 0;
  if (p.variants.length && !parseKey(key).variant.in_stock) return `<button class="add" disabled aria-label="${L.out}">+</button>`;
  return q
    ? `<div class="stepper"><button data-inc="${key}" aria-label="${L.inc}">+</button><span>${ar(q)}</span><button data-dec="${key}" aria-label="${L.dec}">−</button></div>`
    : `<button class="add" data-add="${key}" aria-label="${L.add} ${esc(p.name)}">+</button>`;
}
function startPrice(p) {
  if (p.price || !p.options) return p.price;
  const prices = p.options.choices.map(c => c.price).sort((a, b) => a - b);
  return prices.slice(0, Math.max(1, p.options.min)).reduce((s, x) => s + x, 0);
}
function priceHtml(p) {
  if (p.variants.length) { const v = parseKey(cardKey(p)).variant; return (v.old ? `<span class="old">${kd(v.old)}</span>` : '') + kd(v.price); }
  if (p.options) return `<small class="from">${f('from', { p: '' }).trim()}</small> ${kd(applyDiscount(p, startPrice(p)))}`;
  return (p.old ? `<span class="old">${kd(p.old)}</span>` : '') + kd(p.price);
}
function sizesHtml(p) {
  if (!p.variants.length) return '';
  const cur = parseKey(cardKey(p)).variant.id;
  return `<div class="sizes" role="radiogroup" aria-label="${L.size}">${p.variants.map(v =>
    `<button class="size${v.id === cur ? ' on' : ''}" data-size="${p.id}:${v.id}" ${v.in_stock ? '' : 'disabled'} role="radio" aria-checked="${v.id === cur}">${esc(v.label)}</button>`).join('')}</div>`;
}
function cardHtml(p) {
  const pct = p.old ? Math.round((1 - p.price / p.old) * 100) : 0;
  const boxOff = p.options && p.options.discount_pct;
  const tag = !p.in_stock ? `<span class="tag out">${L.out}</span>`
    : p.deal ? `<span class="tag deal">${f('deal_tag', { n: ar(p.deal.pct) })}</span>`
    : pct || boxOff ? `<span class="tag sale">${f('off', { n: ar(pct || boxOff) })}</span>`
    : p.origin_en === 'Kuwait' ? `<span class="tag kw">${L.kw_tag}</span>` : '';
  const sub = p.deal ? `<div class="origin deal-note">${L.deal_note}</div>` : p.options ? `<div class="origin build-hint">${L.choose_hint}</div>`
    : p.origin ? `<div class="origin">${L.origin}: ${esc(p.origin)}</div>`
    : p.note ? `<div class="origin">${esc(p.note)}</div>` : '';
  const save = inCat(p, 'pk') && p.old > p.price ? `<span class="save-chip">${f('save_chip', { v: kd(Math.round((p.old - p.price) * 1000) / 1000) })}</span>` : '';
  const inside = p.contents ? `<button type="button" class="inside-btn" data-inside="${p.id}">${L.inside} <small>${f('inside_n', { n: ar(p.contents.length) })}</small></button>` : '';
  const open = p.options ? ` data-build="${p.id}" style="cursor:pointer"` : p.contents ? ` data-inside="${p.id}" style="cursor:pointer"` : '';
  return `<article class="card" data-card="${p.id}"><div class="img"${open}>${tag}<img loading="lazy" src="${p.img}" alt="${esc(p.name)}"></div>
    <div class="body"><h4>${esc(p.name)}</h4>${sub}${save}${inside}${sizesHtml(p)}
    <div class="foot"><div class="price">${priceHtml(p)}</div><div data-ctl="${p.id}">${control(p)}</div></div></div></article>`;
}
function renderGrid() {
  const q = query.trim().toLowerCase();
  const hit = p => [p.name, p.name_en, p.name_ar].some(n => n && n.toLowerCase().includes(q));
  // "All" lists each product once (under its main category); a category shows everything listed in it
  const list = PRODUCTS.filter(p => (active === 'all' || inCat(p, active)) && (!q || hit(p)));
  $('#countTxt').textContent = ar(list.length) + ' ' + L.products;
  $('#grid').innerHTML = list.length ? list.map(cardHtml).join('') : `<div class="empty">${f('no_results', { q: esc(query.trim()) })}</div>`;
  // cards rise in one after another (only the first screenful waits, the rest come at once)
  [...$('#grid').children].forEach((c, n) => { c.style.setProperty('--i', Math.min(n, 12)); c.classList.add('enter'); });
}
function refreshCard(pid) {
  document.querySelectorAll(`[data-card="${pid}"]`).forEach(el => { el.outerHTML = cardHtml(byId[pid]); });
}

// ---- little motions ----
const calm = matchMedia('(prefers-reduced-motion: reduce)');
let lastCount = Infinity;   // no bump on first paint
function bump(el) { if (!el || calm.matches) return; el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump'); }
// the product photo flies into the cart button (or the bottom bar on phones)
function flyToCart(card) {
  const img = card && card.querySelector('.img img, .o-pic img');
  if (!img || calm.matches || !img.animate) return;
  const mb = $('#mbar'), target = getComputedStyle(mb).display !== 'none' ? mb : $('#cartBtn');
  const a = img.getBoundingClientRect(), b = target.getBoundingClientRect();
  const ghost = img.cloneNode(); ghost.className = 'fly';
  Object.assign(ghost.style, { left: a.left + 'px', top: a.top + 'px', width: a.width + 'px', height: a.height + 'px' });
  document.body.append(ghost);
  const dx = b.left + b.width / 2 - (a.left + a.width / 2), dy = b.top + b.height / 2 - (a.top + a.height / 2);
  ghost.animate([
    { transform: 'translate(0,0) scale(1)', opacity: 1 },
    { transform: `translate(${dx * .5}px,${dy * .5 - 60}px) scale(.55)`, opacity: .95, offset: .55 },
    { transform: `translate(${dx}px,${dy}px) scale(.12)`, opacity: .3 }
  ], { duration: 650, easing: 'cubic-bezier(.5,0,.6,1)' }).onfinish = () => ghost.remove();
}

function setQty(key, q) {
  if (q <= 0) delete cart[key]; else cart[key] = Math.min(q, 50);
  localStorage.setItem('fr_cart', JSON.stringify(cart));
  const pid = key.split(/[:|]/)[0];
  if (byId[pid]) refreshCard(pid);
  renderCart();
}

// delivery for the area picked in the checkout form (or remembered from last time); 0 free-over there = never free
function areaRule() {
  const a = document.getElementById('f-area'), x = (S.areaFees || {})[a && a.value];
  return x ? { fee: x.fee, freeOver: x.freeOver, never: x.freeOver === 0 } : { fee: S.fee, freeOver: S.freeOver, never: false };
}

function totals() {
  const keys = Object.keys(cart);
  const count = keys.reduce((s, k) => s + cart[k], 0);
  const sub = Math.round(keys.reduce((s, k) => s + linePrice(parseKey(k)) * cart[k], 0) * 1000) / 1000;
  const r = areaRule();
  // weekly subscription ticked at checkout: the server takes SUBS.pct off every line that has no other discount (rounded per item)
  const rep = document.getElementById('repeatChk');
  const subOff = rep && rep.checked ? Math.round(keys.reduce((s, k) => {
    const l = parseKey(k); if (alreadyOff(l)) return s;
    const u = linePrice(l); return s + (u - Math.round(u * (100 - SUBS.pct) * 10) / 1000) * cart[k];
  }, 0) * 1000) / 1000 : 0;
  const net = sub - subOff;
  const del = net === 0 || (!r.never && net >= r.freeOver) ? 0 : r.fee;
  // subscription: the first payment also covers next week's order (same items and delivery)
  const prepay = rep && rep.checked && net ? Math.round((net + del) * 1000) / 1000 : 0;
  return { keys, count, sub, del, total: net + del + prepay, rule: r, subOff, prepay };
}

function renderCart() {
  const { keys, count, sub, del, total, rule, subOff, prepay } = totals();
  if ($('#subOffRow')) { $('#subOffRow').hidden = !subOff; $('#subOff').textContent = '− ' + kd(subOff); }
  if ($('#prepayRow')) { $('#prepayRow').hidden = !prepay; $('#prepay').textContent = '+ ' + kd(prepay); }
  if (count > lastCount) { bump($('#badge')); bump($('#mbar')); }
  lastCount = count;
  $('#badge').textContent = ar(count); $('#badge').classList.toggle('show', count > 0);
  $('#mbar').classList.toggle('show', count > 0);
  $('#mbarCount').textContent = f('items_n', { n: ar(count) }); $('#mbarTotal').textContent = kd(total);
  $('#items').innerHTML = keys.length ? keys.map(k => {
    const l = parseKey(k);
    const picks = l.choices.length ? `<small class="picks">${esc(groupNames(l.choices.map(c => c.name)))}</small>` : '';
    const img = (l.variant && l.variant.img) || l.p.img;
    return `<div class="item"><img src="${img}" alt=""><div class="t">${esc(lineName(l))}<span>${kd(linePrice(l) * cart[k])}</span>${picks}</div><div class="stepper"><button data-inc="${k}">+</button><span>${ar(cart[k])}</span><button data-dec="${k}">−</button></div></div>`;
  }).join('') : `<div class="empty">${L.empty_cart}</div>`;
  const left = rule.freeOver - sub;
  $('#prog').hidden = rule.never;
  $('#prog').innerHTML = rule.never ? '' : sub === 0 ? f('free_over', { v: kd(rule.freeOver) })
    : left > 0 ? `${f('left_free', { v: kd(left) })}<div class="bar"><i style="width:${sub / rule.freeOver * 100}%"></i></div>`
    : `${L.free_ok}<div class="bar"><i style="width:100%"></i></div>`;
  $('#sub').textContent = kd(sub); $('#del').textContent = $('#del2').textContent = del ? kd(del) : L.free;
  $('#tot').textContent = kd(total); $('#tot2').textContent = kd(total);
  const belowMin = sub > 0 && sub < S.minOrder;
  $('#minWarn').textContent = belowMin ? f('min_warn', { min: kd(S.minOrder), left: kd(S.minOrder - sub) }) : '';
  $('#toCheckout').disabled = sub === 0 || belowMin;
  if (!keys.length) showView('vCart');
}

// ---- events ----
document.addEventListener('click', e => {
  const sz = e.target.closest('[data-size]');
  if (sz) { const [pid, vid] = sz.dataset.size.split(':'); pickedSize[pid] = vid; refreshCard(pid); return; }
  const b = e.target.closest('[data-build]');
  if (b) { openBuilder(b.dataset.build); return; }
  const ins = e.target.closest('[data-inside]');
  if (ins) { openInside(ins.dataset.inside); return; }
  const a = e.target.closest('[data-add]'), i = e.target.closest('[data-inc]'), d = e.target.closest('[data-dec]');
  const t = e.target.closest('[data-tab]'), tab = e.target.closest('.tab[data-t]'), c = e.target.closest('[data-close]');
  if (a) {
    let key = a.dataset.add;
    if (byId[key] && byId[key].options) { openBuilder(key); return; }   // featured boxes with choices
    if (byId[key] && byId[key].variants.length) key = cardKey(byId[key]);
    flyToCart(a.closest('.card, .offer'));
    setQty(key, (cart[key] || 0) + 1); toast(L.added);
  }
  if (i) setQty(i.dataset.inc, cart[i.dataset.inc] + 1);
  if (d) setQty(d.dataset.dec, cart[d.dataset.dec] - 1);
  if (t) { e.preventDefault(); pickTab(t.dataset.tab); }
  if (tab) pickTab(tab.dataset.t, false);
  if (c) openCart(false);
});

// ---- what's inside a value box ----
let insideId = null;
function openInside(pid) {
  const p = byId[pid], dlg = $('#inside');
  if (!p || !p.contents) return;
  insideId = pid;
  $('#inTitle').textContent = p.name;
  $('#inSub').textContent = p.old > p.price ? f('you_save', { v: kd(p.old - p.price) }) : f('inside_n', { n: ar(p.contents.length) });
  $('#inList').innerHTML = p.contents.map(c => `<li>${c.img ? `<img loading="lazy" src="${c.img}" alt="">` : '<i class="noimg"></i>'}<span>${esc(c.ar)}</span></li>`).join('');
  $('#inAdd').textContent = f('inside_add', { p: kd(p.price) });
  $('#inAdd').disabled = !p.in_stock;
  dlg.showModal();
}
$('#inAdd').onclick = () => {
  const p = byId[insideId]; if (!p) return;
  setQty(p.id, (cart[p.id] || 0) + 1); toast(L.added); $('#inside').close();
};
$('#inside').addEventListener('click', e => { if (e.target.id === 'inside' || e.target.closest('[data-inclose]')) $('#inside').close(); });

function showView(id) { document.querySelectorAll('.drawer .view').forEach(v => v.classList.toggle('on', v.id === id)); }
function openCart(o) {
  $('#drawer').classList.toggle('open', o); $('#overlay').classList.toggle('open', o);
  if (o) { showView('vCart'); $('#drawer').classList.add('opening'); setTimeout(() => $('#drawer').classList.remove('opening'), 600); }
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
    FIELDS.forEach(k => { if (saved[k] && !form.elements[k].value) form.elements[k].value = saved[k]; });
  } catch (e) { /* ignore */ }
}
form.elements.area.addEventListener('change', renderCart);   // far areas cost more to deliver
const repeatChk = document.getElementById('repeatChk');
if (repeatChk) repeatChk.addEventListener('change', () => { $('#repeatBox').classList.toggle('on', repeatChk.checked); renderCart(); });
form.elements.phone.addEventListener('input', e => { e.target.value = e.target.value.replace(/\D/g, '').slice(0, 8); });

function showErrors(errors) {
  document.querySelectorAll('.field').forEach(x => { x.classList.remove('err'); const m = x.querySelector('.msg'); if (m) m.textContent = ''; });
  let first = null;
  for (const [k, msg] of Object.entries(errors)) {
    const x = document.querySelector(`.field[data-f="${k}"]`);
    if (x) { x.classList.add('err'); x.querySelector('.msg').textContent = msg; first = first || x; }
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
  if ((data.name || '').trim().length < 2) errs.name = L.err_name;
  if (!/^[4569]\d{7}$/.test(data.phone || '')) errs.phone = L.err_phone;
  if (!data.area) errs.area = L.err_area;
  ['block', 'street', 'house'].forEach(k => { if (!(data[k] || '').trim()) errs[k] = L.err_req; });
  if (!data.slot) errs.slot = L.err_slot;
  if (!data.method) errs.method = L.err_method;
  if (data.repeat && !data.weekday) errs.weekday = L.err_weekday;
  showErrors(errs);
  if (Object.keys(errs).length) return;

  const btn = $('#payBtn'); btn.disabled = true; btn.textContent = L.redirecting;
  try {
    const res = await fetch('/api/checkout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...data, cart, lang: LANG }) });
    const out = await res.json();
    if (!out.ok) { showErrors(out.errors || { payment: L.err_generic }); return; }
    const keep = {}; FIELDS.forEach(k => { if (k !== 'notes') keep[k] = data[k]; });
    localStorage.setItem('fr_customer', JSON.stringify(keep));
    localStorage.setItem('fr_pending_cart', JSON.stringify(cart));
    window.location.href = out.url;
  } catch (err) {
    showErrors({ payment: L.err_net });
  } finally {
    btn.disabled = false; btn.textContent = L.pay_now;
  }
});

// ---- choice picker (custom box, custom basket, watermelon weight) ----
let bp = null, picks = {};   // choice id -> how many times picked
const pickCount = () => Object.values(picks).reduce((a, b) => a + b, 0);
function openBuilder(id) {
  bp = byId[id]; picks = {};
  const o = bp.options;
  $('#bTitle').textContent = bp.name;
  $('#bSub').textContent = o.max === 1 ? f('o_one', { t: o.title })
    : o.repeat && o.max === o.min ? f('o_exact_repeat', { n: ar(o.min) })
    : o.repeat && o.max ? f('o_range_repeat', { min: ar(o.min), max: ar(o.max) }) + (o.min_total ? f('o_min_total', { v: kd(o.min_total) }) : '')
    : o.repeat ? f('o_min_repeat', { n: ar(o.min), v: kd(o.min_total) })
    : o.min === o.max ? f('o_exact', { n: ar(o.min) }) : f('o_range', { min: ar(o.min), max: ar(o.max) });
  $('#bTabs').innerHTML = '';
  renderBuilder();
  $('#builder').classList.add('open'); $('#bOverlay').classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeBuilder() {
  $('#builder').classList.remove('open'); $('#bOverlay').classList.remove('open');
  document.body.style.overflow = '';
}
function builderPriceBefore() {
  return r3(bp.price + bp.options.choices.reduce((s, c) => s + c.price * (picks[c.id] || 0), 0));
}
function builderPrice() { return applyDiscount(bp, builderPriceBefore()); }
function renderBuilder() {
  const o = bp.options, n = pickCount(), max = o.max || (o.repeat ? 50 : o.choices.length), one = max === 1;
  const before = builderPriceBefore(), total = builderPrice(), minTotal = o.min_total || 0;
  const full = n >= max, ok = n >= o.min && n <= max && total >= minTotal;
  const priceTxt = o.discount_pct && n ? `<s class="was">${kd(before)}</s> ${kd(total)} <span class="off">${f('off', { n: ar(o.discount_pct) })}</span>` : kd(total);
  $('#bGrid').className = 'bgrid blist';
  $('#bGrid').innerHTML = o.choices.map(c => {
    const k = picks[c.id] || 0, on = k > 0;
    const price = bp.price > 0 ? (c.price ? f('plus', { p: kd(c.price) }) : L.incl) : kd(c.price);
    if (o.repeat) {
      return `<div class="pick row qty${on ? ' on' : ''}"><b>${esc(c.name)}</b><small>${price}</small>
        <div class="stepper"><button data-qinc="${c.id}" ${full ? 'disabled' : ''} aria-label="${L.inc}">+</button><span>${ar(k)}</span><button data-qdec="${c.id}" ${on ? '' : 'disabled'} aria-label="${L.dec}">−</button></div></div>`;
    }
    return `<button class="pick row${on ? ' on' : ''}${one ? ' radio' : ''}" data-pick="${c.id}" ${!on && full && !one ? 'disabled' : ''} aria-pressed="${on}">
      <span class="chk">✓</span><b>${esc(c.name)}</b><small>${price}</small></button>`;
  }).join('');
  const count = one ? '' : (o.repeat && !o.max ? f('b_picked', { n: ar(n) }) : ok ? f('b_done', { n: ar(n) }) : f('b_count', { n: ar(n), max: ar(max) })) + ' · ';
  $('#bCount').innerHTML = count + f('b_total', { p: priceTxt });
  const goal = o.repeat ? o.min : max;
  $('#bBar').style.width = Math.min(100, Math.max(n / goal, minTotal ? total / minTotal : 0) * 100) + '%';
  $('#bAdd').disabled = !ok;
  $('#bAdd').textContent = ok ? f('b_add', { p: kd(total) })
    : n < o.min ? (one ? f('o_one', { t: o.title }) : f('b_min_left', { n: ar(o.min - n) }))
    : f('b_need_total', { v: kd(minTotal), left: kd(minTotal - total) });
  $('#bClear').hidden = n === 0 || one;
  $('#bRandom').hidden = one;
}
$('#bGrid').addEventListener('click', e => {
  const inc = e.target.closest('[data-qinc]'), dec = e.target.closest('[data-qdec]');
  if (inc && !inc.disabled) { picks[inc.dataset.qinc] = (picks[inc.dataset.qinc] || 0) + 1; renderBuilder(); return; }
  if (dec && !dec.disabled) { const id = dec.dataset.qdec; picks[id] = Math.max(0, (picks[id] || 0) - 1); if (!picks[id]) delete picks[id]; renderBuilder(); return; }
  const t = e.target.closest('[data-pick]'); if (!t || t.disabled) return;
  const id = t.dataset.pick;
  if (bp.options.max === 1) picks = { [id]: 1 };
  else if (picks[id]) delete picks[id]; else picks[id] = 1;
  renderBuilder();
});
$('#bRandom').onclick = () => {
  const o = bp.options, minTotal = o.min_total || 0;
  const pool = o.choices.filter(c => o.repeat || !picks[c.id]).sort(() => Math.random() - .5);
  let i = 0;
  const cap = o.max || 50;
  while ((pickCount() < o.min || builderPrice() < minTotal) && pickCount() < cap && pool.length && i < 200) {
    const c = pool[i % pool.length]; i++;
    if (!o.repeat && picks[c.id]) continue;
    picks[c.id] = (picks[c.id] || 0) + 1;
  }
  renderBuilder();
};
$('#bClear').onclick = () => { picks = {}; renderBuilder(); };
$('#bAdd').onclick = () => {
  if ($('#bAdd').disabled) return;
  const ids = Object.entries(picks).flatMap(([id, k]) => Array(k).fill(id)).sort((a, b) => a - b);
  const key = bp.id + '|' + ids.join('.');
  setQty(key, (cart[key] || 0) + 1); closeBuilder(); toast(L.bundle_added);
};
$('#bClose').onclick = closeBuilder; $('#bOverlay').onclick = closeBuilder;
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeBuilder(); });

restoreForm(); renderGrid(); renderCart();

// ---- offers: live prices on the promo cards, and a moving row of every value box ----
(function offers() {
  document.querySelectorAll('[data-price-of]').forEach(el => { const p = byId[el.dataset.priceOf]; if (p) el.textContent = kd(p.price); });
  document.querySelectorAll('[data-save-of]').forEach(el => { const p = byId[el.dataset.saveOf];
    if (p && p.old > p.price) { el.textContent = f('save_chip', { v: kd(Math.round((p.old - p.price) * 1000) / 1000) }); el.hidden = false; } });
  const row = $('#boxRow'); if (!row) return;
  const boxes = PRODUCTS.filter(p => inCat(p, 'pk') && p.in_stock)
    .sort((a, b) => (b.old > b.price ? b.old - b.price : 0) - (a.old > a.price ? a.old - a.price : 0));
  if (!boxes.length) { row.closest('section').querySelector('.boxes-head').hidden = true; return; }
  $('#boxesH').innerHTML = `${L.boxes_h} <small>${ar(boxes.length)}</small>`;
  row.innerHTML = boxes.map(cardHtml).join('');
  [...row.children].forEach((c, n) => c.style.setProperty('--i', Math.min(n, 6)));
  const chev = d => `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`;
  const rtl = document.dir === 'rtl';
  $('#boxPrev').innerHTML = chev(rtl ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'); $('#boxPrev').setAttribute('aria-label', L.prev);
  $('#boxNext').innerHTML = chev(rtl ? 'M15 6l-6 6 6 6' : 'M9 6l6 6-6 6'); $('#boxNext').setAttribute('aria-label', L.next);
  const dots = $('#boxDots'); dots.innerHTML = boxes.map(() => '<i></i>').join('');
  const cards = () => [...row.children];
  const current = () => {   // the card whose start edge is closest to the row's start edge
    const r = row.getBoundingClientRect(), edge = rtl ? r.right : r.left;
    let best = 0, d = Infinity;
    cards().forEach((c, n) => { const b = c.getBoundingClientRect(), x = Math.abs((rtl ? b.right : b.left) - edge); if (x < d) { d = x; best = n; } });
    return best;
  };
  const go = n => { const cs = cards(); n = (n + cs.length) % cs.length;
    const c = cs[n], r = row.getBoundingClientRect(), b = c.getBoundingClientRect();
    row.scrollBy({ left: rtl ? b.right - r.right : b.left - r.left, behavior: calm.matches ? 'auto' : 'smooth' }); };
  const mark = () => { const n = current(); [...dots.children].forEach((d, i) => d.classList.toggle('on', i === n)); };
  row.addEventListener('scroll', () => requestAnimationFrame(mark), { passive: true }); mark();
  $('#boxPrev').onclick = () => { go(current() - 1); hold(); };
  $('#boxNext').onclick = () => { go(current() + 1); hold(); };
  // moves on by itself while on screen; stops for a while once the customer touches it
  let seen = false, until = 0;
  const hold = () => { until = Date.now() + 9000; };
  ['pointerdown', 'wheel', 'touchstart', 'focusin'].forEach(ev => row.addEventListener(ev, hold, { passive: true }));
  if ('IntersectionObserver' in window) new IntersectionObserver(es => { seen = es[0].isIntersecting; if (seen && !row.classList.contains('live')) { row.classList.add('live'); setTimeout(() => row.classList.add('done'), 1600); } }, { threshold: .35 }).observe(row);
  else row.classList.add('live', 'done');
  if (!calm.matches) setInterval(() => { if (seen && Date.now() > until && !document.hidden) go(current() + 1); }, 3800);
})();

// Sections fade up gently as they scroll into view (CSS skips it when the phone asks for less motion)
if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('main section').forEach(s => { s.classList.add('reveal'); io.observe(s); });
}
