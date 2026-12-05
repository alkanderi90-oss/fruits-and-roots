// Shop till (iPad): tap products into the bill, sizes / quantity / free items / discount, pay cash or KNET,
// print or WhatsApp the receipt, today's sales with reprint and cancel. Prices are checked again on the server.
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const { products } = window.POS;
  const byId = Object.fromEntries(products.map(p => [p.id, p]));
  const f3 = n => (Math.round(n * 1000) / 1000).toFixed(3);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const toast = (msg, bad) => {
    const t = $('#toast'); t.textContent = msg; t.className = 'toast show' + (bad ? ' bad' : '');
    clearTimeout(t._h); t._h = setTimeout(() => (t.className = 'toast'), 2200);
  };
  const api = async (url, body) => {
    let r;
    try {
      r = await fetch(url, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    } catch { toast('ما في إنترنت، تأكد من الاتصال', true); throw new Error('net'); }
    if (r.status === 401) { location.reload(); throw new Error('locked'); }
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) { toast(j.error || 'صار خطأ، حاول مرة ثانية', true); throw new Error('api'); }
    return j;
  };

  // ---------- state (kept on the iPad so a reload does not lose the bill) ----------
  const saved = JSON.parse(localStorage.getItem('posBill') || 'null') || {};
  let lines = saved.lines || [], discount = saved.discount || null, customer = saved.customer || {};
  const save = () => localStorage.setItem('posBill', JSON.stringify({ lines, discount, customer }));
  const subtotal = () => lines.reduce((s, l) => s + l.price * l.qty, 0);
  const discountValue = sub => !discount ? 0 : Math.min(sub, discount.type === 'pct' ? sub * discount.value / 100 : discount.value);
  const total = () => { const s = subtotal(); return Math.max(0, s - discountValue(s)); };

  // ---------- products ----------
  let cat = '', query = '';
  const grid = $('#grid');
  const renderGrid = () => {
    const q = query.trim().toLowerCase();
    const list = products.filter(p => (!cat || p.cats.includes(cat)) && (!q || p.name.toLowerCase().includes(q)));
    grid.innerHTML = list.map(p => {
      const price = p.variants.length ? Math.min(...p.variants.map(v => v.price)) : p.price;
      const out = p.stock === 0 || !p.in;
      return `<button class="tile${out ? ' out' : ''}" data-id="${p.id}" type="button">
        <span class="ph"><img src="${esc(p.img)}" alt="" loading="lazy"></span>
        <span class="nm">${esc(p.name)}</span>
        <span class="pr">${p.variants.length ? 'من ' : ''}${f3(price)}</span>
        ${p.stock != null ? `<span class="st">${out ? 'خلص' : 'باقي ' + p.stock}</span>` : ''}
        ${p.variants.length ? `<span class="sz">${p.variants.length} أحجام</span>` : ''}</button>`;
    }).join('') || '<p class="none">ما في منتج بهالاسم</p>';
  };
  $('#cats').addEventListener('click', e => {
    const b = e.target.closest('[data-cat]'); if (!b) return;
    cat = b.dataset.cat; [...$('#cats').children].forEach(x => x.classList.toggle('on', x === b)); renderGrid();
  });
  $('#q').addEventListener('input', e => { query = e.target.value; renderGrid(); });
  grid.addEventListener('click', e => {
    const t = e.target.closest('.tile'); if (!t) return;
    const p = byId[t.dataset.id];
    if (p.variants.length) return pickSize(p);
    add({ key: p.id, id: p.id, name: p.name, price: p.price, img: p.img });
    t.classList.remove('pop'); void t.offsetWidth; t.classList.add('pop');
  });

  const add = item => {
    const l = lines.find(x => x.key === item.key);
    if (l) l.qty = +(l.qty + 1).toFixed(3); else lines.push({ ...item, qty: 1 });
    renderBill(item.key);
  };

  // ---------- bill ----------
  const renderBill = flashKey => {
    $('#lines').innerHTML = lines.map((l, i) => `<li class="${l.key === flashKey ? 'flash' : ''}" data-i="${i}">
      ${l.img ? `<img src="${esc(l.img)}" alt="">` : '<span class="ci">＋</span>'}
      <div class="ln"><b>${esc(l.name)}</b><span>${f3(l.price)}</span></div>
      <div class="qt"><button type="button" data-a="dec" aria-label="أنقص">−</button><button type="button" class="q" data-a="qty">${+l.qty}</button><button type="button" data-a="inc" aria-label="زيد">+</button></div>
      <b class="lt">${f3(l.price * l.qty)}</b>
      <button class="rm" type="button" data-a="rm" aria-label="شيل">×</button></li>`).join('');
    const sub = subtotal(), d = discountValue(sub);
    $('#empty').hidden = lines.length > 0;
    $('#count').textContent = lines.length ? lines.reduce((s, l) => s + (Number.isInteger(l.qty) ? l.qty : 1), 0) : '';
    $('#sub').textContent = f3(sub);
    $('#disc').textContent = discount ? `−${f3(d)}${discount.type === 'pct' ? ` (${discount.value}٪)` : ''}` : 'إضافة';
    $('#discBtn').classList.toggle('on', !!discount);
    $('#tot').innerHTML = `${f3(total())} <small>د.ك</small>`;
    $('#custLabel').textContent = customer.name || customer.phone || 'زبون';
    $('#custBtn').classList.toggle('on', !!(customer.name || customer.phone));
    document.querySelectorAll('.pay-btn').forEach(b => (b.disabled = !lines.length));
    if (flashKey) { const li = $(`#lines li.flash`); li && li.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
    save();
  };
  $('#lines').addEventListener('click', e => {
    const b = e.target.closest('[data-a]'); if (!b) return;
    const i = +b.closest('li').dataset.i, l = lines[i];
    if (b.dataset.a === 'inc') l.qty = +(l.qty + 1).toFixed(3);
    else if (b.dataset.a === 'dec') { l.qty = +(l.qty - 1).toFixed(3); if (l.qty <= 0) lines.splice(i, 1); }
    else if (b.dataset.a === 'rm') lines.splice(i, 1);
    else if (b.dataset.a === 'qty') return keypad({ title: l.name, label: 'الكمية (تقدر تكتب وزن مثل 1.5)', value: String(l.qty), decimals: true,
      ok: v => { const n = +v; if (!(n > 0)) { lines.splice(i, 1); } else l.qty = +n.toFixed(3); renderBill(); } });
    renderBill();
  });
  $('#clearBtn').addEventListener('click', () => {
    if (!lines.length || confirm('تمسح الفاتورة؟')) { lines = []; discount = null; customer = {}; renderBill(); }
  });

  // ---------- dialogs ----------
  const dlg = $('#dlg'), body = $('#dlgBody');
  const open = html => { body.innerHTML = html; dlg.showModal(); return body; };
  const close = () => dlg.close();
  dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('[data-close]')) close(); });

  function pickSize(p) {
    open(`<h3>${esc(p.name)}</h3><div class="sizes">${p.variants.map(v => `<button type="button" data-v="${v.id}" class="${v.stock === 0 ? 'out' : ''}">
      <b>${esc(v.label)}</b><span>${f3(v.price)}</span>${v.stock != null ? `<small>${v.stock === 0 ? 'خلص' : 'باقي ' + v.stock}</small>` : ''}</button>`).join('')}</div>
      <div class="acts"><button class="btn ghost" data-close type="button">إلغاء</button></div>`)
      .querySelector('.sizes').addEventListener('click', e => {
        const b = e.target.closest('[data-v]'); if (!b) return;
        const v = p.variants.find(x => x.id === b.dataset.v);
        add({ key: p.id + ':' + v.id, id: p.id, variant: v.id, name: `${p.name} – ${v.label}`, price: v.price, img: p.img });
        close();
      });
  }

  // numeric keypad used for quantity, prices, discount and cash
  function keypad({ title, label, value = '', decimals = true, ok, extra = '', quick = [] }) {
    let v = value;
    const el = open(`<h3>${esc(title)}</h3><p class="muted">${esc(label)}</p>${extra}
      <div class="display" id="kpv"></div>
      ${quick.length ? `<div class="quick">${quick.map(q => `<button type="button" data-q="${q}">${q}</button>`).join('')}</div>` : ''}
      <div class="kp">${['1', '2', '3', '4', '5', '6', '7', '8', '9', decimals ? '.' : '', '0', '⌫'].map(k => k ? `<button type="button" data-k="${k}">${k}</button>` : '<span></span>').join('')}</div>
      <div class="acts"><button class="btn ghost" data-close type="button">إلغاء</button><button class="btn" id="kpOk" type="button">تم</button></div>`);
    const draw = () => { $('#kpv', el).textContent = v || '0'; };
    el.querySelector('.kp').addEventListener('click', e => {
      const k = e.target.closest('[data-k]')?.dataset.k; if (!k) return;
      if (k === '⌫') v = v.slice(0, -1);
      else if (k === '.') { if (!v.includes('.')) v = (v || '0') + '.'; }
      else if (v.length < 9 && !(v.includes('.') && v.split('.')[1].length >= 3)) v = v === '0' ? k : v + k;
      draw();
    });
    el.querySelector('.quick')?.addEventListener('click', e => { const q = e.target.closest('[data-q]'); if (q) { v = q.dataset.q; draw(); } });
    $('#kpOk', el).addEventListener('click', () => { if (ok(v, el) !== false) close(); });
    draw();
    return el;
  }

  $('#customBtn').addEventListener('click', () => {
    keypad({ title: 'صنف حر', label: 'السعر (د.ك)', extra: '<input id="cname" class="inp" placeholder="اسم الصنف (اختياري)" maxlength="60">',
      ok: (v, el) => { const n = +v; if (!(n > 0)) { toast('اكتب السعر', true); return false; }
        add({ key: 'c' + Date.now(), custom: true, name: $('#cname', el).value.trim() || 'صنف', price: n }); } });
  });

  $('#discBtn').addEventListener('click', () => {
    if (!lines.length) return;
    let type = discount?.type || 'amount';
    const el = keypad({ title: 'خصم', label: 'اختر نوع الخصم واكتب القيمة', value: discount ? String(discount.value) : '',
      extra: `<div class="seg"><button type="button" data-t="amount">مبلغ (د.ك)</button><button type="button" data-t="pct">نسبة ٪</button></div>`,
      ok: v => { const n = +v; if (!n) { discount = null; renderBill(); return; }
        if (type === 'pct' && n > 100) { toast('النسبة أكثر من ١٠٠', true); return false; }
        if (type === 'amount' && n > subtotal()) { toast('الخصم أكبر من المجموع', true); return false; }
        discount = { type, value: n }; renderBill(); } });
    const seg = el.querySelector('.seg');
    const mark = () => [...seg.children].forEach(b => b.classList.toggle('on', b.dataset.t === type));
    seg.addEventListener('click', e => { const b = e.target.closest('[data-t]'); if (b) { type = b.dataset.t; mark(); } });
    if (discount) el.querySelector('.acts').insertAdjacentHTML('afterbegin', '<button class="btn ghost danger" id="noDisc" type="button">شيل الخصم</button>');
    $('#noDisc', el)?.addEventListener('click', () => { discount = null; renderBill(); close(); });
    mark();
  });

  $('#custBtn').addEventListener('click', () => {
    const el = open(`<h3>بيانات الزبون (اختياري)</h3>
      <label>الاسم<input class="inp" id="cn" value="${esc(customer.name || '')}" maxlength="80"></label>
      <label>رقم الهاتف <small class="muted">(عشان ترسل له الإيصال بالواتساب)</small><input class="inp" id="cp" inputmode="tel" dir="ltr" value="${esc(customer.phone || '')}" maxlength="12"></label>
      <div class="acts"><button class="btn ghost" data-close type="button">إلغاء</button><button class="btn" id="cOk" type="button">حفظ</button></div>`);
    $('#cOk', el).addEventListener('click', () => {
      customer = { name: $('#cn', el).value.trim(), phone: $('#cp', el).value.replace(/\D/g, '').slice(-8) }; renderBill(); close();
    });
  });

  // ---------- paying ----------
  document.querySelectorAll('.pay-btn').forEach(b => b.addEventListener('click', () => {
    if (!lines.length) return;
    const t = total();
    if (b.dataset.pay === 'cash') {
      const ups = [...new Set([Math.ceil(t), Math.ceil(t / 5) * 5, Math.ceil(t / 10) * 10, Math.ceil(t / 20) * 20].filter(x => x >= t))].slice(0, 4);
      const el = keypad({ title: `كاش · ${f3(t)} د.ك`, label: 'كم استلمت من الزبون؟ (اتركه فاضي إذا المبلغ مضبوط)', quick: [f3(t), ...ups.map(String)],
        extra: '<p class="change" id="chg"></p>',
        ok: v => { const g = v ? +v : null; if (g !== null && g < t - 0.0005) { toast('المبلغ أقل من المطلوب', true); return false; } finish('cash', g); } });
      const upd = () => { const g = +$('#kpv', el).textContent; $('#chg', el).textContent = g >= t ? `الباقي للزبون: ${f3(g - t)} د.ك` : ''; };
      el.addEventListener('click', () => setTimeout(upd)); upd();
    } else {
      const el = open(`<h3>كي نت · ${f3(t)} د.ك</h3><p class="big-amt">${f3(t)} <small>د.ك</small></p>
        <p class="muted">اكتب المبلغ على جهاز الكي نت، ولما تطلع العملية «مقبولة» اضغط تأكيد.</p>
        <div class="acts"><button class="btn ghost" data-close type="button">إلغاء</button><button class="btn" id="kOk" type="button">العملية مقبولة ✓</button></div>`);
      $('#kOk', el).addEventListener('click', () => finish('knet', null));
    }
  }));

  let busy = false;
  async function finish(pay, given) {
    if (busy) return; busy = true;
    try {
      const j = await api('/pos/api/sale', {
        lines: lines.map(l => l.custom ? { custom: true, name: l.name, price: l.price, qty: l.qty } : { id: l.id, variant: l.variant, qty: l.qty }),
        discount, pay, given, name: customer.name, phone: customer.phone,
      });
      const phone = customer.phone;
      lines = []; discount = null; customer = {}; renderBill();
      const wa = phone ? `https://wa.me/965${phone}?text=${encodeURIComponent(`شكراً لزيارتك فروتس اند روتس 🍏\nإيصالك رقم #${j.id} بمبلغ ${j.total} د.ك\n${location.origin}/order/${j.publicId}`)}` : '';
      const el = open(`<div class="done"><span class="tick">✓</span><h3>تم البيع #${j.id}</h3>
        <p class="big-amt">${j.total} <small>د.ك</small></p>
        ${j.change !== null && j.change !== undefined ? `<p class="change big">الباقي للزبون: ${j.change} د.ك</p>` : ''}
        <div class="acts col">
          <a class="btn" href="${j.receipt}?print=1" target="_blank">اطبع الإيصال</a>
          ${wa ? `<a class="btn wa" href="${wa}" target="_blank" rel="noopener">أرسل الإيصال واتساب</a>` : ''}
          <button class="btn ghost" data-close type="button">بيع جديد</button></div></div>`);
    } catch {} finally { busy = false; }
  }

  // ---------- today's sales ----------
  $('#reportBtn').addEventListener('click', async () => {
    const j = await api('/pos/api/today');
    const el = open(`<h3>مبيعات اليوم</h3>
      <div class="kpis"><div><span>الإجمالي</span><b>${j.total}</b></div><div><span>كاش (بالدرج)</span><b>${j.by.cash}</b></div>
        <div><span>كي نت</span><b>${j.by.knet}</b></div><div><span>عدد الفواتير</span><b>${j.count}</b></div></div>
      ${+j.discount ? `<p class="muted">خصومات اليوم: ${j.discount} د.ك</p>` : ''}
      <ul class="sales">${j.sales.map(s => `<li class="${s.void ? 'void' : ''}"><b>#${s.id}</b><span>${s.time}</span><span>${esc(s.name)}</span><span>${s.pay}</span><b class="amt">${s.total}</b>
        <a class="chip" href="/pos/receipt/${s.id}" target="_blank">إيصال</a>${s.void ? '<span class="chip ghost">ملغي</span>' : `<button class="chip ghost danger" type="button" data-void="${s.id}">إلغاء</button>`}</li>`).join('') || '<li class="muted">ما في مبيعات اليوم للحين</li>'}</ul>
      <div class="acts"><button class="btn ghost" data-close type="button">إغلاق</button><button class="btn" type="button" onclick="print()">اطبع</button></div>`);
    el.querySelector('.sales').addEventListener('click', async e => {
      const b = e.target.closest('[data-void]'); if (!b) return;
      if (!confirm(`تلغي الفاتورة #${b.dataset.void}؟ الأصناف ترجع للمخزون، والفلوس ترجعها للزبون بنفسك.`)) return;
      await api(`/pos/api/sale/${b.dataset.void}/void`, {}); toast('انلغت'); close(); $('#reportBtn').click();
    });
  });

  $('#lockBtn').addEventListener('click', async () => {
    if (!confirm('تقفل الكاشير؟ بتحتاج الرمز عشان تفتحه.')) return;
    await fetch('/pos/logout', { method: 'POST' }); location.reload();
  });

  renderGrid(); renderBill();
})();
