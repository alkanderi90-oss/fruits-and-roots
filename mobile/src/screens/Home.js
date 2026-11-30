import { Pressable, ScrollView, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { C, T, kd, ar } from '../theme';
import { useStore } from '../store';
import { Button, ProductCard } from '../components';
import { API_URL } from '../api';

export default function Home({ go }) {
  const { data, byId, setQty, cart, setBuilderFor, totals } = useStore();
  const { width } = useWindowDimensions();
  const W = Math.min(width, 700);
  const catW = (W - 32 - 3 * 10) / 4;
  const kw = data.products.filter(p => p.cat === 'kw' && p.in_stock);
  const veg = byId.pk6, wedding = byId.fb1, bundle = byId.pk1;

  return (
    <ScrollView contentContainerStyle={{ paddingBottom: 30 }} style={{ backgroundColor: C.cream }}>
      <View style={st.announce}><T w="m" style={{ color: C.white, fontSize: 13 }}>🥬 مجموعة خضار كاملة بـ <T w="b" style={{ color: C.gold, fontSize: 13 }}>١١.٩٠٠ د.ك</T> فقط</T></View>

      <View style={st.top}>
        <Image source={`${API_URL}/static/img/logo.jpg`} style={st.logo} />
        <View style={{ flex: 1 }}>
          <T w="b" style={{ fontSize: 19, color: C.green900 }}>فروتس اند روتس</T>
          <T style={{ fontSize: 12.5, color: C.muted }}>تذوّق الفرق، تذوّق الطازج</T>
        </View>
      </View>

      <Pressable onPress={() => go('shop', { focusSearch: true })} style={st.search}>
        <Ionicons name="search" size={20} color={C.muted} />
        <T style={{ color: C.muted }}>دوّر على طماطم، مانجو، سلة فواكه…</T>
      </Pressable>

      {/* hero */}
      <View style={st.hero}>
        <View style={st.pill}><T style={{ color: C.white, fontSize: 12.5 }}>🇰🇼 من مزارع الكويت لباب بيتك</T></View>
        <T w="b" style={st.heroTitle}>خضار وفواكه <T w="b" style={[st.heroTitle, { color: C.gold }]}>طازجة</T>{'\n'}توصلك لين البيت</T>
        <T style={{ color: C.white, opacity: 0.9, marginBottom: 16 }}>عشرات الأصناف، سلات فواكه، وأطباق ضيافة لمناسباتك.</T>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <Button title="تسوّق الحين" onPress={() => go('shop')} style={{ height: 46 }} />
        </View>
        <View style={st.collage}>
          {['ebd7a7744ff4b18e4be2cd4453b2c669', 'b91b778b62e95f6b4e82c8a1b5d90887', '2e56ba234b35d0873de14ecfd7a195cf'].map(h => (
            <Image key={h} source={`${API_URL}/static/img/${h}.jpg`} style={st.collageImg} contentFit="contain" />
          ))}
        </View>
      </View>

      {/* trust */}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16, gap: 10 }} style={{ marginTop: 14 }}>
        {[['🚚', 'توصيل لكل الكويت'], ['🌱', 'طازج يومياً'], ['💳', 'كي نت · Apple Pay'], ['↩️', 'ضمان الجودة']].map(([i, t]) => (
          <View key={t} style={st.trust}><T style={{ fontSize: 18 }}>{i}</T><T w="sb" style={{ fontSize: 13 }}>{t}</T></View>
        ))}
      </ScrollView>

      {/* categories */}
      <Section title="تسوّق حسب القسم">
        <View style={st.catGrid}>
          {data.categories.map(c => (
            <Pressable key={c.id} onPress={() => go('shop', { cat: c.id })} style={[st.cat, { width: catW }]}>
              <View style={st.catImg}><Image source={c.icon} style={{ width: '100%', height: '100%' }} contentFit="contain" /></View>
              <T w="sb" style={{ fontSize: 12, textAlign: 'center' }} numberOfLines={2}>{c.name}</T>
            </Pressable>
          ))}
        </View>
      </Section>

      {/* offers */}
      <Section title="عروض وباقات التوفير">
        {veg ? (
          <View style={[st.offer, { backgroundColor: C.green800 }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ color: C.white, fontSize: 18 }}>مجموعة الخضار الأسبوعية</T>
              <T w="b" style={{ color: C.green900, backgroundColor: C.gold, alignSelf: 'flex-start', paddingHorizontal: 8, borderRadius: 8 }}>{kd(veg.price)}</T>
              <Button kind="white" title={cart.pk6 ? 'انضافت ✓' : 'أضف للسلة'} onPress={() => setQty('pk6', (cart.pk6 || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={veg.img} style={st.offerImg} contentFit="contain" />
          </View>
        ) : null}
        {bundle ? (
          <Pressable onPress={() => setBuilderFor('pk1')} style={[st.offer, { backgroundColor: C.orange100 }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>سوّ سلتك بنفسك 🧺</T>
              <T style={{ color: C.muted, fontSize: 13.5 }}>اختر ٢٠ صنف من الخضار والفواكه والورقيات بـ {kd(bundle.price)}</T>
              <Button kind="green" title="ابدأ الاختيار" onPress={() => setBuilderFor('pk1')} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={bundle.img} style={st.offerImg} contentFit="contain" />
          </Pressable>
        ) : null}
        {wedding ? (
          <View style={[st.offer, { backgroundColor: C.white, borderWidth: 1, borderColor: C.line }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>{wedding.name}</T>
              <T w="b" style={{ color: C.red }}>خصم {ar(Math.round((1 - wedding.price / wedding.old) * 100))}٪ — {kd(wedding.price)}</T>
              <Button kind="green" title="أضف للسلة" onPress={() => setQty('fb1', (cart.fb1 || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={wedding.img} style={st.offerImg} contentFit="contain" />
          </View>
        ) : null}
      </Section>

      {/* Kuwaiti */}
      <Section title="خضروات كويتية طازجة 🇰🇼" action={() => go('shop', { cat: 'kw' })}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16, gap: 10 }} style={{ marginHorizontal: -16 }}>
          {kw.map(p => <ProductCard key={p.id} p={p} width={160} />)}
        </ScrollView>
      </Section>

      <View style={{ paddingHorizontal: 16, marginTop: 20 }}>
        <View style={st.delivery}>
          <T w="b" style={{ color: C.green900, marginBottom: 4 }}>🚚 التوصيل</T>
          <T style={{ fontSize: 13.5 }}>رسوم التوصيل {kd(totals.settings.fee)} — مجاني للطلبات فوق {kd(totals.settings.freeOver)}</T>
          <T style={{ fontSize: 13.5 }}>الحد الأدنى للطلب {kd(totals.settings.minOrder)}</T>
        </View>
      </View>
    </ScrollView>
  );
}

function Section({ title, children, action }) {
  return (
    <View style={{ paddingHorizontal: 16, marginTop: 24, gap: 12 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <T w="b" style={{ fontSize: 20, color: C.green900 }}>{title}</T>
        {action ? <Pressable onPress={action} hitSlop={8}><T w="sb" style={{ color: C.green700, fontSize: 14 }}>عرض الكل</T></Pressable> : null}
      </View>
      {children}
    </View>
  );
}

const st = StyleSheet.create({
  announce: { backgroundColor: C.green900, paddingVertical: 8, alignItems: 'center' },
  top: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16, paddingTop: 14 },
  logo: { width: 48, height: 48, borderRadius: 24, borderWidth: 2, borderColor: C.green100 },
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, marginHorizontal: 16, marginTop: 12, height: 48, borderRadius: 999, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 16 },
  hero: { margin: 16, marginBottom: 0, borderRadius: 26, backgroundColor: C.green800, padding: 22, overflow: 'hidden' },
  pill: { alignSelf: 'flex-start', backgroundColor: 'rgba(255,255,255,0.14)', borderRadius: 999, paddingHorizontal: 12, paddingVertical: 4, marginBottom: 12, borderWidth: 1, borderColor: 'rgba(255,255,255,0.25)' },
  heroTitle: { color: C.white, fontSize: 30, lineHeight: 44, marginBottom: 8 },
  collage: { flexDirection: 'row', gap: 8, marginTop: 18 },
  collageImg: { flex: 1, aspectRatio: 1, borderRadius: 16, backgroundColor: C.white },
  trust: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: C.white, borderRadius: 14, borderWidth: 1, borderColor: C.line, paddingHorizontal: 12, paddingVertical: 10 },
  catGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  cat: { backgroundColor: C.white, borderRadius: 16, borderWidth: 1, borderColor: C.line, padding: 6, gap: 6, alignItems: 'center' },
  catImg: { width: '100%', aspectRatio: 1, borderRadius: 12, backgroundColor: C.sand, overflow: 'hidden' },
  offer: { flexDirection: 'row', alignItems: 'center', gap: 12, borderRadius: 22, padding: 16 },
  offerImg: { width: 110, height: 110, borderRadius: 16, backgroundColor: C.white },
  delivery: { backgroundColor: C.green50, borderRadius: 16, padding: 16, gap: 2 },
});
