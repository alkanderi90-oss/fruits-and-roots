import { ScrollView, View, StyleSheet } from 'react-native';
import { Image } from 'expo-image';
import { C, T } from '../theme';
import { useT } from '../i18n';
import { useStore, parseKey, linePrice } from '../store';
import { Button, Stepper, Empty } from '../components';

export default function Cart({ go }) {
  const { byId, cart, setQty, totals } = useStore();
  const { keys, sub, del, total, belowMin, rule, settings } = totals;
  const { t, kd, pn, vl, ch: chName, sep, num } = useT();

  if (!keys.length) {
    return <Empty title={t('emptyCart')} body={t('emptyCartP')} action={<Button title={t('shopNow')} onPress={() => go('shop')} style={{ marginTop: 10 }} />} />;
  }
  const left = rule.freeOver - sub;

  return (
    <View style={{ flex: 1, backgroundColor: C.cream }}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 12 }}>
        {rule.never ? null : <View style={st.progress}>
          <T style={{ fontSize: 14 }}>{left > 0 ? t('leftFree', { v: kd(left) }) : t('freeOk')}</T>
          <View style={st.bar}><View style={[st.barFill, { width: `${Math.min(100, (sub / rule.freeOver) * 100)}%` }]} /></View>
        </View>}

        <View style={st.box}>
          {keys.map((k, i) => {
            const l = parseKey(byId, k), p = l.p;
            return (
              <View key={k} style={[st.item, i > 0 && { borderTopWidth: 1, borderColor: C.line }]}>
                <Image source={(l.variant && l.variant.img) || p.img} style={st.img} contentFit="contain" />
                <View style={{ flex: 1, gap: 2 }}>
                  <T w="sb" style={{ fontSize: 14.5 }}>{pn(p)}{l.variant ? ` – ${vl(l.variant)}` : ''}</T>
                  <T style={{ color: C.muted, fontSize: 13 }}>{kd(linePrice(l) * cart[k])}</T>
                  {l.choices.length ? <T style={{ color: C.muted, fontSize: 12, lineHeight: 18 }}>{groupNames(l.choices.map(chName), sep, num)}</T> : null}
                </View>
                <Stepper small qty={cart[k]} onInc={() => setQty(k, cart[k] + 1)} onDec={() => setQty(k, cart[k] - 1)} />
              </View>
            );
          })}
        </View>
      </ScrollView>

      <View style={st.foot}>
        <Row label={t('subtotal')} value={kd(sub)} />
        <Row label={t('delivery')} value={del ? kd(del) : t('free')} />
        <Row label={t('total')} value={kd(total)} bold />
        {belowMin ? <T style={{ color: C.red, textAlign: 'center', fontSize: 13 }}>{t('minWarn', { min: kd(settings.minOrder), left: kd(settings.minOrder - sub) })}</T> : null}
        <Button title={t('continue')} onPress={() => go('checkout')} disabled={belowMin} />
      </View>
    </View>
  );
}

// ["موز","موز","كيوي"] -> "موز ×2، كيوي"
function groupNames(names, sep, num) {
  const counts = new Map(); names.forEach(n => counts.set(n, (counts.get(n) || 0) + 1));
  return [...counts].map(([n, k]) => (k > 1 ? `${n} ×${num(k)}` : n)).join(sep);
}

export function Row({ label, value, bold }) {
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
      <T w={bold ? 'b' : 'r'} style={{ color: bold ? C.ink : C.muted, fontSize: bold ? 18 : 15 }}>{label}</T>
      <T w={bold ? 'b' : 'r'} style={{ color: bold ? C.ink : C.muted, fontSize: bold ? 18 : 15 }}>{value}</T>
    </View>
  );
}

const st = StyleSheet.create({
  progress: { backgroundColor: C.green50, borderRadius: 14, padding: 12, gap: 8 },
  bar: { height: 6, backgroundColor: '#dbe7df', borderRadius: 6, overflow: 'hidden' },
  barFill: { height: '100%', backgroundColor: C.green600 },
  box: { backgroundColor: C.white, borderRadius: 18, borderWidth: 1, borderColor: C.line, paddingHorizontal: 14 },
  item: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 12 },
  img: { width: 60, height: 60, borderRadius: 12, backgroundColor: C.white, borderWidth: 1, borderColor: C.line },
  foot: { backgroundColor: C.white, borderTopWidth: 1, borderColor: C.line, padding: 16, gap: 6 },
});
