import { Pressable, ScrollView, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { C, T, shadow } from '../theme';

const TRUST_ICONS = ['bicycle-outline', 'leaf-outline', 'card-outline', 'shield-checkmark-outline'];
import { useStore } from '../store';
import { useT } from '../i18n';
import { Button, LangButton, ProductCard } from '../components';
import { API_URL } from '../api';

export default function Home({ go }) {
  const { data, byId, setQty, cart, setBuilderFor, totals } = useStore();
  const { t, d, kd, num, pn, cn, en } = useT();
  const store = data.store || { open: true };
  const announce = en ? store.announce_en : store.announce;
  const { width } = useWindowDimensions();
  const W = Math.min(width, 700);
  const catW = (W - 32 - 3 * 10) / 4;
  const kw = data.products.filter(p => p.cat === 'kw' && p.in_stock);
  const F = data.featured || {};
  const veg = byId[F.veg_box], wedding = byId[F.celebration], bundle = byId[F.custom_box];

  return (
    <ScrollView contentContainerStyle={{ paddingBottom: 30 }} style={{ backgroundColor: C.cream }}>
      <View style={st.announce}>
        {announce ? <T w="m" style={{ color: C.white, fontSize: 13 }}>{announce}</T>
          : <T w="m" style={{ color: C.white, fontSize: 13 }}>{t('announce')}<T w="b" style={{ color: C.gold, fontSize: 13 }}>{veg ? kd(veg.price) : ''}</T>{t('announceEnd')}</T>}
      </View>
      {!store.open ? (
        <View style={st.closed}><T w="sb" style={{ color: '#a3271f', fontSize: 13.5, textAlign: 'center' }}>{(en ? store.closed_msg_en : store.closed_msg) || t('closed')}</T></View>
      ) : null}

      <View style={st.top}>
        <Image source={`${API_URL}/static/img/logo.jpg`} style={st.logo} />
        <View style={{ flex: 1 }}>
          <T w="sb" style={{ fontSize: 18, color: C.green900 }}>{t('brand')}</T>
          <T style={{ fontSize: 12.5, color: C.muted }}>{t('tagline')}</T>
        </View>
        <LangButton />
      </View>

      <Pressable onPress={() => go('shop', { focusSearch: true })} style={st.search}>
        <Ionicons name="search" size={20} color={C.muted} />
        <T style={{ color: C.muted }}>{t('searchPh')}</T>
      </Pressable>

      {/* hero */}
      <View style={st.hero}>
        <View style={st.pill}><T style={{ color: C.white, fontSize: 12.5 }}>{t('heroPill')}</T></View>
        <T w="b" style={st.heroTitle}>{t('heroA')}<T w="b" style={[st.heroTitle, { color: C.gold }]}>{t('heroFresh')}</T>{t('heroB')}</T>
        <T style={{ color: C.white, opacity: 0.9, marginBottom: 16 }}>{t('heroP')}</T>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <Button title={t('shopNow')} onPress={() => go('shop')} style={{ height: 46 }} />
        </View>
        <View style={st.collage}>
          {['ebd7a7744ff4b18e4be2cd4453b2c669', 'b91b778b62e95f6b4e82c8a1b5d90887', '2e56ba234b35d0873de14ecfd7a195cf'].map(h => (
            <Image key={h} source={`${API_URL}/static/img/${h}.jpg`} style={st.collageImg} contentFit="contain" />
          ))}
        </View>
      </View>

      {/* trust */}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16, gap: 10 }} style={{ marginTop: 14 }}>
        {d.trust.map(([, label], i) => (
          <View key={label} style={st.trust}>
            <View style={st.trustIc}><Ionicons name={TRUST_ICONS[i]} size={17} color={C.green900} /></View>
            <T w="m" style={{ fontSize: 13 }}>{label}</T>
          </View>
        ))}
      </ScrollView>

      {/* categories */}
      <Section title={t('catsH')}>
        <View style={st.catGrid}>
          {data.categories.map(c => (
            <Pressable key={c.id} onPress={() => go('shop', { cat: c.id })} style={[st.cat, { width: catW }]}>
              <View style={st.catImg}><Image source={c.icon} style={{ width: '100%', height: '100%' }} contentFit="contain" /></View>
              <T w="m" style={{ fontSize: 12, textAlign: 'center' }} numberOfLines={2}>{cn(c)}</T>
            </Pressable>
          ))}
        </View>
      </Section>

      {/* offers */}
      <Section title={t('offersH')}>
        {veg ? (
          <View style={[st.offer, { backgroundColor: C.green900 }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ color: C.white, fontSize: 18 }}>{t('vegOffer')}</T>
              <T w="b" style={{ color: C.green900, backgroundColor: C.gold, alignSelf: 'flex-start', paddingHorizontal: 8, borderRadius: 8 }}>{kd(veg.price)}</T>
              <Button kind="white" title={cart[veg.id] ? t('added') : t('addToCart')} onPress={() => setQty(veg.id, (cart[veg.id] || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={veg.img} style={st.offerImg} contentFit="contain" />
          </View>
        ) : null}
        {bundle ? (
          <Pressable onPress={() => setBuilderFor(bundle.id)} style={[st.offer, { backgroundColor: C.orange100 }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>{t('buildH')}</T>
              <T style={{ color: C.muted, fontSize: 13.5 }}>{t('buildP')}</T>
              <Button kind="green" title={t('buildBtn')} onPress={() => setBuilderFor(bundle.id)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={bundle.img} style={st.offerImg} contentFit="contain" />
          </Pressable>
        ) : null}
        {wedding ? (
          <View style={[st.offer, { backgroundColor: C.white, ...shadow }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>{pn(wedding)}</T>
              <T w="b" style={{ color: C.red }}>{t('off', { n: num(Math.round((1 - wedding.price / wedding.old) * 100)) })} — {kd(wedding.price)}</T>
              <Button kind="green" title={t('addToCart')} onPress={() => setQty(wedding.id, (cart[wedding.id] || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Image source={wedding.img} style={st.offerImg} contentFit="contain" />
          </View>
        ) : null}
      </Section>

      {/* Kuwaiti */}
      <Section title={t('kwH')} action={() => go('shop', { cat: 'kw' })} actionLabel={t('seeAll')}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ paddingHorizontal: 16, gap: 10 }} style={{ marginHorizontal: -16 }}>
          {kw.map((p, i) => <ProductCard key={p.id} p={p} index={i} width={160} />)}
        </ScrollView>
      </Section>

      <View style={{ paddingHorizontal: 16, marginTop: 20 }}>
        <View style={st.delivery}>
          <T w="b" style={{ color: C.green900, marginBottom: 4 }}>{t('deliveryH')}</T>
          <T style={{ fontSize: 13.5 }}>{t('deliveryFee', { fee: kd(totals.settings.fee), free: kd(totals.settings.freeOver) })}</T>
          <T style={{ fontSize: 13.5 }}>{t('minOrder', { v: kd(totals.settings.minOrder) })}</T>
        </View>
      </View>
    </ScrollView>
  );
}

function Section({ title, children, action, actionLabel }) {
  return (
    <View style={{ paddingHorizontal: 16, marginTop: 24, gap: 12 }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <T w="sb" style={{ fontSize: 19, color: C.ink }}>{title}</T>
        {action ? <Pressable onPress={action} hitSlop={8}><T w="sb" style={{ color: C.green700, fontSize: 14 }}>{actionLabel}</T></Pressable> : null}
      </View>
      {children}
    </View>
  );
}

const st = StyleSheet.create({
  announce: { backgroundColor: C.green900, paddingVertical: 8, paddingHorizontal: 12, alignItems: 'center' },
  closed: { backgroundColor: '#fbe5e3', paddingVertical: 9, paddingHorizontal: 14 },
  top: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16, paddingTop: 14 },
  logo: { width: 46, height: 46, borderRadius: 15 },
  search: { flexDirection: 'row', alignItems: 'center', gap: 10, marginHorizontal: 16, marginTop: 12, height: 50, borderRadius: 16, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 16 },
  hero: { margin: 16, marginBottom: 0, borderRadius: 28, backgroundColor: C.green900, padding: 22, overflow: 'hidden' },
  pill: { alignSelf: 'flex-start', backgroundColor: 'rgba(198,243,107,0.12)', borderRadius: 999, paddingHorizontal: 12, paddingVertical: 4, marginBottom: 12, borderWidth: 1, borderColor: 'rgba(198,243,107,0.3)' },
  heroTitle: { color: C.white, fontSize: 29, lineHeight: 42, marginBottom: 8 },
  collage: { flexDirection: 'row', gap: 8, marginTop: 18 },
  collageImg: { flex: 1, aspectRatio: 1, borderRadius: 18, backgroundColor: C.white },
  trust: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: C.white, borderRadius: 16, paddingStart: 6, paddingEnd: 14, paddingVertical: 6, marginVertical: 4, ...shadow },
  trustIc: { width: 32, height: 32, borderRadius: 11, backgroundColor: C.lime100, alignItems: 'center', justifyContent: 'center' },
  catGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  cat: { backgroundColor: C.white, borderRadius: 20, padding: 6, paddingBottom: 8, gap: 6, alignItems: 'center', ...shadow },
  catImg: { width: '100%', aspectRatio: 1, borderRadius: 15, backgroundColor: C.sand, overflow: 'hidden' },
  offer: { flexDirection: 'row', alignItems: 'center', gap: 12, borderRadius: 26, padding: 16 },
  offerImg: { width: 110, height: 110, borderRadius: 20, backgroundColor: C.white },
  delivery: { backgroundColor: C.white, borderRadius: 22, padding: 16, gap: 2, ...shadow },
});
