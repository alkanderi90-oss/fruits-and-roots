// Restaurant supply: price list per restaurant, invoice editor, share link.
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const toast = (msg, bad) => {
    const t = $('#toast'); t.textContent = msg; t.className = 'toast show' + (bad ? ' bad' : '');
    clearTimeout(t._h); t._h = setTimeout(() => (t.className = 'toast'), 2600);
  };
  const post = async (url, body) => {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    return { status: r.status, j: await r.json().catch(() => ({})) };
  };
  const kd = n => (Math.round(n * 1000) / 1000).toFixed(3);
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // copy share link
  $$('[data-copy]').forEach(b => b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); toast('انسخ الرابط ✓'); } catch { prompt('انسخ الرابط:', b.dataset.copy); }
  }));

  // ---- restaurant price list ----
  const pr = $('#prices');
  if (pr) {
    const url = `/admin/api/restaurant/${pr.dataset.rid}/price`;
    const save = async (row, extra = {}) => {
      const body = { product_id: row.dataset.pid, variant_id: row.dataset.vid, price: $('[data-rp=price]', row).value,
        unit: $('[data-rp=unit]', row).value, ...extra };
      const { j } = await post(url, body);
      if (j.ok) toast('انحفظ ✓'); else toast(j.error || 'ما انحفظ', true);
      return j.ok;
    };
    $$('[data-rp]', pr).forEach(el => el.addEventListener('change', () => save(el.closest('tr'))));
    $$('[data-rp-del]', pr).forEach(b => b.addEventListener('click', async () => {
      const row = b.closest('tr');
      if (await save(row, { price: '' })) row.hidden = true;
    }));
    $('#rpAdd').addEventListener('click', async () => {
      const label = $('#rpProduct').value.trim();
      const p = (window.PRODUCTS || []).find(x => x.label === label);
      if (!p) return toast('اختار المنتج من القائمة', true);
      if ($('#rpPrice').value === '') return toast('اكتب السعر', true);
      const { j } = await post(url, { product_id: p.id, variant_id: p.vid, price: $('#rpPrice').value, unit: $('#rpUnit').value });
      if (!j.ok) return toast(j.error || 'ما انحفظ', true);
      location.reload();
    });
  }

  // ---- invoice editor ----
  const ed = $('#invEditor');
  if (!ed) return;
  const inv = window.INVOICE, all = window.REST_PRODUCTS;
  const body = $('#iLines'), rest = $('#iRest');
  const list = () => all[rest.value] || [];
  const fillList = () => {
    $('#plist').innerHTML = list().map(p => `<option value="${esc(p.label)}">${p.saved ? '★ سعره ' + p.price : ''}</option>`).join('');
  };

  function calc() {
    let sub = 0;
    $$('tr', body).forEach(tr => {
      const t = (parseFloat($('.qty', tr).value) || 0) * (parseFloat($('.money', tr).value) || 0);
      $('.ltotal', tr).textContent = kd(t);
      sub += Math.round(t * 1000) / 1000;
    });
    $('#tSub').textContent = kd(sub);
    $('#tTot').textContent = kd(sub - (parseFloat($('#iDisc').value) || 0) + (parseFloat($('#iDel').value) || 0));
  }
  const addRow = (l = {}) => {
    const tr = document.createElement('tr');
    tr.dataset.pid = l.product_id || '';
    tr.dataset.vid = l.variant_id || '';
    tr.innerHTML = `
      <td><input class="iname" list="plist" value="${esc(l.name)}" placeholder="اسم الصنف…"><small class="stock-hint muted"></small></td>
      <td><input class="unit" list="units" value="${esc(l.unit)}" placeholder="كيلو"></td>
      <td><input class="qty" type="number" min="0" step="any" value="${esc(l.qty ?? 1)}"></td>
      <td><input class="money" type="number" min="0" step="0.005" value="${esc(l.price ?? '')}"></td>
      <td class="num ltotal">0.000</td>
      <td><button type="button" class="mini" aria-label="حذف السطر">✕</button></td>`;
    body.append(tr);
    const name = $('.iname', tr);
    const hint = () => {
      const p = list().find(x => x.id === tr.dataset.pid && x.vid === tr.dataset.vid);
      $('.stock-hint', tr).textContent = p ? (p.stock === null || p.stock === undefined ? 'من المتجر' : `بالمخزون: ${p.stock}`)
        : (name.value ? 'صنف حر (ما ينقص من المخزون)' : '');
    };
    name.addEventListener('change', () => {
      const p = list().find(x => x.label === name.value.trim());
      if (p) {
        tr.dataset.pid = p.id; tr.dataset.vid = p.vid;
        $('.money', tr).value = p.price;
        if (!$('.unit', tr).value) $('.unit', tr).value = p.unit;
      } else { tr.dataset.pid = ''; tr.dataset.vid = ''; }
      hint(); calc();
    });
    $$('input', tr).forEach(i => i.addEventListener('input', calc));
    $('button', tr).addEventListener('click', () => { body.removeChild(tr); calc(); });
    hint();
    return tr;
  };
  const lines = () => $$('tr', body).map(tr => ({
    product_id: tr.dataset.pid, variant_id: tr.dataset.vid, name: $('.iname', tr).value.trim(),
    unit: $('.unit', tr).value.trim(), qty: $('.qty', tr).value, price: $('.money', tr).value,
  })).filter(l => l.name);

  rest.addEventListener('change', () => {
    fillList();
    $$('tr', body).forEach(tr => {  // prices follow the chosen restaurant
      const p = list().find(x => x.id === tr.dataset.pid && x.vid === tr.dataset.vid);
      if (p) $('.money', tr).value = p.price;
    });
    calc();
  });
  $('#iAdd').addEventListener('click', () => $('.iname', addRow()).focus());
  ['#iDisc', '#iDel'].forEach(s => $(s).addEventListener('input', calc));
  fillList();
  (inv.lines.length ? inv.lines : [{}, {}, {}]).forEach(addRow);
  calc();

  const save = async (issue, force = false) => {
    if (!rest.value) return toast('اختار المطعم', true);
    const data = {
      id: inv.id, restaurant_id: rest.value, issue_date: $('#iDate').value, due_date: $('#iDue').value,
      lines: lines(), discount: $('#iDisc').value || 0, delivery: $('#iDel').value || 0, notes: $('#iNotes').value,
      save_prices: $('#iSavePrices').checked, issue, force,
    };
    const { status, j } = await post('/admin/api/invoice/save', data);
    if (status === 409 && j.shortages) {
      if (confirm('المخزون ما يكفي:\n\n' + j.shortages.join('\n') + '\n\nتصدر الفاتورة على أي حال؟ (المخزون بيصير صفر)')) return save(issue, true);
      return;
    }
    if (!j.ok) return toast(j.error || 'ما انحفظت', true);
    if (issue) { location.href = j.url; return; }
    inv.id = j.id;
    history.replaceState(null, '', j.url);
    toast('انحفظت المسودة ✓');
  };
  $$('[data-save-invoice]').forEach(b => b.addEventListener('click', () => {
    const issue = b.dataset.saveInvoice === 'issue';
    if (issue && !confirm('تصدر الفاتورة؟ بعد الإصدار ما تنعدل، والكميات تنقص من المخزون.')) return;
    save(issue);
  }));
})();
