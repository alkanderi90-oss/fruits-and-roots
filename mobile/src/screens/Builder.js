import { useEffect, useMemo, useState } from 'react';
import { FlatList, Modal, Pressable, ScrollView, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Image } from 'expo-image';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { C, T, kd, ar } from '../theme';
import { useStore } from '../store';
import { Button } from '../components';

const TAB_NAMES = { vg: 'خضار', kw: 'خضروات كويتية', fr: 'فواكه', lv: 'ورقيات' };

// "Pick N items" sheet for bundles such as «مجموعة مخصصة من اختيارك»
export default function Builder({ onAdded }) {
  const { builderFor, setBuilderFor, byId, data, cart, setQty } = useStore();
  const p = builderFor ? byId[builderFor] : null;
  const [chosen, setChosen] = useState(new Set());
  const [tab, setTab] = useState('all');
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const cols = width >= 600 ? 5 : 3;
  const tileW = (Math.min(width, 760) - 28 - (cols - 1) * 8) / cols;

  useEffect(() => { setChosen(new Set()); setTab('all'); }, [builderFor]);

  const eligible = useMemo(() => !p ? [] :
    data.products.filter(x => p.builder.from.includes(x.cat) && x.in_stock), [p, data]);
  if (!p) return null;

  const max = p.builder.pick, n = chosen.size, full = n >= max;
  const list = eligible.filter(x => tab === 'all' || x.cat === tab);
  const toggle = id => setChosen(s => { const c = new Set(s); c.has(id) ? c.delete(id) : c.size < max && c.add(id); return c; });
  const fillRest = () => setChosen(s => {
    const c = new Set(s); const rest = eligible.filter(x => !c.has(x.id)).sort(() => Math.random() - 0.5);
    while (c.size < max && rest.length) c.add(rest.pop().id); return c;
  });
  const add = () => {
    const key = p.id + '|' + [...chosen].sort().join('.');
    setQty(key, (cart[key] || 0) + 1);
    setBuilderFor(null);
    onAdded?.('انضافت المجموعة للسلة ✓');
  };

  return (
    <Modal visible animationType="slide" presentationStyle="pageSheet" onRequestClose={() => setBuilderFor(null)} transparent={false}>
      <View style={{ flex: 1, backgroundColor: C.white, paddingTop: insets.top ? 8 : 0 }}>
        <View style={st.head}>
          <View style={{ flex: 1 }}>
            <T w="b" style={{ fontSize: 20, color: C.green900 }}>{p.name}</T>
            <T style={{ color: C.muted, fontSize: 13.5 }}>اختر {ar(max)} صنف مختلف — السعر {kd(p.price)}</T>
          </View>
          <Pressable onPress={() => setBuilderFor(null)} style={st.close} accessibilityLabel="إغلاق"><Ionicons name="close" size={22} color={C.ink} /></Pressable>
        </View>

        <View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, paddingHorizontal: 14, paddingVertical: 8 }}>
            {['all', ...p.builder.from].map(t => (
              <Pressable key={t} onPress={() => setTab(t)} style={[st.tab, tab === t && st.tabOn]}>
                <T w="m" style={{ fontSize: 14, color: tab === t ? C.white : C.ink }}>{t === 'all' ? 'الكل' : TAB_NAMES[t] || t}</T>
              </Pressable>
            ))}
          </ScrollView>
        </View>

        <FlatList
          key={cols}
          data={list}
          numColumns={cols}
          keyExtractor={x => x.id}
          contentContainerStyle={{ padding: 14, gap: 8 }}
          columnWrapperStyle={{ gap: 8 }}
          renderItem={({ item }) => {
            const on = chosen.has(item.id), off = !on && full;
            return (
              <Pressable onPress={() => toggle(item.id)} disabled={off} accessibilityState={{ selected: on, disabled: off }}
                style={[st.pick, { width: tileW }, on && st.pickOn, off && { opacity: 0.4 }]}>
                <View style={[st.chk, on && st.chkOn]}>{on ? <Ionicons name="checkmark" size={15} color={C.white} /> : null}</View>
                <Image source={item.img} style={{ width: '100%', aspectRatio: 1, borderRadius: 10 }} contentFit="contain" />
                <T w="sb" style={{ fontSize: 12.5, textAlign: 'center', lineHeight: 18 }} numberOfLines={2}>{item.name}</T>
                {item.origin ? <T style={{ fontSize: 11, color: C.muted, textAlign: 'center' }} numberOfLines={1}>{item.origin}</T> : null}
              </Pressable>
            );
          }}
        />

        <View style={[st.foot, { paddingBottom: 14 + insets.bottom }]}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
            <T w="m">{full ? `✅ اخترت ${ar(max)} صنف` : `اخترت ${ar(n)} من ${ar(max)}`}</T>
            {n ? <Pressable onPress={() => setChosen(new Set())} hitSlop={8}><T w="sb" style={{ color: C.red, fontSize: 13.5 }}>مسح الاختيار</T></Pressable> : null}
          </View>
          <View style={st.bar}><View style={[st.barFill, { width: `${(n / max) * 100}%` }]} /></View>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Button kind="outline" title="🎲 كمّل لي الباقي" onPress={fillRest} disabled={full} style={{ paddingHorizontal: 14 }} />
            <Button title={full ? `أضف للسلة — ${kd(p.price)}` : `باقي ${ar(max - n)} صنف`} onPress={add} disabled={!full} style={{ flex: 1 }} />
          </View>
        </View>
      </View>
    </Modal>
  );
}

const st = StyleSheet.create({
  head: { flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingHorizontal: 16, paddingTop: 16, paddingBottom: 4 },
  close: { width: 42, height: 42, borderRadius: 21, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
  tab: { height: 36, paddingHorizontal: 14, borderRadius: 999, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, justifyContent: 'center' },
  tabOn: { backgroundColor: C.green800, borderColor: C.green800 },
  pick: { borderWidth: 2, borderColor: C.line, borderRadius: 16, padding: 6, paddingBottom: 8, backgroundColor: C.white, gap: 2 },
  pickOn: { borderColor: C.green600, backgroundColor: C.green50 },
  chk: { position: 'absolute', top: 6, start: 6, zIndex: 2, width: 24, height: 24, borderRadius: 12, borderWidth: 2, borderColor: C.line, backgroundColor: C.white, alignItems: 'center', justifyContent: 'center' },
  chkOn: { backgroundColor: C.green600, borderColor: C.green600 },
  foot: { borderTopWidth: 1, borderColor: C.line, paddingHorizontal: 16, paddingTop: 12, gap: 10, backgroundColor: C.white },
  bar: { height: 6, backgroundColor: '#dbe7df', borderRadius: 6, overflow: 'hidden' },
  barFill: { height: '100%', backgroundColor: C.green600, borderRadius: 6 },
});
