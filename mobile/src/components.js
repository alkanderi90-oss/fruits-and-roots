import { Pressable, StyleSheet, View, ActivityIndicator } from 'react-native';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { C, T, kd, ar, shadow } from './theme';
import { useStore } from './store';

export function Button({ title, onPress, kind = 'primary', disabled, loading, style, icon }) {
  const bg = { primary: C.orange, green: C.green700, white: C.white, outline: C.white }[kind];
  const fg = { primary: C.white, green: C.white, white: C.green900, outline: C.ink }[kind];
  return (
    <Pressable
      onPress={onPress} disabled={disabled || loading} accessibilityRole="button"
      style={({ pressed }) => [s.btn, { backgroundColor: bg, opacity: disabled ? 0.5 : pressed ? 0.85 : 1 },
        kind === 'outline' && { borderWidth: 1, borderColor: C.line }, style]}>
      {loading ? <ActivityIndicator color={fg} /> : (
        <>
          {icon ? <Ionicons name={icon} size={18} color={fg} /> : null}
          <T w="sb" style={{ color: fg, fontSize: 16 }}>{title}</T>
        </>
      )}
    </Pressable>
  );
}

export function Stepper({ qty, onInc, onDec, small }) {
  return (
    <View style={[s.stepper, small && { height: 36 }]}>
      <Pressable onPress={onInc} hitSlop={6} style={s.stepBtn} accessibilityLabel="زيادة"><T w="b" style={s.stepTxt}>+</T></Pressable>
      <T w="b" style={{ minWidth: 22, textAlign: 'center' }}>{ar(qty)}</T>
      <Pressable onPress={onDec} hitSlop={6} style={s.stepBtn} accessibilityLabel="نقص"><T w="b" style={s.stepTxt}>−</T></Pressable>
    </View>
  );
}

export function ProductCard({ p, width }) {
  const { cart, setQty, setBuilderFor } = useStore();
  const q = cart[p.id] || 0;
  const pct = p.old ? Math.round((1 - p.price / p.old) * 100) : 0;
  const tag = !p.in_stock ? ['غير متوفر', '#555', C.white]
    : pct ? [`خصم ${ar(pct)}٪`, C.red, C.white]
    : p.origin === 'الكويت' ? ['🇰🇼 كويتي', C.white, C.green800] : null;
  const openBuilder = () => setBuilderFor(p.id);

  return (
    <View style={[s.card, { width }]}>
      <Pressable onPress={p.builder ? openBuilder : undefined} style={s.cardImg}>
        <Image source={p.img} style={{ width: '100%', height: '100%' }} contentFit="cover" transition={150} />
        {tag ? <View style={[s.tag, { backgroundColor: tag[1] }]}><T w="b" style={{ color: tag[2], fontSize: 11 }}>{tag[0]}</T></View> : null}
      </Pressable>
      <View style={{ padding: 10, gap: 2, flex: 1 }}>
        <T w="sb" numberOfLines={2} style={{ fontSize: 14, minHeight: 40, lineHeight: 20 }}>{p.name}</T>
        {p.builder
          ? <T style={{ fontSize: 12, color: C.green700 }} numberOfLines={2}>🧺 اختر {ar(p.builder.pick)} صنف</T>
          : p.origin ? <T style={{ fontSize: 12, color: C.muted }} numberOfLines={1}>المنشأ: {p.origin}</T> : <View style={{ height: 17 }} />}
        <View style={s.cardFoot}>
          <View style={{ flexShrink: 1 }}>
            {p.old ? <T style={s.old}>{kd(p.old)}</T> : null}
            <T w="b" style={{ color: C.green900, fontSize: 15 }}>{kd(p.price)}</T>
          </View>
          {!p.in_stock ? <View style={[s.add, { backgroundColor: '#cfd5d1' }]}><T w="b" style={s.addTxt}>+</T></View>
            : p.builder ? <Pressable onPress={openBuilder} style={[s.add, { width: 'auto', paddingHorizontal: 12 }]}><T w="sb" style={{ color: C.white, fontSize: 13 }}>اختر</T></Pressable>
            : q ? <Stepper small qty={q} onInc={() => setQty(p.id, q + 1)} onDec={() => setQty(p.id, q - 1)} />
            : <Pressable onPress={() => setQty(p.id, 1)} style={s.add} accessibilityLabel={`أضف ${p.name}`}><T w="b" style={s.addTxt}>+</T></Pressable>}
        </View>
      </View>
    </View>
  );
}

export function Header({ title, onBack, right }) {
  return (
    <View style={s.header}>
      {onBack ? (
        <Pressable onPress={onBack} hitSlop={10} style={s.iconBtn} accessibilityLabel="رجوع">
          <Ionicons name="arrow-forward" size={22} color={C.ink} />
        </Pressable>
      ) : null}
      <T w="b" style={{ fontSize: 19, color: C.green900, flex: 1 }} numberOfLines={1}>{title}</T>
      {right}
    </View>
  );
}

export function Empty({ icon = '🧺', title, body, action }) {
  return (
    <View style={{ alignItems: 'center', padding: 40, gap: 8 }}>
      <T style={{ fontSize: 42 }}>{icon}</T>
      <T w="b" style={{ fontSize: 18 }}>{title}</T>
      {body ? <T style={{ color: C.muted, textAlign: 'center' }}>{body}</T> : null}
      {action}
    </View>
  );
}

export const s = StyleSheet.create({
  btn: { height: 52, borderRadius: 999, paddingHorizontal: 22, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8 },
  stepper: { flexDirection: 'row', alignItems: 'center', backgroundColor: C.green50, borderRadius: 12, height: 40 },
  stepBtn: { width: 32, height: '100%', alignItems: 'center', justifyContent: 'center' },
  stepTxt: { fontSize: 20, color: C.green800 },
  card: { backgroundColor: C.white, borderRadius: 18, borderWidth: 1, borderColor: C.line, overflow: 'hidden' },
  cardImg: { aspectRatio: 1, backgroundColor: C.green50 },
  tag: { position: 'absolute', top: 8, start: 8, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999, ...shadow },
  cardFoot: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-between', marginTop: 'auto', paddingTop: 6, gap: 6 },
  old: { fontSize: 11.5, color: C.muted, textDecorationLine: 'line-through' },
  add: { width: 38, height: 38, borderRadius: 12, backgroundColor: C.green700, alignItems: 'center', justifyContent: 'center' },
  addTxt: { color: C.white, fontSize: 22, lineHeight: 26 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 16, paddingVertical: 12, backgroundColor: C.cream, borderBottomWidth: 1, borderColor: C.line },
  iconBtn: { width: 42, height: 42, borderRadius: 21, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
});
