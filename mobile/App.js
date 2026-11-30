import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Animated, BackHandler, Platform, Pressable, View, StyleSheet } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import * as Notifications from 'expo-notifications';
import {
  useFonts, IBMPlexSansArabic_400Regular, IBMPlexSansArabic_500Medium,
  IBMPlexSansArabic_600SemiBold, IBMPlexSansArabic_700Bold,
} from '@expo-google-fonts/ibm-plex-sans-arabic';
import { C, T, ar } from './src/theme';
import { StoreProvider, useStore } from './src/store';
import { Button, Header } from './src/components';
import Home from './src/screens/Home';
import Shop from './src/screens/Shop';
import Cart from './src/screens/Cart';
import Checkout from './src/screens/Checkout';
import Order from './src/screens/Order';
import Orders from './src/screens/Orders';
import Builder from './src/screens/Builder';

// The web preview has no native RTL switch: set the document direction instead.
if (Platform.OS === 'web' && typeof document !== 'undefined') {
  document.documentElement.setAttribute('dir', 'rtl');
  document.documentElement.setAttribute('lang', 'ar');
}

const TABS = [
  ['home', 'الرئيسية', 'home'],
  ['shop', 'المتجر', 'storefront'],
  ['cart', 'السلة', 'basket'],
  ['orders', 'طلباتي', 'receipt'],
];
const TITLES = { cart: 'سلتك', orders: 'طلباتي', checkout: 'إتمام الطلب', order: 'تفاصيل الطلب', shop: 'المتجر' };

function Main() {
  const { data, error, refresh, totals } = useStore();
  const [tab, setTab] = useState({ name: 'home', params: null });
  const [stack, setStack] = useState([]); // screens opened on top of the tabs
  const [toastMsg, setToastMsg] = useState('');
  const toastO = useRef(new Animated.Value(0)).current;
  const insets = useSafeAreaInsets();

  const toast = useCallback(msg => {
    setToastMsg(msg);
    Animated.sequence([
      Animated.timing(toastO, { toValue: 1, duration: 180, useNativeDriver: Platform.OS !== 'web' }),
      Animated.delay(1600),
      Animated.timing(toastO, { toValue: 0, duration: 220, useNativeDriver: Platform.OS !== 'web' }),
    ]).start();
  }, [toastO]);

  const go = useCallback((name, params = null) => {
    if (TABS.some(t => t[0] === name)) { setStack([]); setTab({ name, params: { ...params, _t: Date.now() } }); }
    else setStack(s => [...s, { name, params }]);
  }, []);
  const back = useCallback(() => { setStack(s => s.slice(0, -1)); return true; }, []);
  const replace = useCallback((name, params) => setStack(s => [...s.slice(0, -1), { name, params }]), []);

  useEffect(() => {
    const sub = BackHandler.addEventListener('hardwareBackPress', () => (stack.length ? back() : false));
    return () => sub.remove();
  }, [stack, back]);

  // tapping an order notification opens that order
  useEffect(() => {
    if (Platform.OS === 'web') return;
    const sub = Notifications.addNotificationResponseReceivedListener(r => {
      const id = r.notification.request.content.data?.publicId;
      if (id) go('order', { publicId: id });
    });
    return () => sub.remove();
  }, [go]);

  if (!data) {
    return (
      <View style={st.center}>
        {error ? (
          <>
            <T style={{ fontSize: 40 }}>📶</T>
            <T w="b" style={{ fontSize: 17, textAlign: 'center' }}>{error}</T>
            <Button title="حاول مرة ثانية" onPress={refresh} style={{ marginTop: 10 }} />
          </>
        ) : <ActivityIndicator size="large" color={C.green700} />}
      </View>
    );
  }

  const top = stack[stack.length - 1];
  const screen = top || tab;
  const props = { go, back, replace, toast, params: screen.params };
  const body = {
    home: <Home {...props} />, shop: <Shop {...props} />, cart: <Cart {...props} />, orders: <Orders {...props} />,
    checkout: <Checkout {...props} />, order: <Order {...props} />,
  }[screen.name];

  return (
    <View style={{ flex: 1, backgroundColor: C.cream, overflow: 'hidden' }}>
      {screen.name !== 'home' ? <Header title={TITLES[screen.name]} onBack={top ? back : null} /> : null}
      <View style={{ flex: 1 }}>{body}</View>

      {!top ? (
        <View style={[st.tabs, { paddingBottom: Math.max(insets.bottom, 8) }]}>
          {TABS.map(([name, label, icon]) => {
            const on = tab.name === name;
            return (
              <Pressable key={name} onPress={() => go(name)} style={st.tabBtn} accessibilityRole="tab" accessibilityState={{ selected: on }} accessibilityLabel={label}>
                <View>
                  <Ionicons name={on ? icon : `${icon}-outline`} size={24} color={on ? C.green800 : C.muted} />
                  {name === 'cart' && totals.count ? <View style={st.badge}><T w="b" style={{ color: C.white, fontSize: 11 }}>{ar(totals.count)}</T></View> : null}
                </View>
                <T w={on ? 'sb' : 'r'} style={{ fontSize: 11.5, color: on ? C.green800 : C.muted }}>{label}</T>
              </Pressable>
            );
          })}
        </View>
      ) : null}

      <Builder onAdded={toast} />
      <Animated.View pointerEvents="none" style={[st.toast, { bottom: 90 + insets.bottom, opacity: toastO }]}>
        <T style={{ color: C.white, fontSize: 14 }}>{toastMsg}</T>
      </Animated.View>
    </View>
  );
}

export default function App() {
  const [fontsLoaded] = useFonts({
    IBMPlexSansArabic_400Regular, IBMPlexSansArabic_500Medium, IBMPlexSansArabic_600SemiBold, IBMPlexSansArabic_700Bold,
  });
  if (!fontsLoaded) return <View style={st.center}><ActivityIndicator color={C.green700} /></View>;
  return (
    <SafeAreaProvider>
      <StoreProvider>
        <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: C.cream }}>
          <StatusBar style="dark" />
          <Main />
        </SafeAreaView>
      </StoreProvider>
    </SafeAreaProvider>
  );
}

const st = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 8, padding: 30, backgroundColor: C.cream },
  tabs: { flexDirection: 'row', backgroundColor: C.white, borderTopWidth: 1, borderColor: C.line, paddingTop: 8 },
  tabBtn: { flex: 1, alignItems: 'center', gap: 2 },
  badge: { position: 'absolute', top: -4, end: -10, minWidth: 18, height: 18, borderRadius: 9, backgroundColor: C.orange, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4 },
  toast: { position: 'absolute', alignSelf: 'center', backgroundColor: C.ink, borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
});
