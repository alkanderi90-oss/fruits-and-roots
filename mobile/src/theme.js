import { Platform, Text as RNText } from 'react-native';

// Same palette as the website
export const C = {
  green900: '#0f3d24', green800: '#155232', green700: '#1d6b40', green600: '#25854f',
  green100: '#e6f2ea', green50: '#f3f8f4',
  cream: '#fbf8f1', sand: '#f5f5f3', orange: '#f08a24', orange100: '#fdeedd',
  red: '#d6453d', red50: '#fdecea', gold: '#ffd28a',
  ink: '#1b2620', muted: '#5f6d65', line: '#e5e8e3', white: '#ffffff',
};

export const F = {
  r: 'IBMPlexSansArabic_400Regular',
  m: 'IBMPlexSansArabic_500Medium',
  sb: 'IBMPlexSansArabic_600SemiBold',
  b: 'IBMPlexSansArabic_700Bold',
};

export const kd = n =>
  Number(n).toLocaleString('ar-KW', { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + ' د.ك';
export const ar = n => Number(n).toLocaleString('ar-KW');

// Text with the store font; w = r | m | sb | b
export function T({ w = 'r', style, ...rest }) {
  return <RNText {...rest} style={[{ fontFamily: F[w], color: C.ink, fontSize: 15 }, style]} />;
}

export const shadow = {
  shadowColor: '#10281a', shadowOpacity: 0.08, shadowRadius: 12, shadowOffset: { width: 0, height: 4 }, elevation: 2,
};

// Arabic text inputs: right-aligned on web; native RTL layout already aligns to the right
export const inputDir = Platform.OS === 'web' ? { textAlign: 'right', outlineStyle: 'none' } : { writingDirection: 'rtl' };
