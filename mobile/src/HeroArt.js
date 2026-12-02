// Animated scene for the home hero: a glowing lime orb with a leaf, rings, orbiting dots and floating glass chips.
import { useEffect, useRef } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { C } from './theme';
import { ND, calm } from './motion';

const loop = (v, duration, { linear, delay = 0 } = {}) => Animated.loop(
  linear ? Animated.timing(v, { toValue: 1, duration, easing: Easing.linear, useNativeDriver: ND })
    : Animated.sequence([
      Animated.delay(delay),
      Animated.timing(v, { toValue: 1, duration: duration / 2, easing: Easing.inOut(Easing.sin), useNativeDriver: ND }),
      Animated.timing(v, { toValue: 0, duration: duration / 2, easing: Easing.inOut(Easing.sin), useNativeDriver: ND }),
    ]));

function useLoops(specs) {
  const vals = useRef(specs.map(() => new Animated.Value(0))).current;
  useEffect(() => {
    if (calm()) return;
    const a = vals.map((v, i) => loop(v, ...specs[i]));
    a.forEach(x => x.start());
    return () => a.forEach(x => x.stop());
  }, []);
  return vals;
}
const spin = (v, rev) => v.interpolate({ inputRange: [0, 1], outputRange: rev ? ['360deg', '0deg'] : ['0deg', '360deg'] });
const between = (v, a, b) => v.interpolate({ inputRange: [0, 1], outputRange: [a, b] });

const H = 230;
export default function HeroArt() {
  const [o1, o2, o3, ring, breathe, b1, b2, b3, blob, tw1, tw2, tw3] = useLoops([
    [7000, { linear: true }], [13000, { linear: true }], [22000, { linear: true }], [40000, { linear: true }],
    [4000], [5000], [6000, { delay: 600 }], [5500, { delay: 300 }], [12000], [3000], [3000, { delay: 1000 }], [3000, { delay: 2000 }],
  ]);

  const circle = (d, extra) => ({ position: 'absolute', width: d, height: d, borderRadius: d / 2, left: '50%', top: H / 2, marginLeft: -d / 2, marginTop: -d / 2, ...extra });
  const orbit = (d, v, rev, dot, color = C.lime) => (
    <Animated.View style={[circle(d), { transform: [{ rotate: spin(v, rev) }] }]}>
      <View style={{ position: 'absolute', top: -dot / 2, left: d / 2 - dot / 2, width: dot, height: dot, borderRadius: dot / 2, backgroundColor: color,
        shadowColor: color, shadowOpacity: 0.9, shadowRadius: 8, shadowOffset: { width: 0, height: 0 } }} />
    </Animated.View>
  );
  const chip = (icon, x, y, v, color = C.white) => (
    <Animated.View style={[st.chip, { left: '50%', top: H / 2, marginLeft: x - 22, marginTop: y - 22 },
      { transform: [{ translateY: between(v, 0, -12) }, { rotate: v.interpolate({ inputRange: [0, 1], outputRange: ['-3deg', '3deg'] }) }] }]}>
      <Ionicons name={icon} size={20} color={color} />
    </Animated.View>
  );
  const spark = (x, y, v, color = C.white) => (
    <Animated.View style={[circle(6, { backgroundColor: color, marginLeft: x - 3, marginTop: y - 3 }), { opacity: between(v, 0, 0.9), transform: [{ scale: between(v, 0.4, 1) }] }]} />
  );

  return (
    <View style={st.wrap} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <Animated.View style={[circle(220, { backgroundColor: C.lime, opacity: 0.12 }), { transform: [{ translateX: between(blob, -50, 40) }, { translateY: between(blob, -20, 20) }] }]} />
      <Animated.View style={[circle(170, { backgroundColor: '#2f9e5b', opacity: 0.35 }), { transform: [{ translateX: between(blob, 50, -40) }, { translateY: between(blob, 25, -15) }] }]} />
      <View style={circle(240, { borderWidth: 1.5, borderColor: 'rgba(255,255,255,.1)' })} />
      <Animated.View style={[circle(180, { borderWidth: 1.5, borderStyle: 'dashed', borderColor: 'rgba(198,243,107,.3)' }), { transform: [{ rotate: spin(ring) }] }]} />
      <View style={circle(118, { borderWidth: 1.5, borderColor: 'rgba(198,243,107,.45)' })} />
      {orbit(118, o1, false, 11)}
      {orbit(180, o2, true, 8, C.white)}
      {orbit(240, o3, false, 6)}
      <Animated.View style={[circle(84, { backgroundColor: C.lime, alignItems: 'center', justifyContent: 'center',
        shadowColor: C.lime, shadowOpacity: 0.7, shadowRadius: 24, shadowOffset: { width: 0, height: 0 }, elevation: 12 }),
        { transform: [{ scale: between(breathe, 1, 1.07) }] }]}>
        <View style={{ position: 'absolute', top: 8, left: 14, width: 40, height: 40, borderRadius: 20, backgroundColor: '#f2ffd0', opacity: 0.6 }} />
        <Animated.View style={{ transform: [{ rotate: breathe.interpolate({ inputRange: [0, 1], outputRange: ['-8deg', '8deg'] }) }] }}>
          <Ionicons name="leaf-outline" size={38} color={C.green900} />
        </Animated.View>
      </Animated.View>
      {chip('bicycle-outline', -120, -62, b1)}
      {chip('water-outline', 118, -52, b2, C.lime)}
      {chip('sparkles-outline', 88, 76, b3)}
      {spark(28, -100, tw1)}
      {spark(-135, 58, tw2)}
      {spark(-30, 100, tw3, C.lime)}
    </View>
  );
}

const st = StyleSheet.create({
  wrap: { height: H, marginTop: 10, marginHorizontal: -22, marginBottom: -22, overflow: 'hidden' },
  chip: { position: 'absolute', width: 44, height: 44, borderRadius: 15, alignItems: 'center', justifyContent: 'center',
    backgroundColor: 'rgba(255,255,255,.1)', borderWidth: 1, borderColor: 'rgba(255,255,255,.2)' },
});
