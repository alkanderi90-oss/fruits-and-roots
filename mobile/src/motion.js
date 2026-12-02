// Small shared animations: press-to-shrink, fade-up on mount, and a pop when a value changes.
// All of them stand still when the phone asks for reduced motion.
import { useEffect, useRef, useState } from 'react';
import { AccessibilityInfo, Animated, Platform, Pressable } from 'react-native';

export const ND = Platform.OS !== 'web';   // native driver where it exists
let reduce = false;
AccessibilityInfo.isReduceMotionEnabled?.().then(v => { reduce = !!v; }).catch(() => {});
AccessibilityInfo.addEventListener?.('reduceMotionChanged', v => { reduce = !!v; });
export const calm = () => reduce;

const APressable = Animated.createAnimatedComponent(Pressable);

// A Pressable that shrinks a little under the finger and springs back
export function PressScale({ style, children, to = 0.94, onPressIn, onPressOut, ...rest }) {
  const v = useRef(new Animated.Value(1)).current;
  const [pressed, setPressed] = useState(false);
  const go = n => !reduce && Animated.spring(v, { toValue: n, useNativeDriver: ND, speed: 40, bounciness: n === 1 ? 10 : 0 }).start();
  return (
    <APressable {...rest}
      onPressIn={e => { setPressed(true); go(to); onPressIn && onPressIn(e); }}
      onPressOut={e => { setPressed(false); go(1); onPressOut && onPressOut(e); }}
      style={[typeof style === 'function' ? style({ pressed }) : style, { transform: [{ scale: v }] }]}>
      {children}
    </APressable>
  );
}

// Fades and rises in once when it first appears
export function FadeIn({ delay = 0, style, children, dy = 14 }) {
  const v = useRef(new Animated.Value(reduce ? 1 : 0)).current;
  useEffect(() => {
    if (reduce) return;
    Animated.timing(v, { toValue: 1, duration: 420, delay, useNativeDriver: ND }).start();
  }, []);
  return (
    <Animated.View style={[style, { opacity: v, transform: [{ translateY: v.interpolate({ inputRange: [0, 1], outputRange: [dy, 0] }) }] }]}>
      {children}
    </Animated.View>
  );
}

// Returns an Animated scale that pops each time `value` goes up
export function usePop(value) {
  const v = useRef(new Animated.Value(1)).current;
  const last = useRef(value);
  useEffect(() => {
    if (value > last.current && !reduce) {
      v.setValue(1);
      Animated.sequence([
        Animated.timing(v, { toValue: 1.35, duration: 120, useNativeDriver: ND }),
        Animated.spring(v, { toValue: 1, useNativeDriver: ND, speed: 18, bounciness: 14 }),
      ]).start();
    }
    last.current = value;
  }, [value]);
  return v;
}
