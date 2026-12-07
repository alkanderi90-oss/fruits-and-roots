import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { api } from './api';
import { applyDirection } from './i18n';

const Ctx = createContext(null);
export const useStore = () => useContext(Ctx);

async function load(key, fallback) {
  try { const v = await AsyncStorage.getItem(key); return v ? JSON.parse(v) : fallback; } catch (e) { return fallback; }
}
function save(key, value) { AsyncStorage.setItem(key, JSON.stringify(value)).catch(() => {}); }

// Cart keys: "<id>" plain product · "<id>:<variant id>" a size · "<id>|<choice>.<choice>" chosen items
export function parseKey(byId, key) {
  const m = /^(\d+)(?:([:|])(.*))?$/.exec(key) || [];
  const p = byId[m[1]];
  const variant = p && m[2] === ':' ? p.variants.find(v => v.id === m[3]) : null;
  const choices = p && m[2] === '|' && p.options
    ? m[3].split('.').filter(Boolean).map(id => p.options.choices.find(c => c.id === id)).filter(Boolean) : [];
  return { p, sep: m[2] || '', variant, choices, raw: m[3] || '' };
}
const r3 = n => Math.round(n * 1000) / 1000;
// a box's discount (e.g. 5%) comes off after adding up the picks; its minimum is checked after it
export const applyDiscount = (p, price) => (p.options && p.options.discount_pct ? r3(price * (100 - p.options.discount_pct) / 100) : r3(price));
export function linePriceBefore(l) { return r3(l.p.price + l.choices.reduce((s, c) => s + c.price, 0)); }
// already sold below its normal price (box, sale, today's deal, build-your-own discount): no subscription % on top
export function alreadyOff(l) {
  if (l.variant) return !!(l.variant.old && l.variant.old > l.variant.price);
  return l.p.old > l.p.price || !!(l.p.options && l.p.options.discount_pct);
}
export function linePrice(l) {
  if (l.variant) return l.variant.price;
  return applyDiscount(l.p, linePriceBefore(l));
}

export function StoreProvider({ children }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [cart, setCart] = useState({});
  const [orders, setOrders] = useState([]);       // [{publicId, id, total, createdAt}]
  const [customer, setCustomer] = useState({});
  const [ready, setReady] = useState(false);
  const [builderFor, setBuilderFor] = useState(null); // product id of the bundle being built
  const [lang, setLangState] = useState('ar');

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const r = await api.store();
      if (!r.ok) throw new Error('bad status');
      setData(r.data);
    } catch (e) {
      setError('ما قدرنا نوصل للمتجر. تأكد من الإنترنت وحاول مرة ثانية.');
    }
  }, []);

  useEffect(() => {
    (async () => {
      setCart(await load('cart', {}));
      setOrders(await load('orders', []));
      setCustomer(await load('customer', {}));
      const l = await load('lang', 'ar');
      setLangState(l);
      await applyDirection(l);   // may reload the app once so the layout matches the language
      setReady(true);
    })();
    refresh();
  }, [refresh]);

  const byId = useMemo(() => Object.fromEntries((data?.products || []).map(p => [p.id, p])), [data]);

  const validLine = useCallback(key => {
    const l = parseKey(byId, key);
    if (!l.p || !l.p.in_stock) return false;
    if (l.p.variants.length) return !!(l.variant && l.variant.in_stock);
    if (l.p.options) {
      const ids = l.raw.split('.').filter(Boolean), o = l.p.options;
      return l.sep === '|' && l.choices.length === ids.length && (o.repeat || new Set(ids).size === ids.length) &&
        ids.length >= o.min && ids.length <= (o.max || 50) && linePrice(l) >= (o.min_total || 0);
    }
    return !l.sep;
  }, [byId]);

  // drop lines that are no longer valid once the catalog loads
  useEffect(() => {
    if (!data || !ready) return;
    setCart(c => {
      const next = Object.fromEntries(Object.entries(c).filter(([k]) => validLine(k)));
      if (Object.keys(next).length !== Object.keys(c).length) save('cart', next);
      return next;
    });
  }, [data, ready, validLine]);

  const setQty = useCallback((key, q) => {
    setCart(c => {
      const next = { ...c };
      if (q <= 0) delete next[key]; else next[key] = Math.min(q, 50);
      save('cart', next);
      return next;
    });
  }, []);
  const clearCart = useCallback(() => { setCart({}); save('cart', {}); }, []);

  // Totals for a delivery area (far areas can cost more; 0 free-over there = never free).
  // Without an area we use the one remembered from the last order, else the general fee.
  // subPct: weekly subscription ticked at checkout — the server takes that percent off every line that has no other discount (rounded per item)
  const totalsFor = useCallback((area, subPct = 0) => {
    const keys = Object.keys(cart).filter(k => parseKey(byId, k).p);
    const count = keys.reduce((s, k) => s + cart[k], 0);
    const full = Math.round(keys.reduce((s, k) => s + linePrice(parseKey(byId, k)) * cart[k], 0) * 1000) / 1000;
    const sub = subPct ? Math.round(keys.reduce((s, k) => {
      const l = parseKey(byId, k), u = linePrice(l);
      return s + (alreadyOff(l) ? u : Math.round(u * (100 - subPct) * 10) / 1000) * cart[k];
    }, 0) * 1000) / 1000 : full;
    const st = data?.settings || { fee: 0, freeOver: 0, minOrder: 0 };
    const x = (st.areaFees || {})[area];
    const rule = x ? { fee: x.fee, freeOver: x.freeOver, never: x.freeOver === 0 } : { fee: st.fee, freeOver: st.freeOver, never: false };
    const del = sub === 0 || (!rule.never && sub >= rule.freeOver) ? 0 : rule.fee;
    // subscription: the first payment also covers next week's order (same items and delivery)
    const prepay = subPct && sub ? r3(sub + del) : 0;
    return { keys, count, sub, del, total: r3(sub + del + prepay), prepay, belowMin: full > 0 && full < st.minOrder, settings: st, rule, subOff: r3(full - sub) };
  }, [cart, byId, data]);
  const totals = useMemo(() => totalsFor(customer?.area), [totalsFor, customer]);

  const addOrder = useCallback(o => {
    setOrders(list => { const next = [o, ...list.filter(x => x.publicId !== o.publicId)].slice(0, 50); save('orders', next); return next; });
  }, []);
  const saveCustomer = useCallback(c => { setCustomer(c); save('customer', c); }, []);

  // Once an order is paid, empty the cart if it still holds exactly what was ordered
  const orderPaid = useCallback(publicId => {
    const o = orders.find(x => x.publicId === publicId);
    if (o?.cart && JSON.stringify(o.cart) === JSON.stringify(cart)) clearCart();
  }, [orders, cart, clearCart]);

  const setLang = useCallback(async l => {
    setLangState(l); save('lang', l);
    await AsyncStorage.setItem('lang', JSON.stringify(l)).catch(() => {});
    await applyDirection(l);
  }, []);

  const value = {
    data, error, refresh, byId, cart, setQty, clearCart, totals, totalsFor, orders, addOrder,
    customer, saveCustomer, builderFor, setBuilderFor, ready, orderPaid, lang, setLang,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
