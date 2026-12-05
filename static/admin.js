// Owner dashboard: saves edits as soon as they change, order status buttons, filters, new-order alert.
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const toast = (msg, bad) => {
    const t = $('#toast'); t.textContent = msg; t.className = 'toast show' + (bad ? ' bad' : '');
    clearTimeout(t._h); t._h = setTimeout(() => (t.className = 'toast'), 2200);
  };
  const post = async (url, body) => {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch' }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) { toast(j.error || 'ما انحفظ، حاول مرة ثانية', true); throw new Error('save failed'); }
    return j;
  };
  const val = el => (el.type === 'checkbox' ? el.checked : el.value);
  const flash = el => { el.classList.add('saved'); setTimeout(() => el.classList.remove('saved'), 900); };

  // ---- product fields (list rows and the product page) ----
  $$('[data-save]').forEach(el => el.addEventListener('change', async () => {
    const id = el.closest('[data-id]').dataset.id;
    try { await post(`/admin/api/product/${id}`, { [el.dataset.save]: val(el) }); flash(el); toast('انحفظ ✓'); }
    catch { if (el.type === 'checkbox') el.checked = !el.checked; }
  }));
  // stock box in the list: typing a number sets the count (empty = stop counting)
  $$('[data-stock]').forEach(el => el.addEventListener('change', async () => {
    const id = el.closest('[data-id]').dataset.id;
    const on = el.value.trim() !== '';
    try { await post(`/admin/api/product/${id}`, { track: on, stock: el.value }); flash(el); toast(on ? 'المخزون صار ' + el.value : 'وقف عدّ المخزون'); }
    catch {}
  }));
  // ---- a delivery arrived: quantity, arrival date, how many days it stays good ----
  const dlg = $('#addDlg');
  const today = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); };
  const dm = d => `${d.toLocaleDateString('ar-KW', { weekday: 'long' })} \u2066${d.getDate()}/${d.getMonth() + 1}\u2069`;
  const preview = () => {
    const f = $('#addForm'), days = parseInt(f.shelf.value, 10), a = f.arrived.value;
    const out = $('#addExp');
    if (!(days > 0) || !a) { out.textContent = 'إذا كتبت كم يوم تصلح، ننبهك قبل لا تخرب.'; out.className = 'small exp-preview muted'; return; }
    const exp = new Date(a + 'T12:00'); exp.setDate(exp.getDate() + days);
    const left = Math.round((exp - new Date(today() + 'T12:00')) / 864e5);
    out.textContent = `تنتهي ${dm(exp)} · ${left < 0 ? 'منتهية من ' + -left + ' يوم' : left === 0 ? 'اليوم' : 'باقي ' + left + ' يوم'}`;
    out.className = 'small exp-preview ' + (left <= 0 ? 'bad' : left <= 2 ? 'warn' : 'ok');
  };
  if (dlg) {
    const f = $('#addForm');
    [f.shelf, f.arrived].forEach(i => i.addEventListener('input', preview));
    $('[data-close]', dlg).addEventListener('click', () => dlg.close());
  }
  const askAdd = (url, holder, input, extra = {}, qty = '') => new Promise(done => {
    const f = $('#addForm');
    $('#addName').textContent = holder.dataset.name || '';
    f.qty.value = qty; f.arrived.value = today(); f.arrived.max = today(); f.shelf.value = holder.dataset.shelf || '';
    preview(); dlg.showModal(); f.qty.focus();
    f.onsubmit = async e => {
      e.preventDefault();
      const n = parseFloat(f.qty.value);
      if (!(n > 0)) return toast('اكتب الكمية', true);
      try {
        const j = await post(url, { delta: n, reason: 'add', arrived: f.arrived.value, shelf_days: f.shelf.value, ...extra });
        dlg.close();
        const pid = holder.dataset.id || holder.dataset.pid;  // a product's sizes share its shelf life
        if (f.shelf.value) $$('[data-shelf]').forEach(x => { if ((x.dataset.id || x.dataset.pid) === pid) x.dataset.shelf = f.shelf.value; });
        if (input) { input.value = j.stock; flash(input); }
        toast(`انضاف ${n} · المخزون ${j.stock}`); done(j);
      } catch {}
    };
  });
  $$('[data-add]').forEach(b => b.addEventListener('click', () => {
    const row = b.closest('[data-id]'); askAdd(`/admin/api/product/${row.dataset.id}/stock`, row, $('[data-stock]', row));
  }));
  // ---- a delivery went bad: throw away what is left of it ----
  $$('[data-waste]').forEach(b => b.addEventListener('click', async () => {
    if (!confirm(`تشيل ${b.dataset.left} من «${b.dataset.name}» من المخزون كتالف؟`)) return;
    try { await post(`/admin/api/batch/${b.dataset.waste}/waste`, {}); location.reload(); } catch {}
  }));
  // ---- night / day ----
  const tb = $('#themeBtn');
  if (tb) {
    const show = () => { const dark = document.documentElement.dataset.theme === 'dark'; $('span', tb).textContent = dark ? 'الوضع النهاري' : 'الوضع الليلي'; tb.setAttribute('aria-label', $('span', tb).textContent); };
    show();
    tb.addEventListener('click', () => {
      const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.dataset.theme = t;
      try { localStorage.setItem('adminTheme', t); } catch {}
      show();
    });
  }

  // ---- product page: stock card ----
  const sc = $('.stock-card');
  if (sc) {
    const id = sc.dataset.id;
    $('[data-track-on]', sc)?.addEventListener('click', async () => {
      const n = $('#startQty').value;
      if (n === '') return toast('اكتب الكمية الحالية', true);
      await post(`/admin/api/product/${id}`, { track: true, stock: n }); location.reload();
    });
    $('[data-track-off]', sc)?.addEventListener('click', async () => {
      if (!confirm('توقف عدّ المخزون لهالمنتج؟')) return;
      await post(`/admin/api/product/${id}`, { track: false }); location.reload();
    });
    $$('[data-move]', sc).forEach(b => b.addEventListener('click', async () => {
      const n = parseFloat($('#moveQty').value), kind = b.dataset.move;
      if (kind === 'add') { await askAdd(`/admin/api/product/${id}/stock`, sc, null, {}, n > 0 ? n : ''); return location.reload(); }
      if (!(n >= 0) || (kind !== 'set' && !n)) return toast('اكتب الكمية', true);
      const body = kind === 'set' ? { set: n } : { delta: kind === 'waste' ? -n : n, reason: kind };
      await post(`/admin/api/product/${id}/stock`, body); location.reload();
    }));
  }

  // ---- sizes and box items ----
  $$('[data-vsave]').forEach(el => el.addEventListener('change', async () => {
    const r = el.closest('[data-variant]');
    try { await post(`/admin/api/variant/${r.dataset.pid}/${r.dataset.variant}`, { [el.dataset.vsave]: val(el) }); flash(el); toast('انحفظ ✓'); }
    catch { if (el.type === 'checkbox') el.checked = !el.checked; }
  }));
  $$('[data-vstock]').forEach(el => el.addEventListener('change', async () => {
    const r = el.closest('[data-variant]'), on = el.value.trim() !== '';
    try { await post(`/admin/api/variant/${r.dataset.pid}/${r.dataset.variant}`, { track: on, stock: el.value }); flash(el); toast('انحفظ ✓'); } catch {}
  }));
  $$('[data-vadd]').forEach(b => b.addEventListener('click', () => {
    const r = b.closest('[data-variant]');
    askAdd(`/admin/api/product/${r.dataset.pid}/stock`, r, $('[data-vstock]', r), { variant: r.dataset.variant });
  }));
  $$('[data-csave]').forEach(el => el.addEventListener('change', async () => {
    const r = el.closest('[data-choice]');
    try { await post(`/admin/api/choice/${r.dataset.pid}/${r.dataset.choice}`, { [el.dataset.csave]: val(el) }); flash(el); toast('انحفظ ✓'); }
    catch { if (el.type === 'checkbox') el.checked = !el.checked; }
  }));

  // ---- box rules ----
  $('[data-rules]')?.addEventListener('click', async () => {
    const box = $('.rules'), f = n => $(`[name=${n}]`, box);
    try {
      await post(`/admin/api/product/${box.dataset.id}`, { rules: { min: f('min').value, max: f('max').value, discount_pct: f('discount_pct').value,
        min_total: f('min_total').value, repeat: f('repeat').checked } });
      toast('انحفظت القواعد ✓');
    } catch {}
  });

  // ---- product list filters ----
  const pq = $('#pq');
  if (pq) {
    const rows = $$('tbody tr[data-id]');
    const apply = () => {
      const q = pq.value.trim().toLowerCase(), cat = $('#pcat').value, st = $('#pstate').value;
      let n = 0;
      rows.forEach(r => {
        const ok = (!q || r.dataset.name.toLowerCase().includes(q)) && (!cat || r.dataset.cat.split(' ').includes(cat))
          && (!st || r.dataset[st] === '1');
        r.hidden = !ok; n += ok;
      });
      $('#pcount').textContent = `${n} منتج`;
    };
    [pq, $('#pcat'), $('#pstate')].forEach(el => el.addEventListener('input', apply));
    apply();
  }

  // ---- order status buttons ----
  $$('.steps').forEach(box => box.addEventListener('click', async e => {
    const b = e.target.closest('button[data-status]');
    if (!b || b.classList.contains('on')) return;
    if (b.dataset.status === 'cancelled' && !confirm('تلغي الطلب؟ إذا كان مدفوع، الكمية ترجع للمخزون (الفلوس ترجعها من ماي فاتورة).')) return;
    const fd = new FormData(); fd.append('fulfilment', b.dataset.status);
    const r = await fetch(`/admin/order/${box.dataset.order}/status`, { method: 'POST', body: fd, headers: { 'X-Requested-With': 'fetch' } });
    if (!r.ok) return toast('ما تغيّرت الحالة', true);
    $$('button', box).forEach(x => x.classList.toggle('on', x === b));
    toast('تغيرت الحالة: ' + b.textContent + (['preparing', 'out', 'delivered'].includes(b.dataset.status) ? ' · وصل إشعار للزبون' : ''));
  }));

  // ---- delivery: send an order to Armada / Mashkor / the courier company / the shop driver ----
  $$('.cr-bar').forEach(bar => bar.addEventListener('click', async e => {
    const b = e.target.closest('[data-cr]');
    if (!b) return;
    const act = b.dataset.cr;
    if (act === 'cancel' && !confirm('تلغي إرسال هالطلب لشركة التوصيل؟')) return;
    // WhatsApp needs a window opened right on the click (popup blockers), then we point it at the message
    const win = act === 'send' && ['agency', 'driver'].includes(b.dataset.kind) ? window.open('', '_blank') : null;
    b.disabled = true;
    try {
      const j = await post(`/admin/order/${bar.dataset.order}/courier/${act}`, { kind: b.dataset.kind });
      if (win && j.wa) win.location = j.wa; else if (win) win.close();
      toast(j.note || 'تم ✓');
      setTimeout(() => location.reload(), win ? 1200 : 600);
    } catch { if (win) win.close(); b.disabled = false; }
  }));

  // ---- settings: delivery times ----
  $('#addSlot')?.addEventListener('click', () => $('#slots').append($('#slotTpl').content.cloneNode(true)));

  // ---- new paid order alert (checks every 30s) ----
  let last = null;
  const beep = () => {
    try {
      const a = new AudioContext(), o = a.createOscillator(), g = a.createGain();
      o.connect(g); g.connect(a.destination); o.frequency.value = 880; g.gain.value = 0.15;
      o.start(); o.frequency.setValueAtTime(1175, a.currentTime + 0.15); o.stop(a.currentTime + 0.35);
    } catch {}
  };
  const ping = async () => {
    try {
      const j = await (await fetch('/admin/api/ping')).json();
      const badge = $('#newBadge');
      badge.hidden = !j.newCount; badge.textContent = j.newCount;
      if (last !== null && j.last > last) {
        beep(); toast(`🛎 طلب جديد #${j.last} من ${j.name}`);
        document.title = '🛎 طلب جديد · ' + document.title.replace(/^🛎 طلب جديد · /, '');
      }
      last = j.last;
    } catch {}
  };
  ping(); setInterval(ping, 30000);
})();
