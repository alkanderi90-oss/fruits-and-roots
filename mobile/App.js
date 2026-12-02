import { useCallback, useEffect, useRef, useState } from 'react';
import { PressScale, FadeIn, usePop } from './src/motion';
import { ActivityIndicator, Animated, BackHandler, Platform, Pressable, View, StyleSheet } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider, SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import * as Notifications from 'expo-notifications';
import {
  useFonts, ReadexPro_400Regular, ReadexPro_500Medium, ReadexPro_600SemiBold, ReadexPro_700Bold,
} from '@expo-google-fonts/readex-pro';
import { C, T } from './src/theme';
import { useT } from './src/i18n';
import { StoreProvider, useStore } from './src/store';
import { Button, Header } from './src/components';
import Home from './src/screens/Home';
import Shop from './src/screens/Shop';
import Cart from './src/screens/Cart';
import Checkout from './src/screens/Checkout';
import Order from './src/screens/Order';
import Orders from './src/screens/Orders';
import Builder from './src/screens/Builder';

const TABS = [['home', 'home'], ['shop', 'storefront'], ['cart', 'basket'], ['orders', 'receipt']];

function Main() {
  const { data, error, refresh, totals, ready } = useStore();
  const { t, d, num, dir } = useT();
  const [tab, setTab] = useState({ name: 'home', params: null });
  const [stack, setStack] = useState([]); // screens opened on top of the tabs
  const [toastMsg, setToastMsg] = useState('');
  const toastO = useRef(new Animated.Value(0)).current;
  const insets = useSafeAreaInsets();
  const badgePop = usePop(totals.count);

  const toast = useCallback(msg => {
    setToastMsg(msg);
    toastO.setValue(0);
    Animated.sequence([
      Animated.spring(toastO, { toValue: 1, speed: 16, bounciness: 9, useNativeDriver: Platform.OS !== 'web' }),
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

  if (!data || !ready) {
    return (
      <View style={[st.center, dir]}>
        {error ? (
          <>
            <T style={{ fontSize: 40 }}>📶</T>
            <T w="b" style={{ fontSize: 17, textAlign: 'center' }}>{t('loadErr')}</T>
            <Button title={t('retry')} onPress={refresh} style={{ marginTop: 10 }} />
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
    <View style={[{ flex: 1, backgroundColor: C.cream, overflow: 'hidden' }, dir]}>
      {screen.name !== 'home' ? <Header title={d.titles[screen.name]} onBack={top ? back : null} /> : null}
      <FadeIn key={screen.name + stack.length} dy={10} style={{ flex: 1 }}>{body}</FadeIn>

      {!top ? (
        <View style={[st.tabs, { paddingBottom: Math.max(insets.bottom, 8) }]}>
          {TABS.map(([name, icon]) => {
            const on = tab.name === name, label = d.tabs[name];
            return (
              <PressScale key={name} to={0.9} onPress={() => go(name)} style={st.tabBtn} accessibilityRole="tab" accessibilityState={{ selected: on }} accessibilityLabel={label}>
                <View style={[st.tabIc, on && st.tabIcOn]}>
                  <Ionicons name={on ? icon : `${icon}-outline`} size={22} color={on ? C.green900 : C.muted} />
                  {name === 'cart' && totals.count ? <Animated.View style={[st.badge, { transform: [{ scale: badgePop }] }]}><T w="b" style={{ color: C.lime, fontSize: 11 }}>{num(totals.count)}</T></Animated.View> : null}
                </View>
                <T w={on ? 'sb' : 'r'} style={{ fontSize: 11.5, color: on ? C.green900 : C.muted }}>{label}</T>
              </PressScale>
            );
          })}
        </View>
      ) : null}

      <Builder onAdded={toast} />
      <Animated.View pointerEvents="none" style={[st.toast, { bottom: 90 + insets.bottom, opacity: toastO.interpolate({ inputRange: [0, 1], outputRange: [0, 1], extrapolate: 'clamp' }),
        transform: [{ translateY: toastO.interpolate({ inputRange: [0, 1], outputRange: [30, 0] }) }, { scale: toastO.interpolate({ inputRange: [0, 1], outputRange: [0.9, 1] }) }] }]}>
        <T style={{ color: C.white, fontSize: 14 }}>{toastMsg}</T>
      </Animated.View>
    </View>
  );
}

export default function App() {
  const [fontsLoaded] = useFonts({
    ReadexPro_400Regular, ReadexPro_500Medium, ReadexPro_600SemiBold, ReadexPro_700Bold,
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
  tabs: { flexDirection: 'row', backgroundColor: C.white, borderTopWidth: 1, borderColor: C.line, paddingTop: 6 },
  tabIc: { width: 52, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  tabIcOn: { backgroundColor: C.lime },
  tabBtn: { flex: 1, alignItems: 'center', gap: 2 },
  badge: { position: 'absolute', top: -5, end: 2, minWidth: 18, height: 18, borderRadius: 9, borderWidth: 2, borderColor: C.white, backgroundColor: C.green900, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4 },
  toast: { position: 'absolute', alignSelf: 'center', backgroundColor: C.green900, borderRadius: 16, paddingHorizontal: 18, paddingVertical: 10 },
});
