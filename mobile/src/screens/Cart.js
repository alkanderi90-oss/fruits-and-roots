import { ScrollView, View, StyleSheet } from 'react-native';
import { Image } from 'expo-image';
import { C, T, kd } from '../theme';
import { useStore, lineId, lineChoices } from '../store';
import { Button, Stepper, Empty } from '../components';

export default function Cart({ go }) {
  const { byId, cart, setQty, totals } = useStore();
  const { keys, sub, del, total, belowMin, settings } = totals;

  if (!keys.length) {
    return <Empty title="سلتك فاضية" body="ابدأ بإضافة منتجاتك من المتجر" action={<Button title="تسوّق الحين" onPress={() => go('shop')} style={{ marginTop: 10 }} />} />;
  }
  const left = settings.freeOver - sub;

  return (
    <View style={{ flex: 1, backgroundColor: C.cream }}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 12 }}>
        <View style={st.progress}>
          <T style={{ fontSize: 14 }}>{left > 0 ? <>باقي <T w="b" style={{ fontSize: 14 }}>{kd(left)}</T> وتحصل توصيل مجاني 🚚</> : '🎉 طلبك عليه توصيل مجاني'}</T>
          <View style={st.bar}><View style={[st.barFill, { width: `${Math.min(100, (sub / settings.freeOver) * 100)}%` }]} /></View>
        </View>

        <View style={st.box}>
          {keys.map((k, i) => {
            const p = byId[lineId(k)], ch = lineChoices(k);
            return (
              <View key={k} style={[st.item, i > 0 && { borderTopWidth: 1, borderColor: C.line }]}>
                <Image source={p.img} style={st.img} contentFit="cover" />
                <View style={{ flex: 1, gap: 2 }}>
                  <T w="sb" style={{ fontSize: 14.5 }}>{p.name}</T>
                  <T style={{ color: C.muted, fontSize: 13 }}>{kd(p.price * cart[k])}</T>
                  {ch.length ? <T style={{ color: C.muted, fontSize: 12, lineHeight: 18 }}>{ch.map(c => byId[c]?.name).join('، ')}</T> : null}
                </View>
                <Stepper small qty={cart[k]} onInc={() => setQty(k, cart[k] + 1)} onDec={() => setQty(k, cart[k] - 1)} />
              </View>
            );
          })}
        </View>
      </ScrollView>

      <View style={st.foot}>
        <Row label="المجموع الفرعي" value={kd(sub)} />
        <Row label="التوصيل" value={del ? kd(del) : 'مجاني'} />
        <Row label="الإجمالي" value={kd(total)} bold />
        {belowMin ? <T style={{ color: C.red, textAlign: 'center', fontSize: 13 }}>الحد الأدنى للطلب {kd(settings.minOrder)} — باقي {kd(settings.minOrder - sub)}</T> : null}
        <Button title="متابعة الطلب" onPress={() => go('checkout')} disabled={belowMin} />
      </View>
    </View>
  );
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
  img: { width: 60, height: 60, borderRadius: 12 },
  foot: { backgroundColor: C.white, borderTopWidth: 1, borderColor: C.line, padding: 16, gap: 6 },
});
