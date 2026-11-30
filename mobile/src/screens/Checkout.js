import { useMemo, useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, SectionList, TextInput, View, StyleSheet } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { C, T, F, kd, inputDir } from '../theme';
import { useStore } from '../store';
import { api } from '../api';
import { Button } from '../components';
import { registerForOrderUpdates } from '../notifications';

const FIELDS = ['name', 'phone', 'area', 'block', 'street', 'avenue', 'house'];

export default function Checkout({ go, replace }) {
  const { data, cart, totals, customer, saveCustomer, addOrder } = useStore();
  const [f, setF] = useState(() => ({ ...Object.fromEntries(FIELDS.map(k => [k, customer[k] || ''])), notes: '', slot: data.slots[0] }));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [areaOpen, setAreaOpen] = useState(false);
  const set = k => v => setF(x => ({ ...x, [k]: k === 'phone' ? v.replace(/\D/g, '').slice(0, 8) : v }));

  const submit = async () => {
    const e = {};
    if (f.name.trim().length < 2) e.name = 'اكتب الاسم';
    if (!/^[4569]\d{7}$/.test(f.phone)) e.phone = 'رقم الهاتف لازم يكون ٨ أرقام';
    if (!f.area) e.area = 'اختار المنطقة';
    ['block', 'street', 'house'].forEach(k => { if (!f[k].trim()) e[k] = 'مطلوب'; });
    setErrors(e);
    if (Object.keys(e).length) return;

    setBusy(true);
    try {
      const r = await api.checkout({ ...f, cart });
      if (!r.ok || !r.data?.ok) { setErrors(r.data?.errors || { payment: 'صار خطأ، حاول مرة ثانية' }); return; }
      saveCustomer(Object.fromEntries(FIELDS.map(k => [k, f[k]])));
      addOrder({ publicId: r.data.publicId, total: r.data.total, createdAt: new Date().toISOString(), cart });
      registerForOrderUpdates(r.data.publicId);
      await WebBrowser.openBrowserAsync(r.data.url, { toolbarColor: C.green800, controlsColor: C.white });
      replace('order', { publicId: r.data.publicId, fromCheckout: true });
    } catch (err) {
      setErrors({ payment: 'تأكد من اتصال الإنترنت وحاول مرة ثانية' });
    } finally {
      setBusy(false);
    }
  };

  const general = errors.cart || errors.payment;

  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: C.cream }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 10 }} keyboardShouldPersistTaps="handled">
        <T w="b" style={st.h}>بياناتك</T>
        <Field label="الاسم" error={errors.name}><Input value={f.name} onChangeText={set('name')} autoComplete="name" textContentType="name" /></Field>
        <Field label="رقم الهاتف" error={errors.phone}>
          <View style={{ flexDirection: 'row-reverse', gap: 6 }}>
            <View style={st.prefix}><T w="sb">+965</T></View>
            <Input value={f.phone} onChangeText={set('phone')} keyboardType="number-pad" placeholder="5xxxxxxx" style={{ flex: 1, textAlign: 'left', writingDirection: 'ltr' }} />
          </View>
        </Field>

        <T w="b" style={st.h}>عنوان التوصيل</T>
        <Field label="المنطقة" error={errors.area}>
          <Pressable onPress={() => setAreaOpen(true)} style={[st.input, st.select]}>
            <T style={{ color: f.area ? C.ink : C.muted }}>{f.area || 'اختار المنطقة'}</T>
            <Ionicons name="chevron-down" size={18} color={C.muted} />
          </Pressable>
        </Field>
        <View style={st.two}>
          <Field label="القطعة" error={errors.block} half><Input value={f.block} onChangeText={set('block')} /></Field>
          <Field label="الشارع" error={errors.street} half><Input value={f.street} onChangeText={set('street')} /></Field>
          <Field label="الجادة (اختياري)" half><Input value={f.avenue} onChangeText={set('avenue')} /></Field>
          <Field label="المنزل / الشقة" error={errors.house} half><Input value={f.house} onChangeText={set('house')} /></Field>
        </View>

        <T w="b" style={st.h}>وقت التوصيل</T>
        {data.slots.map(s => (
          <Pressable key={s} onPress={() => set('slot')(s)} style={[st.slot, f.slot === s && st.slotOn]} accessibilityRole="radio" accessibilityState={{ checked: f.slot === s }}>
            <View style={[st.radio, f.slot === s && st.radioOn]} />
            <T>{s}</T>
          </Pressable>
        ))}

        <Field label="ملاحظات (اختياري)"><Input value={f.notes} onChangeText={set('notes')} multiline placeholder="مثلاً: اتصل قبل لا توصل" style={{ height: 80, paddingTop: 10, textAlignVertical: 'top' }} /></Field>
      </ScrollView>

      <View style={st.foot}>
        {general ? <View style={st.err}><T style={{ color: C.red, fontSize: 14 }}>{general}</T></View> : null}
        <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <T w="b" style={{ fontSize: 18 }}>الإجمالي</T><T w="b" style={{ fontSize: 18 }}>{kd(totals.total)}</T>
        </View>
        <Button title="ادفع الحين 🔒" onPress={submit} loading={busy} />
        <T style={{ color: C.muted, fontSize: 12, textAlign: 'center' }}>
          {data.paymentMode === 'live' ? 'دفع آمن عن طريق MyFatoorah — كي نت · Apple Pay · فيزا' : data.paymentMode === 'test' ? 'بيئة اختبار MyFatoorah' : 'وضع التجربة — ما راح ينخصم أي مبلغ'}
        </T>
      </View>

      <AreaPicker visible={areaOpen} areas={data.areas} onClose={() => setAreaOpen(false)} onPick={a => { set('area')(a); setAreaOpen(false); }} />
    </KeyboardAvoidingView>
  );
}

function Field({ label, error, children, half }) {
  return (
    <View style={[{ gap: 4 }, half && { width: '48.5%' }]}>
      <T style={{ fontSize: 13, color: C.muted }}>{label}</T>
      {children}
      {error ? <T style={{ color: C.red, fontSize: 12.5 }}>{error}</T> : null}
    </View>
  );
}

function Input({ style, ...rest }) {
  return <TextInput placeholderTextColor={C.muted} {...rest} style={[st.input, inputDir, style]} />;
}

function AreaPicker({ visible, areas, onClose, onPick }) {
  const [q, setQ] = useState('');
  const insets = useSafeAreaInsets();
  const sections = useMemo(() => Object.entries(areas)
    .map(([gov, list]) => ({ title: gov, data: list.filter(a => a.includes(q.trim())) }))
    .filter(s => s.data.length), [areas, q]);
  return (
    <Modal visible={visible} animationType="slide" presentationStyle="pageSheet" onRequestClose={onClose}>
      <View style={{ flex: 1, backgroundColor: C.white, paddingBottom: insets.bottom }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, padding: 16 }}>
          <T w="b" style={{ fontSize: 19, flex: 1 }}>اختار المنطقة</T>
          <Pressable onPress={onClose} style={st.close} accessibilityLabel="إغلاق"><Ionicons name="close" size={22} color={C.ink} /></Pressable>
        </View>
        <View style={{ paddingHorizontal: 16, paddingBottom: 8 }}>
          <TextInput value={q} onChangeText={setQ} placeholder="دوّر على منطقتك…" placeholderTextColor={C.muted} style={[st.input, inputDir]} />
        </View>
        <SectionList
          sections={sections}
          keyExtractor={(a, i) => a + i}
          keyboardShouldPersistTaps="handled"
          renderSectionHeader={({ section }) => <T w="b" style={st.gov}>{section.title}</T>}
          renderItem={({ item }) => (
            <Pressable onPress={() => onPick(item)} style={({ pressed }) => [st.area, pressed && { backgroundColor: C.green50 }]}><T>{item}</T></Pressable>
          )}
        />
      </View>
    </Modal>
  );
}

const st = StyleSheet.create({
  h: { fontSize: 16, color: C.green900, marginTop: 6 },
  input: { height: 48, borderWidth: 1, borderColor: C.line, borderRadius: 12, paddingHorizontal: 14, backgroundColor: C.white, fontFamily: F.r, fontSize: 15, color: C.ink },
  prefix: { height: 48, paddingHorizontal: 12, justifyContent: 'center', backgroundColor: C.green50, borderWidth: 1, borderColor: C.line, borderRadius: 12 },
  select: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  two: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 10 },
  slot: { flexDirection: 'row', alignItems: 'center', gap: 10, borderWidth: 1, borderColor: C.line, borderRadius: 12, padding: 14, backgroundColor: C.white },
  slotOn: { borderColor: C.green600, backgroundColor: C.green50 },
  radio: { width: 18, height: 18, borderRadius: 9, borderWidth: 2, borderColor: C.line },
  radioOn: { borderColor: C.green700, borderWidth: 6 },
  foot: { backgroundColor: C.white, borderTopWidth: 1, borderColor: C.line, padding: 16, gap: 8 },
  err: { backgroundColor: C.red50, borderRadius: 12, padding: 10 },
  close: { width: 42, height: 42, borderRadius: 21, borderWidth: 1, borderColor: C.line, alignItems: 'center', justifyContent: 'center' },
  gov: { backgroundColor: C.green50, paddingHorizontal: 16, paddingVertical: 6, color: C.green900 },
  area: { paddingHorizontal: 16, paddingVertical: 14, borderBottomWidth: 1, borderColor: C.line },
});
