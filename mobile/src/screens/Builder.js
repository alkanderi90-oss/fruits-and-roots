import { useEffect, useState } from 'react';
import { FlatList, Modal, Pressable, View, StyleSheet } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { C, T } from '../theme';
import { useT } from '../i18n';
import { useStore, applyDiscount } from '../store';
import { Button, Stepper } from '../components';

// Choice list for products like «مجموعة مخصصة من اختيارك» (12+ items, repeats allowed,
// at least 10 KD), the custom basket (pick 10–15) and the watermelon tray (pick a weight).
export default function Builder({ onAdded }) {
  const { builderFor, setBuilderFor, byId, cart, setQty } = useStore();
  const p = builderFor ? byId[builderFor] : null;
  const [picks, setPicks] = useState({});   // choice id -> times picked
  const insets = useSafeAreaInsets();
  const { t, kd, num, pn, ch, ot, dir, sep } = useT();

  useEffect(() => { setPicks({}); }, [builderFor]);
  if (!p || !p.options) return null;

  const o = p.options, max = o.max || (o.repeat ? 50 : o.choices.length), one = max === 1;
  const minTotal = o.min_total || 0;
  const n = Object.values(picks).reduce((a, b) => a + b, 0);
  const before = Math.round((p.price + o.choices.reduce((s, c) => s + c.price * (picks[c.id] || 0), 0)) * 1000) / 1000;
  const total = applyDiscount(p, before);
  const full = n >= max, ok = n >= o.min && n <= max && total >= minTotal;
  const off = o.discount_pct && n ? ` (${t('off', { n: num(o.discount_pct) })}${sep}${t('was', { p: kd(before) })})` : '';
  const subtitle = one ? t('oOne', { t: ot(o) })
    : o.repeat && o.max === o.min ? t('oExactRepeat', { n: num(o.min) })
    : o.repeat && o.max ? t('oRangeRepeat', { min: num(o.min), max: num(o.max) }) + (minTotal ? t('oMinTotal', { v: kd(minTotal) }) : '')
    : o.repeat ? t('oMinRepeat', { n: num(o.min), v: kd(minTotal) })
    : o.min === o.max ? t('oExact', { n: num(o.min) }) : t('oRange', { min: num(o.min), max: num(o.max) });

  const change = (id, d) => setPicks(s => {
    const k = Math.max(0, (s[id] || 0) + d), next = { ...s };
    if (k) next[id] = k; else delete next[id];
    return next;
  });
  const toggle = id => setPicks(s => (one ? { [id]: 1 } : s[id] ? (({ [id]: _, ...rest }) => rest)(s) : (n < max ? { ...s, [id]: 1 } : s)));
  const fillRest = () => setPicks(s => {
    const next = { ...s };
    const count = () => Object.values(next).reduce((a, b) => a + b, 0);
    const price = () => applyDiscount(p, p.price + o.choices.reduce((acc, c) => acc + c.price * (next[c.id] || 0), 0));
    const pool = o.choices.filter(c => o.repeat || !next[c.id]).sort(() => Math.random() - 0.5);
    for (let i = 0; (count() < o.min || price() < minTotal) && count() < max && pool.length && i < 200; i++) {  // price() = what the customer pays
      const c = pool[i % pool.length];
      if (!o.repeat && next[c.id]) continue;
      next[c.id] = (next[c.id] || 0) + 1;
    }
    return next;
  });
  const add = () => {
    const ids = Object.entries(picks).flatMap(([id, k]) => Array(k).fill(id)).sort((a, b) => a - b);
    const key = p.id + '|' + ids.join('.');
    setQty(key, (cart[key] || 0) + 1);
    setBuilderFor(null);
    onAdded?.(t('bundleAdded'));
  };
  const addLabel = ok ? t('bAdd', { p: kd(total) })
    : n < o.min ? (one ? subtitle : t('bMinLeft', { n: num(o.min - n) }))
    : t('bNeedTotal', { v: kd(minTotal), left: kd(minTotal - total) });
  const progress = Math.min(1, Math.max(n / (o.repeat ? o.min : max), minTotal ? total / minTotal : 0));

  return (
    <Modal visible animationType="slide" presentationStyle="pageSheet" onRequestClose={() => setBuilderFor(null)}>
      <View style={[{ flex: 1, backgroundColor: C.white, paddingTop: insets.top ? 8 : 0 }, dir]}>
        <View style={st.head}>
          <View style={{ flex: 1 }}>
            <T w="b" style={{ fontSize: 20, color: C.green900 }}>{pn(p)}</T>
            <T style={{ color: C.muted, fontSize: 13.5 }}>{subtitle}</T>
          </View>
          <Pressable onPress={() => setBuilderFor(null)} style={st.close} accessibilityLabel={t('close')}><Ionicons name="close" size={22} color={C.ink} /></Pressable>
        </View>

        <FlatList
          data={o.choices}
          keyExtractor={c => c.id}
          extraData={picks}
          contentContainerStyle={{ padding: 14, gap: 8 }}
          renderItem={({ item }) => {
            const k = picks[item.id] || 0, on = k > 0, off = !on && full && !one;
            const price = p.price > 0 ? (item.price ? t('plus', { p: kd(item.price) }) : t('incl')) : kd(item.price);
            if (o.repeat) {
              return (
                <View style={[st.row, on && st.rowOn]}>
                  <T w="sb" style={{ flex: 1, fontSize: 14.5 }}>{ch(item)}</T>
                  <T w="sb" style={{ color: C.green800, fontSize: 13 }}>{price}</T>
                  <Stepper small qty={k} onInc={() => !full && change(item.id, 1)} onDec={() => change(item.id, -1)} />
                </View>
              );
            }
            return (
              <Pressable onPress={() => toggle(item.id)} disabled={off} accessibilityRole={one ? 'radio' : 'checkbox'}
                accessibilityState={{ checked: on, disabled: off }} style={[st.row, on && st.rowOn, off && { opacity: 0.4 }]}>
                <View style={[st.chk, one && { borderRadius: 12 }, on && st.chkOn]}>{on ? <Ionicons name="checkmark" size={15} color={C.white} /> : null}</View>
                <T w="sb" style={{ flex: 1, fontSize: 14.5 }}>{ch(item)}</T>
                <T w="sb" style={{ color: C.green800, fontSize: 13 }}>{price}</T>
              </Pressable>
            );
          }}
        />

        <View style={[st.foot, { paddingBottom: 14 + insets.bottom }]}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
            <T w="m">{one ? t('bTotal', { p: kd(total) })
              : `${o.repeat && !o.max ? t('bPicked', { n: num(n) }) : ok ? t('bDone', { n: num(n) }) : t('bCount', { n: num(n), max: num(max) })} · ${t('bTotal', { p: kd(total) })}${off}`}</T>
            {n && !one ? <Pressable onPress={() => setPicks({})} hitSlop={8}><T w="sb" style={{ color: C.red, fontSize: 13.5 }}>{t('bClear')}</T></Pressable> : null}
          </View>
          {!one ? <View style={st.bar}><View style={[st.barFill, { width: `${progress * 100}%` }]} /></View> : null}
          <View style={{ flexDirection: 'row', gap: 10 }}>
            {!one ? <Button kind="outline" title={t('bFill')} onPress={fillRest} disabled={ok} style={{ paddingHorizontal: 14 }} /> : null}
            <Button title={addLabel} onPress={add} disabled={!ok} style={{ flex: 1 }} />
          </View>
        </View>
      </View>
    </Modal>
  );
}

const st = StyleSheet.create({
  head: { flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingHorizontal: 16, paddingTop: 16, paddingBottom: 4 },
  close: { width: 42, height: 42, borderRadius: 21, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 12, borderWidth: 2, borderColor: C.line, borderRadius: 14, paddingHorizontal: 12, minHeight: 56, backgroundColor: C.white },
  rowOn: { borderColor: C.green600, backgroundColor: C.green50 },
  chk: { width: 24, height: 24, borderRadius: 7, borderWidth: 2, borderColor: C.line, backgroundColor: C.white, alignItems: 'center', justifyContent: 'center' },
  chkOn: { backgroundColor: C.green600, borderColor: C.green600 },
  foot: { borderTopWidth: 1, borderColor: C.line, paddingHorizontal: 16, paddingTop: 12, gap: 10, backgroundColor: C.white },
  bar: { height: 6, backgroundColor: '#dbe7df', borderRadius: 6, overflow: 'hidden' },
  barFill: { height: '100%', backgroundColor: C.green600, borderRadius: 6 },
});
