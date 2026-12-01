// Printing long restaurant invoices: split them into A4 pages ourselves, so every page except the
// last ends with a short receipt signature line, and the last page carries the totals and the full
// receipt block. A one-page invoice prints as it is.
(() => {
  const doc = document.querySelector('.inv-doc:not(.statement-doc)');
  if (!doc) return;
  const no = doc.dataset.no || '';

  const mm = n => {  // px for n millimetres (print uses 96 dpi)
    const probe = document.createElement('div');
    probe.style.cssText = `position:absolute;visibility:hidden;height:${n}mm`;
    document.body.append(probe);
    const h = probe.getBoundingClientRect().height;
    probe.parentNode.removeChild(probe);
    return h;
  };

  function build() {
    const old = document.querySelector('.print-pages');
    if (old) old.parentNode.removeChild(old);
    document.body.classList.remove('paginated');

    const limit = mm(297 - 2 * 12) - 2;  // A4 height minus the @page margins
    const box = document.createElement('div');
    box.className = 'print-pages';
    document.body.append(box);

    const head = doc.querySelector('.inv-head'), bill = doc.querySelector('.bill-to');
    const table = doc.querySelector('.inv-table'), rows = [...table.tBodies[0].rows];
    const tail = ['.inv-sum', '.sign', '.inv-foot'].map(s => doc.querySelector(s)).filter(Boolean);
    const miniTpl = doc.querySelector('.page-sign');

    const pages = [];
    let page, content, tbody;
    const newPage = first => {
      page = document.createElement('div'); page.className = 'pp';
      content = document.createElement('div'); content.className = 'inv-doc pp-content';
      page.append(content); box.append(page); pages.push(page);
      if (first) { content.append(head.cloneNode(true), bill.cloneNode(true)); }
      else {
        const c = document.createElement('div'); c.className = 'pp-cont';
        c.textContent = `تابع فاتورة ${no}`;
        content.append(c);
      }
    };
    const newTable = () => {
      const t = table.cloneNode(false);
      t.append(table.tHead.cloneNode(true));
      tbody = document.createElement('tbody'); t.append(tbody);
      content.append(t);
    };
    const miniH = (() => { const m = miniTpl.cloneNode(true); m.hidden = false; box.append(m); const h = m.offsetHeight; box.removeChild(m); return h + 8; })();
    const fits = reserve => content.offsetHeight + reserve <= limit;

    newPage(true); newTable();
    for (const r of rows) {
      const c = r.cloneNode(true);
      tbody.append(c);
      if (!fits(miniH) && tbody.rows.length > 1) {
        tbody.removeChild(c);
        newPage(false); newTable(); tbody.append(c);
      }
    }
    // totals, signature block and footer go together on the last page when they fit
    for (const el of tail) {
      const c = el.cloneNode(true);
      content.append(c);
      if (!fits(0)) {
        content.removeChild(c);
        newPage(false); content.append(c);
      }
    }

    if (pages.length === 1) {  // short invoice: print the normal layout
      box.parentNode.removeChild(box);
      return;
    }
    pages.forEach((p, i) => {
      const last = i === pages.length - 1;
      if (!last) {
        const m = miniTpl.cloneNode(true); m.hidden = false;
        p.append(m);
      }
      const n = document.createElement('div'); n.className = 'pp-num';
      n.textContent = `${no} · صفحة ${i + 1} من ${pages.length}`;
      p.append(n);
    });
    document.body.classList.add('paginated');
  }

  window.addEventListener('beforeprint', build);
  window.addEventListener('afterprint', () => document.body.classList.remove('paginated'));
  // the browser's own print menu skips our buttons, so prepare once fonts are in
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(build);
})();
