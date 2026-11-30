import { I18nManager, Platform, Text as RNText } from 'react-native';
import { useStore } from './store';

// Direction comes from the chosen language (see i18n.js), never from the phone setting
I18nManager.allowRTL(false);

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


// Text with the store font; w = r | m | sb | b
export function T({ w = 'r', style, ...rest }) {
  const en = useStore()?.lang === 'en';
  // On phones, text alignment is mirrored inside a right-to-left view, so 'left'
  // already means "start" (right for Arabic). The web takes it literally.
  const align = Platform.OS === 'web' ? (en ? 'left' : 'right') : 'left';
  return <RNText {...rest} style={[{ fontFamily: F[w], color: C.ink, fontSize: 15, textAlign: align }, style]} />;
}

export const shadow = {
  shadowColor: '#10281a', shadowOpacity: 0.08, shadowRadius: 12, shadowOffset: { width: 0, height: 4 }, elevation: 2,
};

// Text inputs follow the language: Arabic starts on the right, English on the left
export const inputDir = en => Platform.OS === 'web'
  ? { textAlign: en ? 'left' : 'right', outlineStyle: 'none' }
  : { writingDirection: en ? 'ltr' : 'rtl', textAlign: en ? 'left' : 'right' };
