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

// Cart keys: "fr1" for a normal item, "pk1|fr1.vg2..." for a bundle the customer built
export const lineId = key => key.split('|')[0];
export const lineChoices = key => (key.split('|')[1] || '').split('.').filter(Boolean);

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
    const p = byId[lineId(key)];
    if (!p || !p.in_stock) return false;
    if (!p.builder) return !key.includes('|');
    const ch = lineChoices(key);
    return ch.length === p.builder.pick && new Set(ch).size === ch.length &&
      ch.every(id => byId[id] && byId[id].in_stock && p.builder.from.includes(byId[id].cat));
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

  const totals = useMemo(() => {
    const keys = Object.keys(cart).filter(k => byId[lineId(k)]);
    const count = keys.reduce((s, k) => s + cart[k], 0);
    const sub = Math.round(keys.reduce((s, k) => s + byId[lineId(k)].price * cart[k], 0) * 1000) / 1000;
    const st = data?.settings || { fee: 0, freeOver: 0, minOrder: 0 };
    const del = sub === 0 || sub >= st.freeOver ? 0 : st.fee;
    return { keys, count, sub, del, total: sub + del, belowMin: sub > 0 && sub < st.minOrder, settings: st };
  }, [cart, byId, data]);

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
    data, error, refresh, byId, cart, setQty, clearCart, totals, orders, addOrder,
    customer, saveCustomer, builderFor, setBuilderFor, ready, orderPaid, lang, setLang,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
