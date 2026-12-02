import { I18nManager, Platform, Text as RNText } from 'react-native';
import { useStore } from './store';

// Direction comes from the chosen language (see i18n.js), never from the phone setting
I18nManager.allowRTL(false);

// Same palette as the website: «طازج ونظيف» — sage background, white cards, deep green + lime
export const C = {
  green900: '#0f3d24', green800: '#14502f', green700: '#1a6a3d', green600: '#23864d',
  green100: '#e3f5c6', green50: '#eef4ea',
  cream: '#f6f8f4', sand: '#eef4ea', orange: '#c6f36b', orange100: '#eef9dc',
  lime: '#c6f36b', lime100: '#eef9dc',
  red: '#d6453d', red50: '#fdecea', gold: '#c6f36b',
  ink: '#10261a', muted: '#5f6e64', line: '#e6ebe3', white: '#ffffff',
};

export const F = {
  r: 'ReadexPro_400Regular',
  m: 'ReadexPro_500Medium',
  sb: 'ReadexPro_600SemiBold',
  b: 'ReadexPro_600SemiBold',  // the design uses 600 as its strongest weight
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
  shadowColor: '#0f3d24', shadowOpacity: 0.09, shadowRadius: 16, shadowOffset: { width: 0, height: 6 }, elevation: 2,
};

// Text inputs follow the language: Arabic starts on the right, English on the left
export const inputDir = en => Platform.OS === 'web'
  ? { textAlign: en ? 'left' : 'right', outlineStyle: 'none' }
  : { writingDirection: en ? 'ltr' : 'rtl', textAlign: en ? 'left' : 'right' };
