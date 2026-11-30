import { useEffect, useState } from 'react';
import { FlatList, Modal, Pressable, View, StyleSheet } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { C, T } from '../theme';
import { useT } from '../i18n';
import { useStore } from '../store';
import { Button } from '../components';

// Choice list for products like «مجموعة مخصصة من اختيارك» (pick 20), the custom
// basket (pick 10–15) and the watermelon tray (pick a weight).
export default function Builder({ onAdded }) {
  const { builderFor, setBuilderFor, byId, cart, setQty } = useStore();
  const p = builderFor ? byId[builderFor] : null;
  const [chosen, setChosen] = useState(new Set());
  const insets = useSafeAreaInsets();
  const { t, kd, num, pn, ch, ot, dir } = useT();

  useEffect(() => { setChosen(new Set()); }, [builderFor]);
  if (!p || !p.options) return null;

  const o = p.options, max = o.max || o.choices.length, one = max === 1;
  const n = chosen.size, full = n >= max, ok = n >= o.min && n <= max;
  const total = p.price + o.choices.filter(c => chosen.has(c.id)).reduce((s, c) => s + c.price, 0);
  const subtitle = one ? t('oOne', { t: ot(o) }) : o.min === o.max ? t('oExact', { n: num(o.min) }) : t('oRange', { min: num(o.min), max: num(o.max) });

  const toggle = id => setChosen(s => {
    if (one) return new Set([id]);
    const c = new Set(s); c.has(id) ? c.delete(id) : c.size < max && c.add(id); return c;
  });
  const fillRest = () => setChosen(s => {
    const c = new Set(s); const rest = o.choices.filter(x => !c.has(x.id)).sort(() => Math.random() - 0.5);
    while (c.size < o.min && rest.length) c.add(rest.pop().id); return c;
  });
  const add = () => {
    const key = p.id + '|' + [...chosen].sort((a, b) => a - b).join('.');
    setQty(key, (cart[key] || 0) + 1);
    setBuilderFor(null);
    onAdded?.(t('bundleAdded'));
  };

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
          contentContainerStyle={{ padding: 14, gap: 8 }}
          renderItem={({ item }) => {
            const on = chosen.has(item.id), off = !on && full && !one;
            const price = p.price > 0 ? (item.price ? t('plus', { p: kd(item.price) }) : t('incl')) : kd(item.price);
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
            <T w="m">{one ? t('bTotal', { p: kd(total) }) : `${ok ? t('bDone', { n: num(n) }) : t('bCount', { n: num(n), max: num(max) })} · ${t('bTotal', { p: kd(total) })}`}</T>
            {n && !one ? <Pressable onPress={() => setChosen(new Set())} hitSlop={8}><T w="sb" style={{ color: C.red, fontSize: 13.5 }}>{t('bClear')}</T></Pressable> : null}
          </View>
          {!one ? <View style={st.bar}><View style={[st.barFill, { width: `${(n / max) * 100}%` }]} /></View> : null}
          <View style={{ flexDirection: 'row', gap: 10 }}>
            {!one ? <Button kind="outline" title={t('bFill')} onPress={fillRest} disabled={n >= o.min} style={{ paddingHorizontal: 14 }} /> : null}
            <Button title={ok ? t('bAdd', { p: kd(total) }) : one ? subtitle : t('bMinLeft', { n: num(o.min - n) })} onPress={add} disabled={!ok} style={{ flex: 1 }} />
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
