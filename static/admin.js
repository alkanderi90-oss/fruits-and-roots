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
  const askAdd = async (url, input, extra = {}) => {
    const n = prompt('كم الكمية اللي وصلت؟');
    if (!n || !/^\d+(\.\d+)?$/.test(n.trim()) || +n === 0) return;
    try { const j = await post(url, { delta: +n, reason: 'add', ...extra }); input.value = j.stock; flash(input); toast(`انضاف ${n} · المخزون ${j.stock}`); }
    catch {}
  };
  $$('[data-add]').forEach(b => b.addEventListener('click', () => {
    const row = b.closest('[data-id]'); askAdd(`/admin/api/product/${row.dataset.id}/stock`, $('[data-stock]', row));
  }));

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
    askAdd(`/admin/api/product/${r.dataset.pid}/stock`, $('[data-vstock]', r), { variant: r.dataset.variant });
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
