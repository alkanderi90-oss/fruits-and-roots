import { useCallback, useEffect, useState } from 'react';
import { FlatList, Pressable, RefreshControl, View, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { C, T, kd, ar } from '../theme';
import { useStore } from '../store';
import { api } from '../api';
import { Button, Empty } from '../components';

const PAY = { paid: ['مدفوع', C.green100, C.green800], pending: ['بانتظار الدفع', C.orange100, '#b35c00'], failed: ['ما تم الدفع', C.red50, C.red] };

export default function Orders({ go }) {
  const { orders, orderPaid } = useStore();
  const [info, setInfo] = useState({});
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    const out = {};
    await Promise.all(orders.slice(0, 20).map(async o => {
      try {
        const r = await api.order(o.publicId);
        if (r.ok) { out[o.publicId] = r.data.order; if (r.data.order.paymentStatus === 'paid') orderPaid(o.publicId); }
      } catch (e) { /* offline */ }
    }));
    setInfo(out);
  }, [orders, orderPaid]);
  useEffect(() => { load(); }, [load]);

  if (!orders.length) return <Empty icon="📦" title="ما عندك طلبات للحين" body="طلباتك من التطبيق بتطلع هني وتقدر تتابع حالتها" action={<Button title="تسوّق الحين" onPress={() => go('shop')} style={{ marginTop: 10 }} />} />;

  return (
    <FlatList
      style={{ backgroundColor: C.cream }}
      data={orders}
      keyExtractor={o => o.publicId}
      contentContainerStyle={{ padding: 16, gap: 10 }}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} tintColor={C.green700} />}
      renderItem={({ item }) => {
        const o = info[item.publicId];
        const pay = o ? PAY[o.paymentStatus] : null;
        return (
          <Pressable onPress={() => go('order', { publicId: item.publicId })} style={st.row}>
            <View style={{ flex: 1, gap: 4 }}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <T w="b" style={{ fontSize: 16 }}>{o ? `طلب #${ar(o.id)}` : 'طلب'}</T>
                {pay ? <View style={[st.chip, { backgroundColor: pay[1] }]}><T w="b" style={{ fontSize: 11.5, color: pay[2] }}>{pay[0]}</T></View> : null}
                {o && o.paymentStatus === 'paid' ? <View style={[st.chip, { backgroundColor: C.green50 }]}><T w="m" style={{ fontSize: 11.5, color: C.green800 }}>{o.fulfilmentLabel}</T></View> : null}
              </View>
              <T style={{ color: C.muted, fontSize: 13 }}>{new Date(item.createdAt).toLocaleDateString('ar-KW', { day: 'numeric', month: 'long' })} · {kd(o ? o.total : item.total)}</T>
            </View>
            <Ionicons name="chevron-back" size={20} color={C.muted} />
          </Pressable>
        );
      }}
    />
  );
}

const st = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: C.white, borderRadius: 18, borderWidth: 1, borderColor: C.line, padding: 16 },
  chip: { borderRadius: 999, paddingHorizontal: 8, paddingVertical: 1 },
});
