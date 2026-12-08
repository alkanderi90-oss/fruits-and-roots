import { Platform } from 'react-native';
import { useStore } from './store';

// App texts. {placeholders} are filled by t('key', {name: value}).
const S = {
  ar: {
    announce: '🥬 مجموعة خضار كاملة بـ ', announceEnd: ' فقط', closed: 'المتجر مسكّر حالياً وما نستقبل طلبات، نرجع لكم قريب', brand: 'فروتس اند روتس', tagline: 'تذوّق الفرق، تذوّق الطازج',
    searchPh: 'دوّر على طماطم، مانجو، سلة فواكه…', searchShort: 'دوّر على منتج…',
    heroPill: '🇰🇼 من مزارع الكويت لباب بيتك', heroA: 'خضار وفواكه ', heroFresh: 'طازجة', heroB: '\nتوصلك لين البيت',
    heroP: 'عشرات الأصناف، سلات فواكه، وأطباق ضيافة لمناسباتك.', shopNow: 'تسوّق الحين',
    trust: [['🚚', 'توصيل لكل الكويت'], ['🌱', 'طازج يومياً'], ['💳', 'كي نت · فيزا'], ['↩️', 'ضمان الجودة']],
    catsH: 'تسوّق حسب القسم', offersH: 'عروض وباقات التوفير', saveChip: 'وفّر {v}', boxesH: 'كل باقات التوفير', vegOffer: 'مجموعة الخضار الأسبوعية',
    added: 'انضافت ✓', addToCart: 'أضف للسلة', buildH: 'سوّ سلتك بنفسك 🧺',
    buildP: 'اختر ١٢ صنف أو أكثر من الفواكه والخضار والورقيات، وكرر اللي تبيه', buildBtn: 'ابدأ الاختيار', off: 'خصم {n}٪', repeat: 'كرر هالطلب كل أسبوع', repeatP: 'ووفّر {n}٪ على الأصناف اللي ما عليها خصم. أول مرة تدفع هالطلب وطلب الأسبوع الجاي مقدماً، وبعدها كل أسبوع بأسبوعه. توقفه أو تلغيه متى ما تبي.', prepay: 'طلب الأسبوع الجاي مقدماً', subDay: 'يوم التوصيل كل أسبوع', errWeekday: 'اختار يوم التوصيل الأسبوعي', subOff: 'خصم الاشتراك', subManage: 'إدارة اشتراكك الأسبوعي', dealTag: 'عرض اليوم −{n}٪', dealNote: 'ناضج وجاهز للأكل، بسعر أحلى',
    kwH: 'خضروات كويتية طازجة 🇰🇼', seeAll: 'عرض الكل', deliveryH: '🚚 التوصيل',
    deliveryFee: 'رسوم التوصيل {fee} — مجاني للطلبات فوق {free}', minOrder: 'الحد الأدنى للطلب {v}',
    all: 'الكل', products: '{n} منتج', noResults: 'ما لقينا نتائج', tryOther: 'جرّب كلمة ثانية بدل «{q}»',
    origin: 'المنشأ: {o}', out: 'غير متوفر', kwTag: '🇰🇼 كويتي', pickN: '🧺 اختر الأصناف اللي تبيها', inside: 'شنو فيها؟', insideN: '{n} صنف', youSave: 'توفّر {v} عن شراها بالحبة', insideAdd: 'أضف للسلة — {p}', insideSwap: 'قد نستبدل بعض الأصناف بأصناف مماثلة حسب الجودة والتوافر.', pick: 'اختر',
    from: 'يبدأ من', oExact: 'اختر {n} صنف', oRange: 'اختر من {min} إلى {max} صنف', oOne: 'اختر {t}',
    bTotal: 'السعر: {p}', bMinLeft: 'اختر {n} كمان على الأقل', plus: '+{p}', incl: 'ضمن السعر', size: 'الحجم',
    oMinRepeat: 'اختر {n} صنف على الأقل، وتقدر تكرر نفس الصنف — الحد الأدنى {v}', bNeedTotal: 'الحد الأدنى {v} — باقي {left}', bPicked: 'اخترت {n}', was: 'بدل {p}', oExactRepeat: 'اختر {n} أصناف، وتقدر تكرر نفس الصنف', oRangeRepeat: 'اختر من {min} إلى {max} صنف، وتقدر تكرر نفس الصنف', oMinTotal: ' — الحد الأدنى {v}',
    tabs: { home: 'الرئيسية', shop: 'المتجر', cart: 'السلة', orders: 'طلباتي' },
    titles: { cart: 'سلتك', orders: 'طلباتي', checkout: 'إتمام الطلب', order: 'تفاصيل الطلب', shop: 'المتجر' },
    emptyCart: 'سلتك فاضية', emptyCartP: 'ابدأ بإضافة منتجاتك من المتجر', leftFree: 'باقي {v} وتحصل توصيل مجاني 🚚',
    freeOk: '🎉 طلبك عليه توصيل مجاني', subtotal: 'المجموع الفرعي', delivery: 'التوصيل', free: 'مجاني', total: 'الإجمالي',
    minWarn: 'الحد الأدنى للطلب {min} — باقي {left}', continue: 'متابعة الطلب',
    yourDetails: 'بياناتك', name: 'الاسم', phone: 'رقم الهاتف', addressH: 'عنوان التوصيل', area: 'المنطقة',
    chooseArea: 'اختار المنطقة', searchArea: 'دوّر على منطقتك…', block: 'القطعة', street: 'الشارع', avenue: 'الجادة (اختياري)',
    house: 'المنزل / الشقة', slotH: 'وقت التوصيل', notes: 'ملاحظات (اختياري)', notesPh: 'مثلاً: اتصل قبل لا توصل',
    payNow: 'ادفع الحين 🔒', modeLive: 'دفع آمن عن طريق MyFatoorah — كي نت · فيزا · ماستركارد',
    modeTest: 'بيئة اختبار MyFatoorah', modeMock: 'وضع التجربة — ما راح ينخصم أي مبلغ',
    payH: 'طريقة الدفع', errMethod: 'اختار طريقة الدفع',
    errName: 'اكتب الاسم', errPhone: 'رقم الهاتف لازم يكون ٨ أرقام', errArea: 'اختار المنطقة', errReq: 'مطلوب',
    errGeneric: 'صار خطأ، حاول مرة ثانية', errNet: 'تأكد من اتصال الإنترنت وحاول مرة ثانية',
    steps: [['new', 'استلمنا طلبك'], ['preparing', 'قيد التجهيز'], ['out', 'مع المندوب'], ['delivered', 'تم التوصيل']],
    paidH: 'شكراً {name}! طلبك وصل', paidP: 'بنجهز طلبك ونوصله في الوقت اللي اخترته.',
    failedH: 'ما تم الدفع', failedP: 'العملية ما اكتملت وما انخصم شي. تقدر تحاول مرة ثانية.',
    pendingH: 'بانتظار الدفع', pendingP: 'كمّل الدفع في الصفحة اللي انفتحت، وبتتحدث الحالة هني تلقائياً.',
    payAgain: 'حاول الدفع مرة ثانية', status: 'حالة الطلب', cancelled: 'هذا الطلب ملغي', orderNo: 'رقم الطلب',
    whatsapp: 'تواصل معنا بالواتساب', waText: 'استفسار عن طلب رقم {n}', orderErr: 'ما قدرنا نجيب حالة الطلب. اسحب للتحديث.',
    payDown: 'بوابة الدفع ما ترد، حاول بعد شوي', noOrders: 'ما عندك طلبات للحين',
    noOrdersP: 'طلباتك من التطبيق بتطلع هني وتقدر تتابع حالتها', order: 'طلب', orderN: 'طلب #{n}',
    pay: { paid: 'مدفوع', pending: 'بانتظار الدفع', failed: 'ما تم الدفع' },
    bSub: 'اختر {n} صنف مختلف — السعر {p}', bDone: '✅ اخترت {n} صنف', bCount: 'اخترت {n} من {max}', bClear: 'مسح الاختيار',
    bFill: '🎲 كمّل لي الباقي', bAdd: 'أضف للسلة — {p}', bLeft: 'باقي {n} صنف', bundleAdded: 'انضافت المجموعة للسلة ✓',
    bTabs: { vg: 'خضار', kw: 'خضروات كويتية', fr: 'فواكه', lv: 'ورقيات' },
    loadErr: 'ما قدرنا نوصل للمتجر. تأكد من الإنترنت وحاول مرة ثانية.', retry: 'حاول مرة ثانية',
    back: 'رجوع', close: 'إغلاق', inc: 'زيادة', dec: 'نقص', add: 'أضف {name}', langBtn: 'EN', langName: 'English',
    shopKw: 'تسوّق الخضار الكويتية',
  },
  en: {
    announce: '🥬 A full vegetable box for just ', announceEnd: '', closed: "We're closed right now and not taking orders — back soon", brand: 'Fruits & Roots', tagline: 'Taste the difference, taste fresh',
    searchPh: 'Search tomatoes, mango, fruit baskets…', searchShort: 'Search products…',
    heroPill: '🇰🇼 From Kuwaiti farms to your door', heroA: '', heroFresh: 'Fresh', heroB: ' fruit & vegetables\ndelivered home',
    heroP: 'Dozens of products, fruit baskets and platters for your occasions.', shopNow: 'Shop now',
    trust: [['🚚', 'Delivery across Kuwait'], ['🌱', 'Fresh daily'], ['💳', 'KNET · Visa'], ['↩️', 'Quality guarantee']],
    catsH: 'Shop by category', offersH: 'Offers & value boxes', saveChip: 'Save {v}', boxesH: 'All value boxes', vegOffer: 'Weekly vegetable box',
    added: 'Added ✓', addToCart: 'Add to cart', buildH: 'Build your own box 🧺',
    buildP: 'Pick 12 or more fruits, vegetables and greens — repeat any you like', buildBtn: 'Start picking', off: '{n}% off', repeat: 'Repeat this order every week', repeatP: "and save {n}% on items that aren't already discounted. The first time you pay for this order and next week's in advance, then week by week. Pause or cancel any time.", prepay: 'Next week, paid in advance', subDay: 'Weekly delivery day', errWeekday: 'Choose your weekly delivery day', subOff: 'Subscription discount', subManage: 'Manage your weekly subscription', dealTag: "Today's deal −{n}%", dealNote: 'Perfectly ripe, ready to enjoy',
    kwH: 'Fresh Kuwaiti vegetables 🇰🇼', seeAll: 'See all', deliveryH: '🚚 Delivery',
    deliveryFee: 'Delivery fee {fee} — free on orders over {free}', minOrder: 'Minimum order {v}',
    all: 'All', products: '{n} products', noResults: 'No results', tryOther: 'Try another word instead of “{q}”',
    origin: 'Origin: {o}', out: 'Out of stock', kwTag: '🇰🇼 Kuwaiti', pickN: '🧺 Pick the items you want', inside: "What's inside?", insideN: '{n} items', youSave: 'You save {v} vs buying separately', insideAdd: 'Add to cart — {p}', insideSwap: 'We may swap some items for similar ones depending on quality and availability.', pick: 'Choose',
    from: 'From', oExact: 'Choose {n} items', oRange: 'Choose {min} to {max} items', oOne: 'Choose the {t}',
    bTotal: 'Price: {p}', bMinLeft: 'Pick at least {n} more', plus: '+{p}', incl: 'Included', size: 'Size',
    oMinRepeat: 'Choose at least {n} items — you can pick the same item more than once. Minimum {v}', bNeedTotal: 'Minimum {v} — {left} to go', bPicked: '{n} picked', was: 'was {p}', oExactRepeat: 'Choose {n} items — you can pick the same item more than once', oRangeRepeat: 'Choose {min} to {max} items — you can pick the same item more than once', oMinTotal: '. Minimum {v}',
    tabs: { home: 'Home', shop: 'Shop', cart: 'Cart', orders: 'My orders' },
    titles: { cart: 'Your cart', orders: 'My orders', checkout: 'Checkout', order: 'Order details', shop: 'Shop' },
    emptyCart: 'Your cart is empty', emptyCartP: 'Start adding products from the shop', leftFree: '{v} more for free delivery 🚚',
    freeOk: '🎉 Your order gets free delivery', subtotal: 'Subtotal', delivery: 'Delivery', free: 'Free', total: 'Total',
    minWarn: 'Minimum order is {min} — {left} to go', continue: 'Continue',
    yourDetails: 'Your details', name: 'Name', phone: 'Phone number', addressH: 'Delivery address', area: 'Area',
    chooseArea: 'Choose your area', searchArea: 'Search your area…', block: 'Block', street: 'Street', avenue: 'Avenue (optional)',
    house: 'House / Apartment', slotH: 'Delivery time', notes: 'Notes (optional)', notesPh: 'e.g. Call before you arrive',
    payNow: 'Pay now 🔒', modeLive: 'Secure payment by MyFatoorah — KNET · Visa · Mastercard',
    modeTest: 'MyFatoorah test environment', modeMock: 'Test mode — you will not be charged',
    payH: 'Payment method', errMethod: 'Choose a payment method',
    errName: 'Enter your name', errPhone: 'Phone number must be 8 digits', errArea: 'Choose your area', errReq: 'Required',
    errGeneric: 'Something went wrong, please try again', errNet: 'Check your internet connection and try again',
    steps: [['new', 'Order received'], ['preparing', 'Preparing'], ['out', 'Out for delivery'], ['delivered', 'Delivered']],
    paidH: 'Thank you {name}! Your order is in', paidP: "We'll prepare your order and deliver it in the time you chose.",
    failedH: 'Payment not completed', failedP: "The payment didn't go through and nothing was charged. You can try again.",
    pendingH: 'Waiting for payment', pendingP: 'Complete the payment in the page that opened; this updates automatically.',
    payAgain: 'Try paying again', status: 'Order status', cancelled: 'This order was cancelled', orderNo: 'Order no.',
    whatsapp: 'Contact us on WhatsApp', waText: 'Question about order no. {n}', orderErr: "Couldn't load the order. Pull to refresh.",
    payDown: "The payment gateway isn't responding, try again shortly", noOrders: 'No orders yet',
    noOrdersP: 'Your orders from the app appear here so you can track them', order: 'Order', orderN: 'Order #{n}',
    pay: { paid: 'Paid', pending: 'Awaiting payment', failed: 'Not paid' },
    bSub: 'Pick {n} different items — price {p}', bDone: '✅ {n} items picked', bCount: 'Picked {n} of {max}', bClear: 'Clear selection',
    bFill: '🎲 Fill the rest', bAdd: 'Add to cart — {p}', bLeft: '{n} more to pick', bundleAdded: 'Box added to cart ✓',
    bTabs: { vg: 'Vegetables', kw: 'Kuwaiti', fr: 'Fruits', lv: 'Greens' },
    loadErr: "Couldn't reach the store. Check your internet and try again.", retry: 'Try again',
    back: 'Back', close: 'Close', inc: 'Increase', dec: 'Decrease', add: 'Add {name}', langBtn: 'ع', langName: 'العربية',
    shopKw: 'Shop Kuwaiti vegetables',
  },
};

const fill = (s, vars) => (vars ? s.replace(/\{(\w+)\}/g, (_, k) => vars[k]) : s);

// Everything a screen needs for the current language
export function useT() {
  const { lang, data } = useStore();
  const en = lang === 'en';
  const dict = S[lang] || S.ar;
  const slotIndex = s => (data?.slots || []).indexOf(s);
  return {
    lang, en,
    t: (key, vars) => fill(dict[key] ?? key, vars),
    d: dict,
    num: n => Number(n).toLocaleString(en ? 'en-US' : 'ar-KW'),
    kd: n => en
      ? 'KD ' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 })
      : Number(n).toLocaleString('ar-KW', { minimumFractionDigits: 3, maximumFractionDigits: 3 }) + ' د.ك',
    pn: p => (en ? p.name_en : p.name) || p.name,          // product name
    vl: v => (en ? v.label_en : v.label) || v.name,        // size label, e.g. "3 kg"
    ch: c => (en ? c.name_en : c.name) || c.name,          // a choice inside a box/basket
    ot: o => (en ? o.title_en : o.title) || o.title,       // a choice list's title
    po: p => (en ? p.origin_en : p.origin) || '',          // product origin
    cn: c => (en ? c.name_en : c.name) || c.name,          // category name
    area: a => (en ? data?.areasEn?.[a] : a) || a,
    gov: g => (en ? data?.govEn?.[g] : g) || g,
    slot: s => (en ? data?.slotsEn?.[slotIndex(s)] : s) || s,
    sep: en ? ', ' : '، ',
    // layout direction for a screen's outer View (works in Expo Go and real builds alike)
    dir: { direction: en ? 'ltr' : 'rtl' },
    // icons that point "back"/"forward" swap with the reading direction
    backIcon: en ? 'arrow-back' : 'arrow-forward',
    nextIcon: en ? 'chevron-forward' : 'chevron-back',
  };
}

// The phone's own RTL switch is ignored by Expo Go and needs a restart, so the app
// sets the direction on its views instead (see `dir` above). On the web the page
// direction is set here.
export async function applyDirection(lang) {
  if (Platform.OS === 'web' && typeof document !== 'undefined') {
    document.documentElement.setAttribute('dir', lang === 'en' ? 'ltr' : 'rtl');
    document.documentElement.setAttribute('lang', lang);
  }
}
