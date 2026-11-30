import { useEffect, useMemo, useRef, useState } from 'react';
import { FlatList, Pressable, ScrollView, TextInput, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { C, T, F, ar, inputDir } from '../theme';
import { useStore } from '../store';
import { ProductCard, Empty } from '../components';

export default function Shop({ params }) {
  const { data } = useStore();
  const [cat, setCat] = useState(params?.cat || 'all');
  const [q, setQ] = useState('');
  const input = useRef(null);
  const { width } = useWindowDimensions();
  const cols = width >= 700 ? 4 : width >= 520 ? 3 : 2;
  const cardW = (Math.min(width, 1000) - 32 - (cols - 1) * 10) / cols;

  useEffect(() => { if (params?.cat) setCat(params.cat); }, [params?.cat]);
  useEffect(() => { if (params?.focusSearch) setTimeout(() => input.current?.focus(), 250); }, [params?.focusSearch]);

  const list = useMemo(() => {
    const term = q.trim();
    return data.products.filter(p => (cat === 'all' || term || p.cat === cat) && (!term || p.name.includes(term)));
  }, [data, cat, q]);

  const tabs = [{ id: 'all', name: 'الكل' }, ...data.categories];

  return (
    <View style={{ flex: 1, backgroundColor: C.cream }}>
      <View style={st.bar}>
        <View style={st.search}>
          <Ionicons name="search" size={20} color={C.muted} />
          <TextInput
            ref={input} value={q} onChangeText={setQ} placeholder="دوّر على منتج…" placeholderTextColor={C.muted}
            style={[st.input, inputDir]} returnKeyType="search" clearButtonMode="while-editing" accessibilityLabel="بحث"
          />
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8, paddingHorizontal: 16 }}>
          {tabs.map(t => (
            <Pressable key={t.id} onPress={() => { setCat(t.id); setQ(''); }} style={[st.tab, cat === t.id && !q && st.tabOn]}>
              <T w="m" style={{ fontSize: 14, color: cat === t.id && !q ? C.white : C.ink }}>{t.name}</T>
            </Pressable>
          ))}
        </ScrollView>
      </View>
      <FlatList
        key={cols}
        data={list}
        numColumns={cols}
        keyExtractor={p => p.id}
        contentContainerStyle={{ padding: 16, gap: 10 }}
        columnWrapperStyle={{ gap: 10 }}
        ListHeaderComponent={<T style={{ color: C.muted, marginBottom: 2 }}>{ar(list.length)} منتج</T>}
        ListEmptyComponent={<Empty icon="🥲" title="ما لقينا نتائج" body={`جرّب كلمة ثانية بدل «${q}»`} />}
        renderItem={({ item }) => <ProductCard p={item} width={cardW} />}
        keyboardShouldPersistTaps="handled"
      />
    </View>
  );
}

const st = StyleSheet.create({
  bar: { backgroundColor: C.cream, paddingTop: 12, paddingBottom: 10, gap: 10, borderBottomWidth: 1, borderColor: C.line },
  search: { flexDirection: 'row', alignItems: 'center', gap: 8, marginHorizontal: 16, height: 46, borderRadius: 999, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 14 },
  input: { flex: 1, fontFamily: F.r, fontSize: 15, color: C.ink, height: '100%' },
  tab: { height: 38, paddingHorizontal: 16, borderRadius: 999, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, justifyContent: 'center' },
  tabOn: { backgroundColor: C.green800, borderColor: C.green800 },
});
