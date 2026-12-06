import { useEffect, useMemo, useRef, useState } from 'react';
import { FlatList, Pressable, ScrollView, TextInput, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { C, T, F, inputDir, shadow } from '../theme';
import { useT } from '../i18n';
import { useStore } from '../store';
import { ProductCard, Empty } from '../components';

export default function Shop({ params }) {
  const { data } = useStore();
  const { t, en, num, cn } = useT();
  const [cat, setCat] = useState(params?.cat || 'all');
  const [q, setQ] = useState('');
  const input = useRef(null);
  const { width } = useWindowDimensions();
  const RAIL = width >= 700 ? 104 : 86; // category rail: right side in Arabic, left in English (row follows the app direction)
  const avail = Math.min(width, 1000) - RAIL;
  const cols = avail >= 640 ? 4 : avail >= 460 ? 3 : 2;
  const cardW = (avail - 24 - (cols - 1) * 8) / cols;

  useEffect(() => { if (params?.cat) setCat(params.cat); }, [params?.cat]);
  useEffect(() => { if (params?.focusSearch) setTimeout(() => input.current?.focus(), 250); }, [params?.focusSearch]);

  const list = useMemo(() => {
    const term = q.trim().toLowerCase();
    const hit = p => [p.name, p.name_en].some(n => n && n.toLowerCase().includes(term));
    return data.products.filter(p => (cat === 'all' || term || p.cats.includes(cat)) && (!term || hit(p)));
  }, [data, cat, q]);

  const tabs = [{ id: 'all', name: t('all'), name_en: t('all') }, ...data.categories];

  return (
    <View style={{ flex: 1, backgroundColor: C.cream }}>
      <View style={st.bar}>
        <View style={st.search}>
          <Ionicons name="search" size={20} color={C.muted} />
          <TextInput
            ref={input} value={q} onChangeText={setQ} placeholder={t('searchShort')} placeholderTextColor={C.muted}
            style={[st.input, inputDir(en)]} returnKeyType="search" clearButtonMode="while-editing" accessibilityLabel={t('searchShort')}
          />
        </View>
      </View>
      <View style={{ flex: 1, flexDirection: 'row' }}>
        <ScrollView style={[st.rail, { width: RAIL }]} contentContainerStyle={{ paddingVertical: 8, gap: 4 }} showsVerticalScrollIndicator={false}>
          {tabs.map(tb => {
            const on = cat === tb.id && !q;
            return (
              <Pressable key={tb.id} onPress={() => { setCat(tb.id); setQ(''); }} style={[st.tab, on && st.tabOn]}
                accessibilityRole="tab" accessibilityState={{ selected: on }} accessibilityLabel={cn(tb)}>
                <View style={[st.tabImg, on && { backgroundColor: C.lime }]}>
                  {tb.icon ? <Image source={tb.icon} style={{ width: '100%', height: '100%' }} contentFit="contain" />
                    : <Ionicons name="grid" size={22} color={C.green900} />}
                </View>
                <T w={on ? 'b' : 'm'} style={{ fontSize: 11, lineHeight: 15, textAlign: 'center', color: on ? C.green900 : C.ink }} numberOfLines={2}>{cn(tb)}</T>
              </Pressable>
            );
          })}
        </ScrollView>
      <FlatList
        key={cols}
        data={list}
        numColumns={cols}
        keyExtractor={p => p.id}
        contentContainerStyle={{ padding: 12, gap: 8 }}
        columnWrapperStyle={{ gap: 8 }}
        ListHeaderComponent={<T style={{ color: C.muted, marginBottom: 2 }}>{t('products', { n: num(list.length) })}</T>}
        ListEmptyComponent={<Empty icon="search-outline" title={t('noResults')} body={t('tryOther', { q })} />}
        renderItem={({ item, index }) => <ProductCard p={item} index={index} width={cardW} />}
        keyboardShouldPersistTaps="handled"
        style={{ flex: 1 }}
      />
      </View>
    </View>
  );
}

const st = StyleSheet.create({
  bar: { backgroundColor: C.cream, paddingTop: 12, paddingBottom: 10 },
  search: { flexDirection: 'row', alignItems: 'center', gap: 8, marginHorizontal: 16, height: 48, borderRadius: 16, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 14 },
  input: { flex: 1, fontFamily: F.r, fontSize: 15, color: C.ink, height: '100%' },
  rail: { flexGrow: 0, backgroundColor: C.white, borderTopEndRadius: 20, ...shadow },
  tab: { alignItems: 'center', gap: 4, paddingVertical: 8, paddingHorizontal: 2, marginHorizontal: 5, borderRadius: 14 },
  tabOn: { backgroundColor: '#eef7dc' },
  tabImg: { width: 48, height: 48, borderRadius: 14, backgroundColor: C.cream, alignItems: 'center', justifyContent: 'center', overflow: 'hidden', padding: 4 },
});
