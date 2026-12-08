import { useEffect, useRef, useState } from 'react';
import { Animated, Easing, Pressable, ScrollView, View, StyleSheet, useWindowDimensions } from 'react-native';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { C, T, shadow } from '../theme';

const TRUST_ICONS = ['bicycle-outline', 'leaf-outline', 'card-outline', 'shield-checkmark-outline'];
import { useStore } from '../store';
import { useT } from '../i18n';
import { Button, LangButton, ProductCard } from '../components';
import HeroArt from '../HeroArt';
import { ND, calm } from '../motion';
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
  // every value box in stock, biggest saving first
  const boxes = data.products.filter(p => p.cats.includes('pk') && p.in_stock && p.old > p.price)
    .sort((a, b) => (b.old - b.price) - (a.old - a.price));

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
        <HeroArt />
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
          <OfferIn i={0} style={[st.offer, { backgroundColor: C.green900, overflow: 'hidden' }]}>
            <Glow />
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ color: C.white, fontSize: 18 }}>{t('vegOffer')}</T>
              <View style={{ flexDirection: 'row', gap: 6, alignItems: 'center', flexWrap: 'wrap' }}>
                <T w="b" style={{ color: C.green900, backgroundColor: C.gold, paddingHorizontal: 8, borderRadius: 8 }}>{kd(veg.price)}</T>
                {veg.old > veg.price ? <T style={{ color: 'rgba(255,255,255,.6)', textDecorationLine: 'line-through', fontSize: 13 }}>{kd(veg.old)}</T> : null}
              </View>
              {veg.old > veg.price ? <SaveChip text={t('saveChip', { v: kd(veg.old - veg.price) })} /> : null}
              <Button kind="white" title={cart[veg.id] ? t('added') : t('addToCart')} onPress={() => setQty(veg.id, (cart[veg.id] || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Float><Image source={veg.img} style={st.offerImg} contentFit="contain" /></Float>
          </OfferIn>
        ) : null}
        {bundle ? (
          <OfferIn i={1}><Pressable onPress={() => setBuilderFor(bundle.id)} style={[st.offer, { backgroundColor: C.orange100 }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>{t('buildH')}</T>
              <T style={{ color: C.muted, fontSize: 13.5 }}>{t('buildP')}</T>
              <Button kind="green" title={t('buildBtn')} onPress={() => setBuilderFor(bundle.id)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Float delay={700}><Image source={bundle.img} style={st.offerImg} contentFit="contain" /></Float>
          </Pressable></OfferIn>
        ) : null}
        {wedding ? (
          <OfferIn i={2} style={[st.offer, { backgroundColor: C.white, ...shadow }]}>
            <View style={{ flex: 1, gap: 6 }}>
              <T w="b" style={{ fontSize: 18 }}>{pn(wedding)}</T>
              <T w="b" style={{ color: wedding.old > wedding.price ? C.red : C.green800 }}>{wedding.old > wedding.price ? `${t('off', { n: num(Math.round((1 - wedding.price / wedding.old) * 100)) })} — ` : ''}{kd(wedding.price)}</T>
              <Button kind="green" title={t('addToCart')} onPress={() => setQty(wedding.id, (cart[wedding.id] || 0) + 1)} style={{ height: 40, alignSelf: 'flex-start', marginTop: 6 }} />
            </View>
            <Float delay={1400}><Image source={wedding.img} style={st.offerImg} contentFit="contain" /></Float>
          </OfferIn>
        ) : null}
        {boxes.length > 1 ? <BoxRow boxes={boxes} title={t('boxesH')} en={en} W={W} /> : null}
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

// Offer card: slides up into place one after another
function OfferIn({ i, style, children }) {
  const v = useRef(new Animated.Value(calm() ? 1 : 0)).current;
  useEffect(() => {
    if (calm()) return;
    Animated.timing(v, { toValue: 1, duration: 560, delay: 120 + i * 140, easing: Easing.out(Easing.back(1.2)), useNativeDriver: ND }).start();
  }, []);
  return (
    <Animated.View style={[style, { opacity: v, transform: [
      { translateY: v.interpolate({ inputRange: [0, 1], outputRange: [26, 0] }) },
      { scale: v.interpolate({ inputRange: [0, 1], outputRange: [0.96, 1] }) }] }]}>
      {children}
    </Animated.View>
  );
}

// A slow up-and-down float for the offer photos
function Float({ delay = 0, children }) {
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (calm()) return;
    const loop = Animated.loop(Animated.sequence([
      Animated.timing(v, { toValue: 1, duration: 2200, easing: Easing.inOut(Easing.sin), useNativeDriver: ND }),
      Animated.timing(v, { toValue: 0, duration: 2200, easing: Easing.inOut(Easing.sin), useNativeDriver: ND }),
    ]));
    const t = setTimeout(() => loop.start(), delay);
    return () => { clearTimeout(t); loop.stop(); };
  }, []);
  return (
    <Animated.View style={{ transform: [
      { translateY: v.interpolate({ inputRange: [0, 1], outputRange: [0, -7] }) },
      { rotate: v.interpolate({ inputRange: [0, 1], outputRange: ['-1.5deg', '1.5deg'] }) }] }}>
      {children}
    </Animated.View>
  );
}

// Soft lime light drifting behind the green card
function Glow() {
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (calm()) return;
    const loop = Animated.loop(Animated.sequence([
      Animated.timing(v, { toValue: 1, duration: 4200, easing: Easing.inOut(Easing.quad), useNativeDriver: ND }),
      Animated.timing(v, { toValue: 0, duration: 4200, easing: Easing.inOut(Easing.quad), useNativeDriver: ND }),
    ]));
    loop.start();
    return () => loop.stop();
  }, []);
  return (
    <Animated.View pointerEvents="none" style={[st.glow, { transform: [
      { translateX: v.interpolate({ inputRange: [0, 1], outputRange: [-30, 40] }) },
      { scale: v.interpolate({ inputRange: [0, 1], outputRange: [1, 1.25] }) }] }]} />
  );
}

// «وفّر …» chip with a gentle heartbeat
function SaveChip({ text }) {
  const v = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    if (calm()) return;
    const loop = Animated.loop(Animated.sequence([
      Animated.timing(v, { toValue: 1.08, duration: 380, useNativeDriver: ND }),
      Animated.timing(v, { toValue: 1, duration: 380, useNativeDriver: ND }),
      Animated.delay(1600),
    ]));
    loop.start();
    return () => loop.stop();
  }, []);
  return (
    <Animated.View style={[st.saveChip, { transform: [{ scale: v }] }]}>
      <Ionicons name="pricetag" size={12} color={C.green900} />
      <T w="b" style={{ fontSize: 12.5, color: C.green900 }}>{text}</T>
    </Animated.View>
  );
}

// Row of every value box: moves on by itself, stops for a while once touched
function BoxRow({ boxes, title, en, W }) {
  const ref = useRef(null);
  const [at, setAt] = useState(0);
  const atRef = useRef(0);
  const held = useRef(0);
  const n = boxes.length;
  const cardW = Math.min(170, (W - 32) * 0.46), gap = 10, step = cardW + gap;
  // the row itself is laid out left-to-right; in Arabic the order is flipped so the first box sits on the right
  const list = en ? boxes : [...boxes].reverse();
  const xOf = i => (en ? i : n - 1 - i) * step;
  const go = (i, animated = true) => {
    i = (i + n) % n; atRef.current = i; setAt(i);
    ref.current && ref.current.scrollTo({ x: xOf(i), animated });
  };
  useEffect(() => {
    if (!en) setTimeout(() => go(0, false), 0);
    if (calm()) return;
    const id = setInterval(() => { if (Date.now() > held.current) go(atRef.current + 1); }, 3800);
    return () => clearInterval(id);
  }, [en, n]);
  const hold = () => { held.current = Date.now() + 9000; };
  const settle = e => {
    const p = Math.round(e.nativeEvent.contentOffset.x / step);
    const i = Math.max(0, Math.min(n - 1, en ? p : n - 1 - p));
    atRef.current = i; setAt(i);
  };
  return (
    <View style={{ marginTop: 6, gap: 10 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
        <T w="b" style={{ fontSize: 16.5 }}>{title}</T>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          <Pressable onPress={() => { hold(); go(atRef.current - 1); }} style={st.navBtn} accessibilityRole="button" accessibilityLabel={en ? 'Previous' : 'السابق'} hitSlop={6}>
            <Ionicons name={en ? 'chevron-back' : 'chevron-forward'} size={18} color={C.green900} />
          </Pressable>
          <Pressable onPress={() => { hold(); go(atRef.current + 1); }} style={st.navBtn} accessibilityRole="button" accessibilityLabel={en ? 'Next' : 'التالي'} hitSlop={6}>
            <Ionicons name={en ? 'chevron-forward' : 'chevron-back'} size={18} color={C.green900} />
          </Pressable>
        </View>
      </View>
      <ScrollView ref={ref} horizontal showsHorizontalScrollIndicator={false} decelerationRate="fast"
        snapToInterval={step} snapToAlignment="start" disableIntervalMomentum
        onScrollBeginDrag={hold} onTouchStart={hold} onMomentumScrollEnd={settle}
        style={{ direction: 'ltr', marginHorizontal: -16 }} contentContainerStyle={{ paddingHorizontal: 16, gap }}>
        {list.map((p, i) => (
          <View key={p.id} style={{ direction: en ? 'ltr' : 'rtl' }}>
            <ProductCard p={p} index={i} width={cardW} />
          </View>
        ))}
      </ScrollView>
      <View style={{ flexDirection: 'row', justifyContent: 'center', gap: 5 }}>
        {boxes.map((p, i) => (
          <Pressable key={p.id} onPress={() => { hold(); go(i); }} hitSlop={5} accessibilityLabel={String(i + 1)}>
            <View style={[st.dot, i === at && st.dotOn]} />
          </Pressable>
        ))}
      </View>
    </View>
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
  trust: { flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: C.white, borderRadius: 16, paddingStart: 6, paddingEnd: 14, paddingVertical: 6, marginVertical: 4, ...shadow },
  trustIc: { width: 32, height: 32, borderRadius: 11, backgroundColor: C.lime100, alignItems: 'center', justifyContent: 'center' },
  catGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  cat: { backgroundColor: C.white, borderRadius: 20, padding: 6, paddingBottom: 8, gap: 6, alignItems: 'center', ...shadow },
  catImg: { width: '100%', aspectRatio: 1, borderRadius: 15, backgroundColor: C.sand, overflow: 'hidden' },
  offer: { flexDirection: 'row', alignItems: 'center', gap: 12, borderRadius: 26, padding: 16 },
  glow: { position: 'absolute', width: 220, height: 220, borderRadius: 110, backgroundColor: 'rgba(198,243,107,.16)', top: -90, left: -40 },
  saveChip: { flexDirection: 'row', alignItems: 'center', gap: 4, alignSelf: 'flex-start', backgroundColor: C.lime, paddingHorizontal: 9, paddingVertical: 3, borderRadius: 999 },
  navBtn: { width: 34, height: 34, borderRadius: 17, backgroundColor: C.white, alignItems: 'center', justifyContent: 'center', ...shadow },
  dot: { width: 6, height: 6, borderRadius: 3, backgroundColor: '#cfd9cc' },
  dotOn: { width: 18, backgroundColor: C.green800 },
  offerImg: { width: 110, height: 110, borderRadius: 20, backgroundColor: C.white },
  delivery: { backgroundColor: C.white, borderRadius: 22, padding: 16, gap: 2, ...shadow },
});
