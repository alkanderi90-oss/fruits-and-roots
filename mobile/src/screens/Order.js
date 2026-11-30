import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, AppState, Linking, RefreshControl, ScrollView, View, StyleSheet } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { C, T, kd, ar } from '../theme';
import { useStore } from '../store';
import { api } from '../api';
import { Button } from '../components';
import { Row } from './Cart';

const STEPS = [['new', 'استلمنا طلبك'], ['preparing', 'قيد التجهيز'], ['out', 'مع المندوب'], ['delivered', 'تم التوصيل']];

export default function Order({ params }) {
  const { orderPaid, data } = useStore();
  const [o, setO] = useState(null);
  const [err, setErr] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const r = await api.order(params.publicId);
      if (!r.ok) throw new Error();
      setO(r.data.order); setErr(null);
      if (r.data.order.paymentStatus === 'paid') orderPaid(params.publicId);
    } catch (e) { setErr('ما قدرنا نجيب حالة الطلب. اسحب للتحديث.'); }
  }, [params.publicId, orderPaid]);

  // poll while the payment is pending or the order is on its way; refresh when the app comes back
  useEffect(() => {
    load();
    const t = setInterval(load, 4000);
    const sub = AppState.addEventListener('change', s => s === 'active' && load());
    return () => { clearInterval(t); sub.remove(); };
  }, [load]);

  const payAgain = async () => {
    setBusy(true);
    try {
      const r = await api.payAgain(params.publicId);
      if (r.ok && r.data?.url) { await WebBrowser.openBrowserAsync(r.data.url); load(); }
      else setErr('بوابة الدفع ما ترد، حاول بعد شوي');
    } finally { setBusy(false); }
  };

  if (!o) return <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10 }}>{err ? <T style={{ color: C.red }}>{err}</T> : <ActivityIndicator color={C.green700} />}</View>;

  const paid = o.paymentStatus === 'paid', failed = o.paymentStatus === 'failed';
  const stepIdx = Math.max(0, STEPS.findIndex(s => s[0] === o.fulfilment));
  const head = paid ? ['✅', `شكراً ${o.name}! طلبك وصل`, 'بنجهز طلبك ونوصله في الوقت اللي اخترته.', C.green100]
    : failed ? ['⚠️', 'ما تم الدفع', 'العملية ما اكتملت وما انخصم شي. تقدر تحاول مرة ثانية.', C.red50]
    : ['⏳', 'بانتظار الدفع', 'كمّل الدفع في الصفحة اللي انفتحت، وبتتحدث الحالة هني تلقائياً.', C.orange100];

  return (
    <ScrollView style={{ backgroundColor: C.cream }} contentContainerStyle={{ padding: 16, gap: 14 }}
      refreshControl={<RefreshControl refreshing={false} onRefresh={load} tintColor={C.green700} />}>
      <View style={st.box}>
        <View style={[st.ic, { backgroundColor: head[3] }]}><T style={{ fontSize: 30 }}>{head[0]}</T></View>
        <T w="b" style={{ fontSize: 21, color: C.green900, textAlign: 'center' }}>{head[1]}</T>
        <T style={{ color: C.muted, textAlign: 'center' }}>{head[2]}</T>
        {!paid ? <Button title="حاول الدفع مرة ثانية" onPress={payAgain} loading={busy} style={{ marginTop: 8 }} /> : null}
      </View>

      {paid && o.fulfilment !== 'cancelled' ? (
        <View style={st.box}>
          <T w="b" style={{ fontSize: 16, marginBottom: 6 }}>حالة الطلب</T>
          {STEPS.map(([k, label], i) => {
            const done = i <= stepIdx;
            return (
              <View key={k} style={{ flexDirection: 'row', gap: 12, alignItems: 'flex-start' }}>
                <View style={{ alignItems: 'center' }}>
                  <View style={[st.dot, done && st.dotOn]}>{done ? <T w="b" style={{ color: C.white, fontSize: 12 }}>✓</T> : null}</View>
                  {i < STEPS.length - 1 ? <View style={[st.line, i < stepIdx && { backgroundColor: C.green600 }]} /> : null}
                </View>
                <T w={i === stepIdx ? 'b' : 'r'} style={{ color: done ? C.ink : C.muted, paddingTop: 1 }}>{label}</T>
              </View>
            );
          })}
        </View>
      ) : null}
      {o.fulfilment === 'cancelled' ? <View style={[st.box, { backgroundColor: C.red50 }]}><T w="b" style={{ color: C.red }}>هذا الطلب ملغي</T></View> : null}

      <View style={st.box}>
        <Row label="رقم الطلب" value={`#${ar(o.id)}`} />
        <T style={{ color: C.muted, marginTop: 6 }}>{o.area} — {o.address}</T>
        <T style={{ color: C.muted }}>🕒 {o.slot}</T>
        <View style={{ height: 1, backgroundColor: C.line, marginVertical: 10 }} />
        {o.items.map((i, n) => (
          <View key={n} style={{ marginBottom: 8 }}>
            <Row label={`${i.name} × ${ar(i.qty)}`} value={kd(Number(i.price) * i.qty)} />
            {i.choices ? <T style={{ color: C.muted, fontSize: 12, lineHeight: 18 }}>{i.choices.join('، ')}</T> : null}
          </View>
        ))}
        <Row label="التوصيل" value={Number(o.delivery) ? kd(o.delivery) : 'مجاني'} />
        <View style={{ height: 6 }} />
        <Row label="الإجمالي" value={kd(o.total)} bold />
      </View>

      <Button kind="outline" icon="logo-whatsapp" title="تواصل معنا بالواتساب"
        onPress={() => Linking.openURL(`https://wa.me/${data.whatsapp}?text=${encodeURIComponent('استفسار عن طلب رقم ' + o.id)}`)} />
    </ScrollView>
  );
}

const st = StyleSheet.create({
  box: { backgroundColor: C.white, borderRadius: 20, borderWidth: 1, borderColor: C.line, padding: 18, gap: 4 },
  ic: { width: 64, height: 64, borderRadius: 32, alignSelf: 'center', alignItems: 'center', justifyContent: 'center', marginBottom: 6 },
  dot: { width: 24, height: 24, borderRadius: 12, borderWidth: 2, borderColor: C.line, backgroundColor: C.white, alignItems: 'center', justifyContent: 'center' },
  dotOn: { backgroundColor: C.green600, borderColor: C.green600 },
  line: { width: 2, height: 22, backgroundColor: C.line },
});
