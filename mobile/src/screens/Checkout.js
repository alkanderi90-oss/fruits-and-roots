import { useMemo, useState } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, SectionList, TextInput, View, StyleSheet } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { Image } from 'expo-image';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { C, T, F, inputDir } from '../theme';
import { useT } from '../i18n';
import { useStore } from '../store';
import { api } from '../api';
import { Button } from '../components';
import { registerForOrderUpdates } from '../notifications';

const FIELDS = ['name', 'phone', 'area', 'block', 'street', 'avenue', 'house'];

export default function Checkout({ go, replace }) {
  const { data, cart, totalsFor, customer, saveCustomer, addOrder } = useStore();
  const { t, en, kd, area: areaLabel, slot: slotLabel } = useT();
  const methods = data.paymentMethods || [];
  const [f, setF] = useState(() => ({ ...Object.fromEntries(FIELDS.map(k => [k, customer[k] || ''])), notes: '', slot: data.slots[0], method: methods[0]?.id }));
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [areaOpen, setAreaOpen] = useState(false);
  const subs = data.subs || { on: false, pct: 0 };
  const [repeat, setRepeat] = useState(false);
  const [weekday, setWeekday] = useState(null);
  const totals = totalsFor(f.area, repeat ? subs.pct : 0);
  const set = k => v => setF(x => ({ ...x, [k]: k === 'phone' ? v.replace(/\D/g, '').slice(0, 8) : v }));

  const submit = async () => {
    const e = {};
    if (f.name.trim().length < 2) e.name = t('errName');
    if (!/^[4569]\d{7}$/.test(f.phone)) e.phone = t('errPhone');
    if (!f.area) e.area = t('errArea');
    ['block', 'street', 'house'].forEach(k => { if (!f[k].trim()) e[k] = t('errReq'); });
    if (!f.method) e.method = t('errMethod');
    if (repeat && weekday === null) e.weekday = t('errWeekday');
    setErrors(e);
    if (Object.keys(e).length) return;

    setBusy(true);
    try {
      const r = await api.checkout({ ...f, cart, lang: en ? 'en' : 'ar', ...(repeat ? { repeat: 'weekly', weekday } : {}) });
      if (!r.ok || !r.data?.ok) { setErrors(r.data?.errors || { payment: t('errGeneric') }); return; }
      saveCustomer(Object.fromEntries(FIELDS.map(k => [k, f[k]])));
      addOrder({ publicId: r.data.publicId, total: r.data.total, createdAt: new Date().toISOString(), cart });
      registerForOrderUpdates(r.data.publicId);
      await WebBrowser.openBrowserAsync(r.data.url, { toolbarColor: C.green800, controlsColor: C.white });
      replace('order', { publicId: r.data.publicId, fromCheckout: true });
    } catch (err) {
      setErrors({ payment: t('errNet') });
    } finally {
      setBusy(false);
    }
  };

  const general = errors.cart || errors.payment;

  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: C.cream }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 10 }} keyboardShouldPersistTaps="handled">
        <T w="b" style={st.h}>{t('yourDetails')}</T>
        <Field label={t('name')} error={errors.name}><Input en={en} value={f.name} onChangeText={set('name')} autoComplete="name" textContentType="name" /></Field>
        <Field label={t('phone')} error={errors.phone}>
          <View style={{ flexDirection: en ? 'row' : 'row-reverse', gap: 6 }}>
            <View style={st.prefix}><T w="sb">+965</T></View>
            <Input en value={f.phone} onChangeText={set('phone')} keyboardType="number-pad" placeholder="5xxxxxxx" style={{ flex: 1, textAlign: 'left', writingDirection: 'ltr' }} />
          </View>
        </Field>

        <T w="b" style={st.h}>{t('addressH')}</T>
        <Field label={t('area')} error={errors.area}>
          <Pressable onPress={() => setAreaOpen(true)} style={[st.input, st.select]}>
            <T style={{ color: f.area ? C.ink : C.muted }}>{f.area ? areaLabel(f.area) : t('chooseArea')}</T>
            <Ionicons name="chevron-down" size={18} color={C.muted} />
          </Pressable>
        </Field>
        <View style={st.two}>
          <Field label={t('block')} error={errors.block} half><Input en={en} value={f.block} onChangeText={set('block')} /></Field>
          <Field label={t('street')} error={errors.street} half><Input en={en} value={f.street} onChangeText={set('street')} /></Field>
          <Field label={t('avenue')} half><Input en={en} value={f.avenue} onChangeText={set('avenue')} /></Field>
          <Field label={t('house')} error={errors.house} half><Input en={en} value={f.house} onChangeText={set('house')} /></Field>
        </View>

        <T w="b" style={st.h}>{t('slotH')}</T>
        {data.slots.map(s => (
          <Pressable key={s} onPress={() => set('slot')(s)} style={[st.slot, f.slot === s && st.slotOn]} accessibilityRole="radio" accessibilityState={{ checked: f.slot === s }}>
            <View style={[st.radio, f.slot === s && st.radioOn]} />
            <T>{slotLabel(s)}</T>
          </Pressable>
        ))}

        {subs.on ? (
          <View style={[st.repeat, repeat && { borderStyle: 'solid', borderColor: C.green700 }]}>
            <Pressable onPress={() => setRepeat(x => !x)} style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}
              accessibilityRole="checkbox" accessibilityState={{ checked: repeat }}>
              <View style={[st.check, repeat && st.checkOn]}>{repeat ? <Ionicons name="checkmark" size={15} color={C.white} /> : null}</View>
              <View style={{ flex: 1 }}>
                <T w="b" style={{ color: C.green900 }}>{t('repeat')}</T>
                <T style={{ color: C.muted, fontSize: 12.5 }}>{t('repeatP', { n: subs.pct })}</T>
              </View>
              <Ionicons name="repeat" size={22} color={C.green700} />
            </Pressable>
            {repeat ? (
              <View style={{ gap: 6 }}>
                <T style={{ fontSize: 13, color: C.muted }}>{t('subDay')}</T>
                <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
                  {(data.weekdays || []).map(d => (
                    <Pressable key={d.id} onPress={() => setWeekday(d.id)} style={[st.day, weekday === d.id && st.dayOn]}
                      accessibilityRole="radio" accessibilityState={{ checked: weekday === d.id }}>
                      <T w="sb" style={{ fontSize: 13, color: weekday === d.id ? C.white : C.ink }}>{en ? d.en : d.ar}</T>
                    </Pressable>
                  ))}
                </View>
                {errors.weekday ? <T style={{ color: C.red, fontSize: 12.5 }}>{errors.weekday}</T> : null}
              </View>
            ) : null}
          </View>
        ) : null}

        <T w="b" style={st.h}>{t('payH')}</T>
        {methods.map(m => (
          <Pressable key={m.id} onPress={() => set('method')(m.id)} style={[st.slot, f.method === m.id && st.slotOn]} accessibilityRole="radio" accessibilityState={{ checked: f.method === m.id }}>
            <View style={[st.radio, f.method === m.id && st.radioOn]} />
            {m.img ? <Image source={m.img} style={{ width: 34, height: 22 }} contentFit="contain" /> : null}
            <T>{en ? m.name : m.name_ar}</T>
          </Pressable>
        ))}
        {errors.method ? <T style={{ color: C.red, fontSize: 12.5 }}>{errors.method}</T> : null}

        <Field label={t('notes')}><Input en={en} value={f.notes} onChangeText={set('notes')} multiline placeholder={t('notesPh')} style={{ height: 80, paddingTop: 10, textAlignVertical: 'top' }} /></Field>
      </ScrollView>

      <View style={st.foot}>
        {general ? <View style={st.err}><T style={{ color: C.red, fontSize: 14 }}>{general}</T></View> : null}
        {totals.subOff ? (
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <T style={{ color: C.green700 }}>{t('subOff')}</T><T style={{ color: C.green700 }}>− {kd(totals.subOff)}</T>
          </View>
        ) : null}
        <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <T style={{ color: C.muted }}>{t('delivery')}</T><T style={{ color: C.muted }}>{totals.del ? kd(totals.del) : t('free')}</T>
        </View>
        {totals.prepay ? (
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <T style={{ color: C.muted }}>{t('prepay')}</T><T style={{ color: C.muted }}>+ {kd(totals.prepay)}</T>
          </View>
        ) : null}
        <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <T w="b" style={{ fontSize: 18 }}>{t('total')}</T><T w="b" style={{ fontSize: 18 }}>{kd(totals.total)}</T>
        </View>
        <Button title={t('payNow')} onPress={submit} loading={busy} />
        <T style={{ color: C.muted, fontSize: 12, textAlign: 'center' }}>
          {data.paymentMode === 'live' ? t('modeLive') : data.paymentMode === 'test' ? t('modeTest') : t('modeMock')}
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

function Input({ style, en, ...rest }) {
  return <TextInput placeholderTextColor={C.muted} {...rest} style={[st.input, inputDir(en), style]} />;
}

function AreaPicker({ visible, areas, onClose, onPick }) {
  const [q, setQ] = useState('');
  const insets = useSafeAreaInsets();
  const { t, en, area: label, gov: govLabel, dir } = useT();
  const term = q.trim().toLowerCase();
  const sections = useMemo(() => Object.entries(areas)
    .map(([gov, list]) => ({ title: govLabel(gov), data: list.filter(a => a.includes(q.trim()) || label(a).toLowerCase().includes(term)) }))
    .filter(s => s.data.length), [areas, q, en]);
  return (
    <Modal visible={visible} animationType="slide" presentationStyle="pageSheet" onRequestClose={onClose}>
      <View style={[{ flex: 1, backgroundColor: C.white, paddingBottom: insets.bottom }, dir]}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, padding: 16 }}>
          <T w="b" style={{ fontSize: 19, flex: 1 }}>{t('chooseArea')}</T>
          <Pressable onPress={onClose} style={st.close} accessibilityLabel={t('close')}><Ionicons name="close" size={22} color={C.ink} /></Pressable>
        </View>
        <View style={{ paddingHorizontal: 16, paddingBottom: 8 }}>
          <TextInput value={q} onChangeText={setQ} placeholder={t('searchArea')} placeholderTextColor={C.muted} style={[st.input, inputDir(en)]} />
        </View>
        <SectionList
          sections={sections}
          keyExtractor={(a, i) => a + i}
          keyboardShouldPersistTaps="handled"
          renderSectionHeader={({ section }) => <T w="b" style={st.gov}>{section.title}</T>}
          renderItem={({ item }) => (
            <Pressable onPress={() => onPick(item)} style={({ pressed }) => [st.area, pressed && { backgroundColor: C.green50 }]}><T>{label(item)}</T></Pressable>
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
  repeat: { borderWidth: 1.5, borderStyle: 'dashed', borderColor: C.green600, borderRadius: 14, padding: 12, gap: 10, backgroundColor: '#f3fbe4', marginTop: 6 },
  check: { width: 22, height: 22, borderRadius: 7, borderWidth: 2, borderColor: C.green700, alignItems: 'center', justifyContent: 'center', marginTop: 1 },
  checkOn: { backgroundColor: C.green700 },
  day: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 999, borderWidth: 1, borderColor: C.line, backgroundColor: C.white },
  dayOn: { backgroundColor: C.green900, borderColor: C.green900 },
  area: { paddingHorizontal: 16, paddingVertical: 14, borderBottomWidth: 1, borderColor: C.line },
});
