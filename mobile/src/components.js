import { useState } from 'react';
import { Animated, Modal, Pressable, ScrollView, StyleSheet, View, ActivityIndicator } from 'react-native';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { C, T, shadow } from './theme';
import { useStore, applyDiscount } from './store';
import { useT } from './i18n';
import { PressScale, FadeIn, usePop } from './motion';

export function Button({ title, onPress, kind = 'primary', disabled, loading, style, icon }) {
  const bg = { primary: C.lime, green: C.green900, white: C.white, outline: C.white }[kind];
  const fg = { primary: C.green900, green: C.white, white: C.green900, outline: C.ink }[kind];
  return (
    <PressScale
      onPress={onPress} disabled={disabled || loading} accessibilityRole="button" to={0.96}
      style={({ pressed }) => [s.btn, { backgroundColor: bg, opacity: disabled ? 0.5 : pressed ? 0.9 : 1 },
        kind === 'outline' && { borderWidth: 1, borderColor: C.line }, style]}>
      {loading ? <ActivityIndicator color={fg} /> : (
        <>
          {icon ? <Ionicons name={icon} size={18} color={fg} /> : null}
          <T w="sb" style={{ color: fg, fontSize: 16 }}>{title}</T>
        </>
      )}
    </PressScale>
  );
}

export function Stepper({ qty, onInc, onDec, small, wide }) {
  const { t, num } = useT();
  const pop = usePop(qty);
  return (
    <FadeIn dy={0} style={[s.stepper, small && { height: 36 }, wide && { alignSelf: 'stretch', justifyContent: 'space-between' }]}>
      <PressScale to={0.8} onPress={onInc} hitSlop={6} style={s.stepBtn} accessibilityLabel={t('inc')}><T w="b" style={s.stepTxt}>+</T></PressScale>
      <Animated.View style={{ transform: [{ scale: pop }] }}><T w="b" style={{ minWidth: 22, textAlign: 'center' }}>{num(qty)}</T></Animated.View>
      <PressScale to={0.8} onPress={onDec} hitSlop={6} style={s.stepBtn} accessibilityLabel={t('dec')}><T w="b" style={s.stepTxt}>−</T></PressScale>
    </FadeIn>
  );
}

export function ProductCard({ p, width, index = 0 }) {
  const { cart, setQty, setBuilderFor } = useStore();
  const { t, en, kd, num, pn, po, vl } = useT();
  const [size, setSize] = useState(null);
  const [inside, setInside] = useState(false);
  const variant = p.variants.length
    ? (p.variants.find(v => v.id === size) || p.variants.find(v => v.in_stock) || p.variants[0]) : null;
  const key = variant ? `${p.id}:${variant.id}` : p.id;
  const q = cart[key] || 0;
  const canBuy = p.in_stock && (!variant || variant.in_stock);
  const pct = p.old ? Math.round((1 - p.price / p.old) * 100) : 0;
  const boxOff = p.options && p.options.discount_pct;
  const tag = !p.in_stock ? [t('out'), '#555', C.white]
    : p.deal ? [t('dealTag', { n: num(p.deal.pct) }), '#e8590c', C.white]
    : pct || boxOff ? [t('off', { n: num(pct || boxOff) }), C.red, C.white]
    : p.origin_en === 'Kuwait' ? [t('kwTag'), C.white, C.green800] : null;
  if (tag && tag[1] === C.red) { tag[1] = C.lime; tag[2] = C.green900; }
  const openBuilder = () => setBuilderFor(p.id);
  const name = pn(p);
  // boxes priced by what you pick: show the lowest possible price
  const fromPrice = p.options && !p.price
    ? applyDiscount(p, p.options.choices.map(c => c.price).sort((a, b) => a - b).slice(0, Math.max(1, p.options.min)).reduce((a, b) => a + b, 0)) : null;
  const tight = width < 150; // narrow card (next to the category rail): price on its own line, full-width button under it
  const sub = p.deal ? t('dealNote') : p.options ? t('pickN') : po(p) ? t('origin', { o: po(p) }) : (p.note ? (en && p.note_en ? p.note_en : p.note) : '');

  return (
    <FadeIn delay={Math.min(index, 8) * 50} style={[s.card, { width }]}>
      <Pressable onPress={p.options ? openBuilder : p.contents ? () => setInside(true) : undefined} style={s.cardImg}>
        <Image source={(variant && variant.img) || p.img} style={{ width: '100%', height: '100%' }} contentFit="contain" transition={150} />
        {tag ? <View style={[s.tag, { backgroundColor: tag[1] }]}><T w="b" style={{ color: tag[2], fontSize: 11 }}>{tag[0]}</T></View> : null}
      </Pressable>
      <View style={{ paddingHorizontal: 6, paddingTop: 8, paddingBottom: 4, gap: 2, flex: 1 }}>
        <T w="m" numberOfLines={2} style={{ fontSize: 14, minHeight: 40, lineHeight: 20 }}>{name}</T>
        {sub ? <T style={{ fontSize: 12, color: p.deal ? '#b5470a' : p.options ? C.green700 : C.muted }} numberOfLines={2}>{sub}</T> : <View style={{ height: 17 }} />}
        {p.contents ? (
          <Pressable onPress={() => setInside(true)} style={s.insideBtn} accessibilityRole="button" hitSlop={6}>
            <T w="sb" style={{ fontSize: 12, color: C.green900 }} numberOfLines={1}>{t('inside')}{tight ? '' : ' '}{tight ? null : <T style={{ fontSize: 11, color: C.green700 }}>{t('insideN', { n: num(p.contents.length) })}</T>}</T>
          </Pressable>
        ) : null}
        {p.variants.length ? (
          <View style={s.sizes} accessibilityRole="radiogroup" accessibilityLabel={t('size')}>
            {p.variants.map(v => {
              const on = variant && v.id === variant.id;
              return (
                <Pressable key={v.id} onPress={() => setSize(v.id)} disabled={!v.in_stock} accessibilityRole="radio" accessibilityState={{ checked: on, disabled: !v.in_stock }}
                  style={[s.size, on && s.sizeOn, !v.in_stock && { opacity: 0.4 }]}>
                  <T w="sb" style={{ fontSize: 12, color: on ? C.white : C.ink }}>{vl(v)}</T>
                </Pressable>
              );
            })}
          </View>
        ) : null}
        <View style={[s.cardFoot, tight && s.cardFootTight]}>
          <View style={{ flexShrink: 1 }}>
            {fromPrice !== null ? <T style={{ fontSize: 11, color: C.muted }}>{t('from')}</T> : variant ? (variant.old ? <T style={s.old}>{kd(variant.old)}</T> : null) : p.old ? <T style={s.old}>{kd(p.old)}</T> : null}
            <T w="sb" style={{ color: C.ink, fontSize: 15 }}>{kd(variant ? variant.price : fromPrice !== null ? fromPrice : p.price)}</T>
          </View>
          {!canBuy ? <View style={[s.add, { backgroundColor: '#cfd5d1' }, tight && { width: '100%', height: 36 }]}><T w="b" style={s.addTxt}>+</T></View>
            : p.options ? <PressScale onPress={openBuilder} style={[s.add, { width: tight ? '100%' : 'auto', paddingHorizontal: 12 }]}><T w="sb" style={{ color: C.lime, fontSize: 13 }}>{t('pick')}</T></PressScale>
            : q ? <Stepper small wide={tight} qty={q} onInc={() => setQty(key, q + 1)} onDec={() => setQty(key, q - 1)} />
            : <PressScale to={0.85} onPress={() => setQty(key, 1)} style={[s.add, tight && { width: '100%', height: 36 }]} accessibilityLabel={t('add', { name })}><T w="b" style={s.addTxt}>+</T></PressScale>}
        </View>
      </View>
      {inside ? <InsideSheet p={p} onClose={() => setInside(false)} onAdd={canBuy ? () => { setQty(key, q + 1); setInside(false); } : null} /> : null}
    </FadeIn>
  );
}

// What is inside a value box: each item with its photo
function InsideSheet({ p, onClose, onAdd }) {
  const { t, en, kd, num, pn, dir } = useT();  // a Modal does not inherit the screen's direction
  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={s.inBack} onPress={onClose} accessibilityLabel={t('close')} />
      <View style={[s.inSheet, dir]}>
        <View style={{ flexDirection: 'row', alignItems: 'flex-start', gap: 10 }}>
          <View style={{ flex: 1, gap: 2 }}>
            <T w="b" style={{ fontSize: 18 }}>{pn(p)}</T>
            <T w="sb" style={{ fontSize: 13, color: C.green700 }}>
              {p.old > p.price ? t('youSave', { v: kd(p.old - p.price) }) : t('insideN', { n: num(p.contents.length) })}
            </T>
          </View>
          <Pressable onPress={onClose} hitSlop={10} accessibilityLabel={t('close')} style={s.inClose}><Ionicons name="close" size={20} color={C.ink} /></Pressable>
        </View>
        <ScrollView style={{ flexGrow: 0 }} contentContainerStyle={{ gap: 6, paddingVertical: 12 }}>
          {p.contents.map((c, i) => (
            <View key={i} style={s.inRow}>
              {c.img ? <Image source={c.img} style={s.inImg} contentFit="contain" /> : <View style={s.inImg} />}
              <T style={{ flex: 1, fontSize: 14 }}>{en ? c.en : c.ar}</T>
            </View>
          ))}
        </ScrollView>
        <T style={{ fontSize: 12, color: C.muted, marginBottom: 10 }}>{t('insideSwap')}</T>
        {onAdd ? <Button title={t('insideAdd', { p: kd(p.price) })} onPress={onAdd} /> : null}
      </View>
    </Modal>
  );
}

export function Header({ title, onBack, right }) {
  const { t, backIcon } = useT();
  return (
    <View style={s.header}>
      {onBack ? (
        <Pressable onPress={onBack} hitSlop={10} style={s.iconBtn} accessibilityLabel={t('back')}>
          <Ionicons name={backIcon} size={22} color={C.ink} />
        </Pressable>
      ) : null}
      <T w="b" style={{ fontSize: 19, color: C.green900, flex: 1 }} numberOfLines={1}>{title}</T>
      {right}
    </View>
  );
}

// Arabic / English switch
export function LangButton({ style }) {
  const { setLang } = useStore();
  const { en, t } = useT();
  return (
    <Pressable onPress={() => setLang(en ? 'ar' : 'en')} style={[s.langBtn, style]} accessibilityLabel={t('langName')} hitSlop={6}>
      <T w="b" style={{ fontSize: 14 }}>{t('langBtn')}</T>
    </Pressable>
  );
}

export function Empty({ icon = 'basket-outline', title, body, action }) {
  return (
    <FadeIn style={{ alignItems: 'center', padding: 40, gap: 10 }}>
      <View style={{ width: 84, height: 84, borderRadius: 28, backgroundColor: C.lime100, alignItems: 'center', justifyContent: 'center' }}>
        {/^[a-z-]+$/.test(icon) ? <Ionicons name={icon} size={38} color={C.green900} /> : <T style={{ fontSize: 38 }}>{icon}</T>}
      </View>
      <T w="b" style={{ fontSize: 18 }}>{title}</T>
      {body ? <T style={{ color: C.muted, textAlign: 'center' }}>{body}</T> : null}
      {action}
    </FadeIn>
  );
}

export const s = StyleSheet.create({
  btn: { height: 52, borderRadius: 16, paddingHorizontal: 22, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 },
  stepper: { flexDirection: 'row', alignItems: 'center', backgroundColor: C.lime100, borderRadius: 14, height: 40 },
  stepBtn: { width: 32, height: '100%', alignItems: 'center', justifyContent: 'center' },
  stepTxt: { fontSize: 20, color: C.green900 },
  card: { backgroundColor: C.white, borderRadius: 22, padding: 6, ...shadow },
  cardImg: { aspectRatio: 1, backgroundColor: C.white, borderRadius: 16, overflow: 'hidden' },
  tag: { position: 'absolute', top: 6, start: 6, paddingHorizontal: 8, paddingVertical: 3, borderRadius: 8 },
  cardFoot: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-between', marginTop: 'auto', paddingTop: 6, gap: 6 },
  insideBtn: { alignSelf: 'flex-start', backgroundColor: C.lime100, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 3, marginTop: 2 },
  inBack: { ...StyleSheet.absoluteFillObject, backgroundColor: 'rgba(15,61,36,0.4)' },
  inSheet: { position: 'absolute', left: 0, right: 0, bottom: 0, maxHeight: '82%', backgroundColor: C.white, borderTopLeftRadius: 24, borderTopRightRadius: 24, padding: 18, paddingBottom: 30, alignSelf: 'center', width: '100%', maxWidth: 560 },
  inClose: { width: 36, height: 36, borderRadius: 18, backgroundColor: C.cream, alignItems: 'center', justifyContent: 'center' },
  inRow: { flexDirection: 'row', alignItems: 'center', gap: 10, backgroundColor: C.cream, borderRadius: 14, padding: 6 },
  inImg: { width: 44, height: 44, borderRadius: 10, backgroundColor: C.white },
  cardFootTight: { flexDirection: 'column', alignItems: 'stretch', justifyContent: 'flex-end', gap: 6 },
  old: { fontSize: 11.5, color: C.muted, textDecorationLine: 'line-through' },
  add: { width: 38, height: 38, borderRadius: 12, backgroundColor: C.green900, alignItems: 'center', justifyContent: 'center' },
  addTxt: { color: C.lime, fontSize: 22, lineHeight: 26 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16, paddingVertical: 12, backgroundColor: C.cream },
  iconBtn: { width: 42, height: 42, borderRadius: 14, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
  sizes: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 4 },
  size: { height: 28, paddingHorizontal: 10, borderRadius: 9, borderWidth: 1, borderColor: C.line, backgroundColor: C.white, justifyContent: 'center' },
  sizeOn: { backgroundColor: C.green900, borderColor: C.green900 },
  langBtn: { height: 42, minWidth: 44, paddingHorizontal: 12, borderRadius: 14, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
});
