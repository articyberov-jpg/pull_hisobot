/* Pulim Hisobot Mini App — vanilla JS, no build step. */
const tg = window.Telegram?.WebApp;
// initData normally comes from telegram-web-app.js. As a fallback (script blocked or slow, some Desktop builds)
// read it from the launch URL hash ourselves and keep it for reloads within the session.
const INIT = (() => {
  let v = tg?.initData || "";
  if (!v) {
    try { v = new URLSearchParams(location.hash.slice(1)).get("tgWebAppData") || ""; } catch (e) {}
  }
  if (!v) v = sessionStorage.getItem("ph_init") || "";
  if (v) sessionStorage.setItem("ph_init", v);
  return v;
})();
// Signed per-user token that the bot puts into every link (?t=...): works even when initData is missing.
let OPEN = (() => { try { return new URLSearchParams(location.search).get("open") || ""; } catch (e) { return ""; } })();
const LINK_TOKEN = (() => {
  let v = new URLSearchParams(location.search).get("t") || sessionStorage.getItem("ph_t") || "";
  if (v) sessionStorage.setItem("ph_t", v);
  return v;
})();
tg?.ready(); tg?.expand();
try { tg?.setHeaderColor?.("secondary_bg_color"); } catch (e) {}

const I18N = {
  uz: {
    tab_home: "Asosiy", tab_history: "Tarix", tab_report: "Hisobot", tab_profile: "Profil",
    morning: "Xayrli tong", day: "Xayrli kun", evening: "Xayrli kech", night: "Xayrli tun",
    spent_today: "Bugun sarflandi", wallet: "Hamyon va kartalarda", this_month: "Shu oy",
    quick_ph: "masalan: tushlik 45k", expense: "Xarajat", income: "Daromad", budget: "Budjet", report: "Hisobot",
    recent: "So'nggi yozuvlar", see_all: "Hammasi", no_entries: "Hali yozuvlar yo'q. Birinchisini qo'shing!",
    history: "Tarix", search: "Qidirish", entries_n: "ta yozuv", deleted: "O'chirilganlar", back: "Orqaga",
    today: "Bugun", yesterday: "Kecha", description: "Izoh (ixtiyoriy)", save: "Saqlash", delete: "O'chirish", edit_debt: "Qarzni tahrirlash", edit: "Tahrirlash", add_comment: "Izoh qo'shish",
    restore: "Tiklash", saved: "Saqlandi", removed: "O'chirildi", restored: "Tiklandi",
    spent_in: "Sarflandi", income_label: "Daromad", highlights: "Asosiy", biggest: "Eng katta xarajat",
    forecast: "Shu sur'atda oy oxirigacha ~{x} sarflanadi", tip: "Maslahat", running: "Oy davomida jami",
    this_month_l: "Shu oy", forecast_l: "Prognoz", by_day: "Kunlar bo'yicha", this_day: "shu kuni", no_spend: "xarajat yo'q", avg: "o'rtacha",
    categories: "Kategoriyalar", exp_cats: "Xarajat kategoriyalari", inc_cats: "Daromad kategoriyalari",
    settings: "Sozlamalar", daily_report: "Kunlik hisobot", weekly_report: "Haftalik hisobot",
    reminders: "Eslatmalar", language: "Til", money: "Pul", budgets: "Budjetlar", accounts: "Hisoblar va balans",
    export: "Excel/CSV ga yuklash", delete_data: "Barcha ma'lumotlarni o'chirish",
    delete_confirm: "Barcha yozuvlar, kartalar, maqsadlar, qarzlar, budjetlar, kategoriyalar va PIN-kod butunlay o'chiriladi. Pro obuna va til saqlanadi. Davom etasizmi?", version: "Versiya",
    acc_title: "Hisoblar", select_all: "Hammasi", selected_n: "Tanlandi: {n}", delete_n_confirm: "{n} ta yozuv o'chirilsinmi? Ularni «O'chirilganlar» bo'limidan qaytarish mumkin.", per_day_a: "kuniga ≈ {a}", days_left: "{n} kun qoldi", budget_hint: "Oylik limit qo'ying va yana qancha sarflash mumkinligini kuzating", edit_limit: "Limitni o'zgartirish", total_short: "Umumiy", remove_limit: "Limitni olib tashlash", card_color: "Karta rangi", tab_cards: "Kartalar", tab_goals: "Maqsadlar", tab_debts: "Qarzlar",
    new_goal: "Yangi jamg'arma maqsadi", goal_icon: "Belgi", goal_emoji_ph: "Istalgan emojini kiriting...", goal_name: "Maqsad nomi",
    goal_name_ph: "Masalan, yangi iPhone, Dubayga sayohat", goal_target: "Maqsad summasi", goal_currency: "Valyuta", goal_date: "Maqsad sanasi",
    goal_color: "Karta rangi", goal_create: "Maqsad yaratish", goal_edit: "Maqsadni tahrirlash", goals_empty: "Hali maqsad yo'q. Nimaga pul yig'yapsiz?",
    goal_add_money: "To'ldirish", goal_take: "Olish", goal_saved_of: "{a} / {b}", goal_days_left: "{n} kun qoldi", goal_overdue: "Muddat o'tdi",
    goal_per_month: "Oyiga ≈ {a}", goal_done: "Maqsadga yetdingiz! 🎉", goal_delete_confirm: "Maqsad o'chirilsinmi? Yig'ilgan pul kartalarga qaytadi.",
    from_card: "Qaysi kartadan", to_card: "Qaysi kartaga", amount: "Summa", no_card: "Kartani hisobga olmaslik",
    add_debt: "Qarz qo'shish", i_owe: "Men qarzdorman", owed_me: "Menga qarzdor", creditor: "Kimdan", debtor: "Kimga", person_ph: "Ism",
    credit_to: "Kartaga tushirish", debit_from: "Kartadan yechish", choose_acc: "Hisobni tanlang", add_interest: "Komissiya / foiz qo'shish",
    interest: "Ustama summa", due_date: "Qaytarish sanasi (ixtiyoriy)", comment: "Izoh (ixtiyoriy)", note_ph: "Eslatma...",
    debts_empty: "Qarzlar yo'q. Yaxshi! 👌", debt_pay: "To'lov kiritish", debt_got: "Qaytarishdi", debt_close: "Qarzni yopish",
    debt_delete_confirm: "Qarz o'chirilsinmi? Kartalardagi o'zgarishlar ham bekor qilinadi.", debt_left: "Qoldi", debt_due: "{d} gacha",
    closed_debts: "Yopilgan qarzlar", total_with_interest: "Ustama bilan", overview_goals: "Maqsadlar", overview_owe: "Men qarzdorman", overview_lent: "Menga qarzdor",
    goal_more_than_saved: "Yig'ilgandan ko'p olib bo'lmaydi",
    add_category: "Kategoriya qo'shish", rates: "Valyuta kurslari", rates_src: "Manba: O'zbekiston Markaziy banki (cbu.uz)", show_sums: "Summalarni ko'rsatish", hide_sums: "Summalarni yashirish", account: "Hisob", subcat: "Subkategoriya", subcats: "Subkategoriyalar", add_sub: "Qo'shish", sub_name: "Subkategoriya nomi", no_subs: "Hali subkategoriya yo'q", cash_group: "Naqd pul", cards_group: "Kartalar", tap_cat_hint: "Subkategoriyalarni sozlash uchun kategoriyani bosing", cat_name: "Nomi", emoji: "Emoji", limit_total: "Umumiy oylik limit",
    limit: "Oylik limit", left: "qoldi", over: "oshib ketdi", start_balance: "Boshlang'ich balans",
    nothing_found: "Hech narsa topilmadi", ai_fail: "AI javob bermadi, qayta urinib ko'ring", not_found_amount: "Summa topilmadi",
    voice_hint: "Ovozli xabarni bot chatiga yuboring — men hisoblab yozib qo'yaman", reading: "Chek o'qilmoqda…",
    added_n: "{n} ta yozuv qo'shildi", cash: "Naqd", card: "Karta", no_tip: "Maslahat uchun yetarli ma'lumot yo'q",
    all: "Hammasi", currency: "so'm", no_budgets: "Budjet qo'yilmagan", set_limit: "Limit qo'yish",
    f_category: "Kategoriya", f_period: "Davr", p_all: "Butun davr", p_today: "Bugun", p_yesterday: "Kecha",
    p_week: "So'nggi 7 kun", p_month: "Shu oy", p_prev_month: "O'tgan oy", p_custom: "Boshqa davr", p_from: "Dan", p_to: "Gacha",
    apply: "Qo'llash", reset: "Tozalash",
    stats: "Statistika", since: "Hisob yuritilmoqda", entries_total: "Yozuvlar", streak: "Ketma-ket kunlar",
    report_time: "Hisobot vaqti", theme: "Mavzu", th_auto: "Avto", th_light: "Yorug'", th_dark: "Qorong'i",
    def_currency: "Asosiy valyuta", security: "Xavfsizlik", pin: "PIN-kod", pin_enter: "PIN-kodni kiriting",
    pin_new: "Yangi PIN-kod (4 raqam)", pin_repeat: "PIN-kodni takrorlang", pin_mismatch: "Kodlar mos kelmadi",
    pin_wrong: "Noto'g'ri PIN-kod", pin_forgot: "Kodni unutdingizmi? Botga /resetpin yuboring",
    pin_off_confirm: "PIN-kod o'chirilsinmi?", share: "Botni ulashish", invited: "Taklif qilinganlar",
    enter_amount: "Summani kiriting", share_text: "Xarajatlarni bitta xabar bilan yozaman: matn, ovoz yoki chek rasmi. Sinab ko'ring!", days: "kun",
    export_xlsx: "Excel'ga yuklash", export_sending: "Fayl tayyorlanmoqda…", export_sent: "✅ Excel fayl bot chatiga yuborildi",
    cards: "Kartalar", my_cards: "Mening kartalarim", total_balance: "Umumiy balans", all_time: "Butun davr",
    main: "Asosiy", new_card: "Yangi karta", add_card: "Karta qo'shish", card_name: "Karta nomi",
    card_name_ph: "masalan: Uzum Bank", initial_balance: "Boshlang'ich balans", currency_l: "Valyuta",
    pro_pitch: "Ovoz, cheklar va AI — cheklovsiz", pro_try: "Sinash", pro_until: "Pro faol — {d} gacha",
    pro_free_now: "Hozir: bepul tarif", today_usage: "Bugun ishlatildi", voice_photo: "Ovoz va cheklar",
    pro_r_ai: "AI yozuvlar", pro_r_voice: "Ovozli xabarlar", pro_r_photo: "Chek rasmlari", pro_r_basic: "Oddiy yozuvlar va hisobotlar",
    per_day: "{n} / kun", shared_limit: "ovoz bilan birga", plan_month: "1 oy", plan_year: "1 yil", plan_m3: "3 oy", plan_m6: "6 oy",
    pz_need: "Bu Pro imkoniyati", pz_title: "Pro bilan ko'proq imkoniyat", pz_sub: "AI, ovoz va cheklar — cheklovsiz", pz_choose: "Tarifni tanlang", pz_best: "ENG FOYDALI", pz_mo: "oy",
    pz_buy: "{p} ga sotib olish", pz_offer: "To'lov orqali siz ommaviy ofertani qabul qilasiz", legal_offer: "Ommaviy oferta",
    legal_privacy: "Maxfiylik siyosati", legal_privacy_s: "Barcha ma'lumotlar maxfiy saqlanadi", thanks: "Biz bilan ekaningiz uchun rahmat!", close: "Yopish", pz_f_adv: "AI maslahatchi", pz_f_adv_s: "Haftalik tahlil va xarajatlar haqida savollar",
    pz_f_rec: "Doimiy to'lovlar", pz_f_rec_s: "Ijara, internet, kredit — o'zi yoziladi va eslatadi",
    advisor: "AI maslahatchi", notif: "Bildirishnomalar", accent: "Rang mavzusi", bg: "Fon", look: "Ko'rinish", hint_title: "Bot chatidan ham bo'ladi", hint_goals: "Botga summa va maqsad nomini yozing, masalan:", hint_debts: "Botga kimga va qancha ekanini yozing, masalan:", hint_voice: "Ovozli xabar bilan ham ishlaydi", sup_title: "Yordam chati", sup_sub: "Bizga yozing — shu yerda javob beramiz", sup_hint: "Odatda bir kun ichida javob beramiz", sup_ph: "Savol yoki muammoni yozing…", sup_hello: "Assalomu alaykum! 👋 Nima bo'lganini yoki taklifingizni yozing. Javob shu yerga va bot chatiga keladi.", sup_team: "👨‍💼 Jamshid · mutaxassis", sup_sent: "✅ Yuborildi", sup_fail: "Yuborib bo'lmadi, keyinroq urinib ko'ring", sup_off: "Yordam xizmati hali ulanmagan", done: "Tayyor", acc_sample: "Oziq-ovqat", acc_violet: "Binafsha", acc_pink: "Pushti", acc_blue: "Ko'k", acc_green: "Yashil", acc_orange: "To'q sariq", acc_teal: "Feruza", acc_graphite: "Grafit", bg_none: "fonsiz", bg_aurora: "Shafaq", bg_sunset: "Quyosh botishi", bg_ocean: "Okean", bg_mint: "Yalpiz", bg_lavender: "Lavanda", bg_doodle: "Naqsh", bg_peach: "Shaftoli", bg_sky: "Osmon", bg_sakura: "Sakura", bg_forest: "O'rmon", bg_candy: "Karamel", bg_night: "Tun", bg_ornament: "Ornament", bg_confetti: "Konfetti", bg_pro_note: "Yana 11 ta fon Pro'da mavjud", pz_f_bg: "Chiroyli fonlar", pz_f_bg_s: "11 ta qo'shimcha fon va naqsh", notif_off: "O'chirilgan", adv_card_s: "Xarajatlaringiz haqida so'rang yoki hafta tahlilini oling", adv_sub: "Xarajatlaringiz haqida so'rang", adv_hello: "Salom! Men sizning yozuvlaringizni ko'raman. Xarajatlar haqida istalgan savol bering 👇",
    adv_examples: "Shu oyda kafega qancha ketdi?|Qayerda tejashim mumkin?|Bu oyni o'tgan oy bilan solishtir|Eng katta xarajatlarim qaysi?",
    adv_week_btn: "Hafta tahlili", adv_ph: "Savol yozing...", adv_pro_note: "Maslahatchi — Pro imkoniyati", adv_fail: "Hozir javob bera olmadim, keyinroq urinib ko'ring",
    adv_limit: "Bugungi savollar limiti tugadi", adv_week_empty: "Bu hafta yozuvlar yo'q",
    recurring: "Doimiy to'lovlar", rec_hint: "Ijara, internet, kredit, obunalar yoki oylik — kerakli kunda o'zi yoziladi, bir kun oldin eslatadi.",
    rec_empty: "Hali doimiy to'lovlar yo'q", rec_add: "Doimiy to'lov qo'shish", rec_edit: "Doimiy to'lov", rec_pro: "Doimiy to'lovlar — Pro imkoniyati",
    rec_name: "Nomi", rec_name_ph: "Masalan: Ijara", rec_repeat: "Takrorlash", rec_monthly: "Har oy", rec_weekly: "Har hafta", rec_day: "Oyning qaysi kuni",
    rec_wd: "Hafta kuni", rec_auto: "O'zi yozib qo'yish", rec_auto_s: "O'chirilsa — faqat tugma bilan eslatadi", rec_remind: "Bir kun oldin eslatish",
    rec_active: "Faol", rec_del_confirm: "Doimiy to'lovni o'chirasizmi?", rec_every_md: "har oyning {d}-kuni", rec_every_wd: "har hafta: {d}",
    rec_next: "keyingisi", rec_manual_s: "tugma bilan", rec_month_total: "Oyiga jami: {x}", pz_trial: "{n} kun bepul sinab ko'rish", pz_extend: "{p} ga uzaytirish", pz_once: "Bir martalik to'lov. Avtomatik yechib olinmaydi.",
    pz_f_ai: "AI yozuvlar cheklovsiz", pz_free_n: "Bepul: kuniga {n} ta", pz_f_voice: "Ovozli xabarlar cheklovsiz",
    pz_f_photo: "Chek rasmlari cheklovsiz", pz_f_photo_s: "Bepul: ovoz bilan umumiy limit", pz_f_excel: "Excel'ga yuklab olish",
    pz_f_excel_s: "Barcha yozuvlar jadvalda", pz_f_support: "Loyiha rivojiga yordam", pz_f_support_s: "Bepul qismi hamma uchun ochiq qoladi",
    per_month_eq: "oyiga {n}", buy: "Sotib olish", extend: "Uzaytirish", free_pro: "Bepul Pro",
    invite_friend: "Do'stni taklif qiling", ref_rule: "U {n} ta yozuv qilsa — sizga +{d} kun Pro", ref_got: "bonus olindi",
    pro_note: "💜 Pro bilan siz Pulim Hisobot rivojini qo'llab-quvvatlaysiz. Bepul qismi hamma uchun ochiq qoladi.",
    pro_on: "Pro yoqildi 🎉", limit_media: "Bugungi ovoz/chek limiti tugadi", ai_limit_short: "AI limiti tugadi",
    payment: "To'lov", pay_now: "To'lash", cl_1: "«To'lash» tugmasini bosing va Click, Payme yoki karta orqali to'lang.",
    pro_forever: "Asoschi — Pro muddatsiz", pay_soon: "To'lov tez orada ulanadi", pay_opened: "To'lov sahifasi ochildi. To'lovdan so'ng bot xabar beradi",
    pay_unavailable: "To'lov sahifasi hozir ishlamayapti, keyinroq urinib ko'ring", pay_by_card: "Karta orqali to'lov", plan: "Tarif", amount: "Summa", card_number: "Karta raqami", copied: "Nusxalandi",
    cp_1: "Summani shu kartaga o'tkazing.", cp_2: "Bot chatida rekvizitlar bilan xabar keldi — unga chek skrinshotini javob qilib yuboring.",
    cp_3: "Tekshiruvdan so'ng Pro yoqiladi va bot xabar beradi.", go_chat: "Bot chatiga o'tish",
    bank: "Bank", choose_bank: "Bankni tanlang", search_bank: "Bank qidirish", other_bank: "Boshqa bank",
    pay_system: "To'lov tizimi",
    make_main: "Asosiy qilish", add: "Qo'shish", delete_card: "Kartani o'chirish",
    delete_card_confirm: "Karta o'chiriladi, uning yozuvlari asosiy hisobga o'tadi. Davom etasizmi?", edit_card: "Karta",
  },
  ru: {
    tab_home: "Главная", tab_history: "История", tab_report: "Отчёт", tab_profile: "Профиль",
    morning: "Доброе утро", day: "Добрый день", evening: "Добрый вечер", night: "Доброй ночи",
    spent_today: "Потрачено сегодня", wallet: "В кошельке и на картах", this_month: "Этот месяц",
    quick_ph: "например: обед 45к", expense: "Расход", income: "Доход", budget: "Бюджет", report: "Отчёт",
    recent: "Последние записи", see_all: "Все", no_entries: "Записей пока нет. Добавьте первую!",
    history: "История", search: "Поиск", entries_n: "записей", deleted: "Удалённые", back: "Назад",
    today: "Сегодня", yesterday: "Вчера", description: "Описание (необязательно)", save: "Сохранить", delete: "Удалить", edit_debt: "Изменить долг", edit: "Изменить", add_comment: "Добавить комментарий",
    restore: "Восстановить", saved: "Сохранено", removed: "Удалено", restored: "Восстановлено",
    spent_in: "Потрачено", income_label: "Доход", highlights: "Главное", biggest: "Самый крупный расход",
    forecast: "При таком темпе к концу месяца уйдёт ~{x}", tip: "Совет", running: "Нарастающий итог за месяц",
    this_month_l: "Этот месяц", forecast_l: "Прогноз", by_day: "По дням", this_day: "за день", no_spend: "трат нет", avg: "в среднем",
    categories: "Категории", exp_cats: "Категории расходов", inc_cats: "Категории доходов",
    settings: "Настройки", daily_report: "Ежедневный отчёт", weekly_report: "Еженедельный отчёт",
    reminders: "Напоминания", language: "Язык", money: "Деньги", budgets: "Бюджеты", accounts: "Счета и баланс",
    export: "Выгрузить в Excel/CSV", delete_data: "Удалить все данные",
    delete_confirm: "Навсегда удалятся все записи, карты, цели, долги, бюджеты, категории и PIN-код. Pro-подписка и язык сохранятся. Продолжить?", version: "Версия",
    acc_title: "Счета", select_all: "Все", selected_n: "Выбрано: {n}", delete_n_confirm: "Удалить записей: {n}? Их можно вернуть из раздела «Удалённые».", per_day_a: "≈ {a} в день", days_left: "{n} дн. до конца месяца", budget_hint: "Задайте лимит на месяц и следите, сколько ещё можно тратить", edit_limit: "Изменить лимит", total_short: "Общий", remove_limit: "Убрать лимит", card_color: "Цвет карты", tab_cards: "Карты", tab_goals: "Цели", tab_debts: "Долги",
    new_goal: "Новая цель накопления", goal_icon: "Иконка", goal_emoji_ph: "Введите любой эмодзи...", goal_name: "Название цели",
    goal_name_ph: "Например, новый iPhone, поездка в Дубай", goal_target: "Целевая сумма", goal_currency: "Валюта", goal_date: "Дата цели",
    goal_color: "Цвет карточки", goal_create: "Создать цель", goal_edit: "Изменить цель", goals_empty: "Целей пока нет. На что копите?",
    goal_add_money: "Пополнить", goal_take: "Снять", goal_saved_of: "{a} из {b}", goal_days_left: "Осталось {n} дн.", goal_overdue: "Срок прошёл",
    goal_per_month: "≈ {a} в месяц", goal_done: "Цель достигнута! 🎉", goal_delete_confirm: "Удалить цель? Отложенные деньги вернутся на карты.",
    from_card: "С какой карты", to_card: "На какую карту", amount: "Сумма", no_card: "Не учитывать карту",
    add_debt: "Добавить долг", i_owe: "Я должен", owed_me: "Должны мне", creditor: "Кредитор", debtor: "Должник", person_ph: "Имя",
    credit_to: "Зачислить на карту", debit_from: "Списать с карты", choose_acc: "Выберите счёт", add_interest: "Добавить комиссию / проценты",
    interest: "Сумма сверху", due_date: "Дата погашения (необязательно)", comment: "Комментарий (необязательно)", note_ph: "Заметка...",
    debts_empty: "Долгов нет. Отлично! 👌", debt_pay: "Внести платёж", debt_got: "Мне вернули", debt_close: "Закрыть долг",
    debt_delete_confirm: "Удалить долг? Изменения на картах тоже отменятся.", debt_left: "Осталось", debt_due: "до {d}",
    closed_debts: "Закрытые долги", total_with_interest: "С процентами", overview_goals: "Цели", overview_owe: "Я должен", overview_lent: "Должны мне",
    goal_more_than_saved: "Нельзя снять больше, чем накоплено",
    add_category: "Добавить категорию", rates: "Курсы валют", rates_src: "Источник: ЦБ Узбекистана (cbu.uz)", show_sums: "Показать суммы", hide_sums: "Скрыть суммы", account: "Счёт", subcat: "Подкатегория", subcats: "Подкатегории", add_sub: "Добавить", sub_name: "Название подкатегории", no_subs: "Подкатегорий пока нет", cash_group: "Наличные", cards_group: "Карты", tap_cat_hint: "Нажмите на категорию, чтобы настроить подкатегории", cat_name: "Название", emoji: "Эмодзи", limit_total: "Общий лимит на месяц",
    limit: "Лимит на месяц", left: "осталось", over: "перерасход", start_balance: "Начальный баланс",
    nothing_found: "Ничего не найдено", ai_fail: "AI не ответил, попробуйте ещё раз", not_found_amount: "Сумма не найдена",
    voice_hint: "Отправьте голосовое в чат бота — я посчитаю и запишу", reading: "Читаю чек…",
    added_n: "Добавлено записей: {n}", cash: "Наличные", card: "Карта", no_tip: "Пока мало данных для совета",
    all: "Все", currency: "сум", no_budgets: "Бюджеты не заданы", set_limit: "Задать лимит",
    f_category: "Категория", f_period: "Период", p_all: "Всё время", p_today: "Сегодня", p_yesterday: "Вчера",
    p_week: "Последние 7 дней", p_month: "Этот месяц", p_prev_month: "Прошлый месяц", p_custom: "Свой период", p_from: "С", p_to: "По",
    apply: "Применить", reset: "Сбросить",
    stats: "Статистика", since: "Ведёте учёт с", entries_total: "Записей", streak: "Дней подряд",
    report_time: "Время отчёта", theme: "Тема", th_auto: "Авто", th_light: "Светлая", th_dark: "Тёмная",
    def_currency: "Валюта по умолчанию", security: "Безопасность", pin: "PIN-код", pin_enter: "Введите PIN-код",
    pin_new: "Новый PIN-код (4 цифры)", pin_repeat: "Повторите PIN-код", pin_mismatch: "Коды не совпали",
    pin_wrong: "Неверный PIN-код", pin_forgot: "Забыли код? Отправьте боту /resetpin",
    pin_off_confirm: "Отключить PIN-код?", share: "Поделиться ботом", invited: "Приглашено",
    enter_amount: "Введите сумму", share_text: "Записываю расходы одним сообщением: текстом, голосом или фото чека. Попробуйте!", days: "дн.",
    export_xlsx: "Выгрузить в Excel", export_sending: "Готовлю файл…", export_sent: "✅ Файл Excel отправлен в чат с ботом",
    cards: "Карты", my_cards: "Мои карты", total_balance: "Общий баланс", all_time: "За всё время",
    main: "Основная", new_card: "Новая карта", add_card: "Новая карта", card_name: "Название",
    card_name_ph: "например: Uzum Bank", initial_balance: "Начальный баланс", currency_l: "Валюта",
    pro_pitch: "Голос, чеки и AI — без ограничений", pro_try: "Попробовать", pro_until: "Pro активен до {d}",
    pro_free_now: "Сейчас: бесплатный тариф", today_usage: "Использовано сегодня", voice_photo: "Голос и чеки",
    pro_r_ai: "AI-записи", pro_r_voice: "Голосовые", pro_r_photo: "Фото чеков", pro_r_basic: "Простые записи и отчёты",
    per_day: "{n} / день", shared_limit: "вместе с голосом", plan_month: "1 месяц", plan_year: "1 год", plan_m3: "3 месяца", plan_m6: "6 месяцев",
    pz_need: "Это возможность Pro", pz_title: "Получите больше с Pro", pz_sub: "AI, голос и чеки — без ограничений", pz_choose: "Выберите тариф", pz_best: "ВЫГОДНЕЕ ВСЕГО", pz_mo: "мес",
    pz_buy: "Купить за {p}", pz_offer: "Оплачивая, вы принимаете публичную оферту", legal_offer: "Публичная оферта",
    legal_privacy: "Политика конфиденциальности", legal_privacy_s: "Все данные хранятся конфиденциально", thanks: "Спасибо, что вы с нами!", close: "Закрыть", pz_f_adv: "ИИ-советник", pz_f_adv_s: "Разбор недели и ответы на вопросы о тратах",
    pz_f_rec: "Регулярные платежи", pz_f_rec_s: "Аренда, интернет, кредит — записываются сами и напоминают",
    advisor: "ИИ-советник", notif: "Уведомления", accent: "Цвет оформления", bg: "Фон", look: "Оформление", hint_title: "Можно прямо из чата с ботом", hint_goals: "Напишите боту сумму и название цели, например:", hint_debts: "Напишите боту, кому и сколько, например:", hint_voice: "Голосовым тоже работает", sup_title: "Чат поддержки", sup_sub: "Напишите нам — ответим здесь", sup_hint: "Обычно отвечаем в течение дня", sup_ph: "Опишите вопрос или проблему…", sup_hello: "Здравствуйте! 👋 Напишите, что случилось или что хотите предложить. Ответ придёт сюда и в чат с ботом.", sup_team: "👨‍💼 Жамшид · специалист", sup_sent: "✅ Отправлено", sup_fail: "Не удалось отправить, попробуйте позже", sup_off: "Поддержка пока не подключена", done: "Готово", acc_sample: "Продукты", acc_violet: "Фиолетовый", acc_pink: "Розовый", acc_blue: "Синий", acc_green: "Зелёный", acc_orange: "Оранжевый", acc_teal: "Бирюзовый", acc_graphite: "Графит", bg_none: "без фона", bg_aurora: "Сияние", bg_sunset: "Закат", bg_ocean: "Океан", bg_mint: "Мята", bg_lavender: "Лаванда", bg_doodle: "Узор", bg_peach: "Персик", bg_sky: "Небо", bg_sakura: "Сакура", bg_forest: "Лес", bg_candy: "Карамель", bg_night: "Ночь", bg_ornament: "Орнамент", bg_confetti: "Конфетти", bg_pro_note: "Ещё 11 фонов доступны в Pro", pz_f_bg: "Красивые фоны", pz_f_bg_s: "11 дополнительных фонов и узоров", notif_off: "Выключены", adv_card_s: "Спросите о своих тратах или получите разбор недели", adv_sub: "Спросите о своих тратах", adv_hello: "Привет! Я вижу ваши записи. Спросите что угодно о своих тратах 👇",
    adv_examples: "Сколько ушло на кафе в этом месяце?|Где я могу сэкономить?|Сравни этот месяц с прошлым|Мои самые большие траты?",
    adv_week_btn: "Разбор недели", adv_ph: "Напишите вопрос...", adv_pro_note: "ИИ-советник — возможность Pro", adv_fail: "Сейчас не получилось ответить, попробуйте позже",
    adv_limit: "Лимит вопросов на сегодня закончился", adv_week_empty: "За неделю записей нет",
    recurring: "Регулярные платежи", rec_hint: "Аренда, интернет, кредит, подписки или зарплата — запишутся сами в нужный день, а за день бот напомнит.",
    rec_empty: "Регулярных платежей пока нет", rec_add: "Добавить регулярный платёж", rec_edit: "Регулярный платёж", rec_pro: "Регулярные платежи — возможность Pro",
    rec_name: "Название", rec_name_ph: "Например: Аренда", rec_repeat: "Повтор", rec_monthly: "Каждый месяц", rec_weekly: "Каждую неделю", rec_day: "Число месяца",
    rec_wd: "День недели", rec_auto: "Записывать автоматически", rec_auto_s: "Если выключить — бот пришлёт напоминание с кнопкой", rec_remind: "Напоминать за день",
    rec_active: "Активен", rec_del_confirm: "Удалить регулярный платёж?", rec_every_md: "каждое {d} число", rec_every_wd: "каждую неделю: {d}",
    rec_next: "следующий", rec_manual_s: "по кнопке", rec_month_total: "Всего в месяц: {x}", pz_trial: "Попробовать {n} дней бесплатно", pz_extend: "Продлить за {p}", pz_once: "Разовая оплата. Автоматического продления нет.",
    pz_f_ai: "AI-записи без ограничений", pz_free_n: "Бесплатно: {n} в день", pz_f_voice: "Голосовые без ограничений",
    pz_f_photo: "Фото чеков без ограничений", pz_f_photo_s: "Бесплатно: общий лимит с голосом", pz_f_excel: "Выгрузка в Excel",
    pz_f_excel_s: "Все записи в таблицу", pz_f_support: "Поддержка проекта", pz_f_support_s: "Бесплатная часть остаётся открытой для всех",
    per_month_eq: "{n} в месяц", buy: "Купить", extend: "Продлить", free_pro: "Pro бесплатно",
    invite_friend: "Пригласите друга", ref_rule: "Когда он сделает {n} записи — вам +{d} дней Pro", ref_got: "бонусов получено",
    pro_note: "💜 С Pro вы поддерживаете развитие Pulim Hisobot. Бесплатная часть остаётся открытой для всех.",
    pro_on: "Pro включён 🎉", limit_media: "Лимит голоса/чеков на сегодня закончился", ai_limit_short: "AI-лимит закончился",
    payment: "Оплата", pay_now: "Оплатить", cl_1: "Нажмите «Оплатить» и оплатите через Click, Payme или картой.",
    pro_forever: "Основатель — Pro навсегда", pay_soon: "Оплата скоро будет подключена", pay_opened: "Открыта страница оплаты. После оплаты бот пришлёт подтверждение",
    pay_unavailable: "Страница оплаты сейчас недоступна, попробуйте позже", pay_by_card: "Оплата картой", plan: "Тариф", amount: "Сумма", card_number: "Номер карты", copied: "Скопировано",
    cp_1: "Переведите сумму на эту карту.", cp_2: "В чат с ботом пришло сообщение с реквизитами — ответьте на него скриншотом чека.",
    cp_3: "После проверки Pro включится, бот сообщит.", go_chat: "Перейти в чат с ботом",
    bank: "Банк", choose_bank: "Выберите банк", search_bank: "Поиск банка", other_bank: "Другой банк",
    pay_system: "Платёжная система",
    make_main: "Сделать основной", add: "Добавить", delete_card: "Удалить карту",
    delete_card_confirm: "Карта будет удалена, её записи перейдут на основной счёт. Продолжить?", edit_card: "Карта",
  },
};
const MONTHS = {
  uz: ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun", "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"],
  ru: ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"],
};
const MONTHS_GEN = {
  uz: ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
  ru: ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
};

const S = { lang: "uz", me: null, tab: "home", cats: {}, accs: {}, reportMonth: null, reportKind: "expense", historyDeleted: false };
const $ = (sel, root = document) => root.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const L = (k, vars) => { let s = I18N[S.lang][k] ?? I18N.uz[k] ?? k; for (const [a, b] of Object.entries(vars || {})) s = s.replace(`{${a}}`, b); return s; };
const fmt = (n) => Math.round(n).toLocaleString("ru-RU").replace(/[,\u202f\u00a0]/g, "\u00a0");  // a full-width gap between thousands
const short = (n) => { const a = Math.abs(n); return a >= 1e6 ? +(n / 1e6).toFixed(1) + (S.lang === "ru" ? " млн" : " mln") : a >= 1e3 ? Math.round(n / 1e3) + (S.lang === "ru" ? "к" : "k") : String(n); };
const haptic = (t = "light") => tg?.HapticFeedback?.impactOccurred?.(t);

function toast(msg) {
  const el = $("#toast"); el.textContent = msg; el.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove("show"), 2600);
}

async function api(path, opts = {}) {
  const headers = { "X-Telegram-Init-Data": INIT, "X-App-Token": INIT ? "" : LINK_TOKEN,
    "X-Pin-Token": sessionStorage.getItem("ph_pin") || "", ...(opts.headers || {}) };
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const r = await fetch(path, { ...opts, headers });
  if (r.status === 423 && !path.startsWith("/api/me")) { sessionStorage.removeItem("ph_pin"); boot(); throw new Error("423"); }
  if (!r.ok) {
    let detail = ""; try { detail = (await r.json()).detail || ""; } catch (e) {}
    if (r.status === 402 && detail === "pro") { toast(L("pz_need")); setTimeout(openPro, 50); }
    throw new Error(r.status + (detail ? " " + detail : ""));
  }
  return r.json();
}

function confirmDialog(text) {
  return new Promise((res) => tg?.showConfirm ? tg.showConfirm(text, res) : res(window.confirm(text)));
}

const localISO = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
/* ---------- Own date picker: <input type="date"> does not open on Telegram Desktop ---------- */
const DPH = () => (S.lang === "ru" ? "дд.мм.гггг" : "kk.oo.yyyy");
function dateField(id, value, o = {}) {
  return `<input type="hidden" id="${id}" value="${value || ""}" ${o.keep ? "data-keep" : ""}>
    <button type="button" class="field date-btn" data-for="${id}" data-min="${o.min || ""}" data-max="${o.max || ""}" data-clear="${o.clear ? 1 : ""}">
      <span>${value ? value.split("-").reverse().join(".") : `<i class="muted">${DPH()}</i>`}</span><b>📅</b></button>`;
}
function refreshDateBtns(root) {
  root.querySelectorAll(".date-btn").forEach((b) => {
    const v = root.querySelector("#" + b.dataset.for)?.value;
    b.querySelector("span").innerHTML = v ? v.split("-").reverse().join(".") : `<i class="muted">${DPH()}</i>`;
  });
}
document.addEventListener("click", (e) => {
  const b = e.target.closest(".date-btn"); if (!b) return;
  const inp = document.getElementById(b.dataset.for); if (!inp) return;
  pickDate(inp.value, { min: b.dataset.min, max: b.dataset.max, clear: !!b.dataset.clear }, (v) => {
    inp.value = v; inp.dispatchEvent(new Event("change", { bubbles: true }));
    b.querySelector("span").innerHTML = v ? v.split("-").reverse().join(".") : `<i class="muted">${DPH()}</i>`;
  });
});
function pickDate(value, o, onPick) {
  const today = localISO(new Date());
  let view = new Date(((value || (o.max && o.max < today ? o.max : today))) + "T00:00:00"); view.setDate(1);
  const wd = S.lang === "ru" ? ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"] : ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"];
  const mn = S.lang === "ru" ? ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
    : ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun", "Iyul", "Avgust", "Sentyabr", "Oktyabr", "Noyabr", "Dekabr"];
  const ok = (iso) => (!o.min || iso >= o.min) && (!o.max || iso <= o.max);
  const ov = document.createElement("div"); ov.id = "dp"; document.body.appendChild(ov);
  const close = () => ov.remove();
  const yest = localISO(new Date(Date.now() - 864e5));
  const draw = () => {
    const y = view.getFullYear(), m = view.getMonth();
    const first = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate();
    let cells = ""; for (let i = 0; i < first; i++) cells += "<span></span>";
    for (let d = 1; d <= days; d++) {
      const iso = `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      cells += `<button data-d="${iso}" class="${iso === value ? "on" : ""} ${iso === today ? "today" : ""}" ${ok(iso) ? "" : "disabled"}>${d}</button>`;
    }
    ov.innerHTML = `<div class="dp-box"><div class="dp-head"><button data-nav="-1">‹</button><b>${mn[m]} ${y}</b><button data-nav="1">›</button></div>
      <div class="dp-grid dp-wd">${wd.map((w) => `<span>${w}</span>`).join("")}</div><div class="dp-grid">${cells}</div>
      <div class="dp-foot">${ok(today) ? `<button data-d="${today}">${L("today")}</button>` : ""}${ok(yest) && (!o.min) ? `<button data-d="${yest}">${L("yesterday")}</button>` : ""}
        ${o.clear ? `<button data-d="">${S.lang === "ru" ? "Очистить" : "Tozalash"}</button>` : ""}<button data-x>✕</button></div></div>`;
  };
  ov.onclick = (e) => {
    if (e.target === ov || e.target.closest("[data-x]")) return close();
    const n = e.target.closest("[data-nav]"); if (n) { view.setMonth(view.getMonth() + +n.dataset.nav); haptic(); return draw(); }
    const d = e.target.closest("[data-d]"); if (d && !d.disabled) { haptic(); close(); onPick(d.dataset.d); }
  };
  draw();
}
function dayLabel(iso) {
  const today = new Date(); const y = new Date(); y.setDate(y.getDate() - 1);
  if (iso === localISO(today)) return L("today");
  if (iso === localISO(y)) return L("yesterday");
  const [yy, mm, dd] = iso.split("-").map(Number);
  return `${dd}-${MONTHS_GEN[S.lang][mm - 1]}` + (yy !== today.getFullYear() ? ` ${yy}` : "");
}

function subOf(id) { return id ? S.subs?.[id] : null; }
function subsOf(catId) { return (S.me.subcategories || []).filter((x) => x.category_id === catId); }
function catLabel(c, subId) { const sb = subOf(subId); return sb ? `${c.name} › ${sb.name}` : c.name; }
// Default account first, then cash, then cards grouped by bank and name.
function sortAccounts(list) {
  const rank = (a) => (a.is_default ? 0 : a.kind === "cash" ? 1 : bankOf(a) ? 2 : 3);  // cards with a known bank before the rest
  const bankName = (a) => (a.kind === "cash" ? "" : (bankOf(a)?.name || ""));
  return [...list].sort((a, b) => rank(a) - rank(b) || bankName(a).localeCompare(bankName(b)) || (a.name || "").localeCompare(b.name || "") || a.id - b.id);
}
function accChip(a, on) {
  const c = cardColor(a);
  return `<button class="chip acc ${on ? "on" : ""}" data-a="${a.id}"><i class="mini" style="background:${c}">${a.kind === "cash" ? "💵" : ""}</i>${esc(a.name)}${a.currency && a.currency !== "UZS" ? ` <small>${a.currency}</small>` : ""}</button>`;
}
const MASK = "• • • •";
function hidden() { return localStorage.getItem("hideSums") === "1"; }
function hm(text) { return hidden() ? MASK : text; }  // amount or a mask when the eye is closed
const EYE_OPEN = '<svg viewBox="0 0 24 24"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_OFF = '<svg viewBox="0 0 24 24"><path d="M3 3l18 18M10.6 5.1A10.8 10.8 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.1M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a10 10 0 0 0 5.4-1.6M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
function catOf(id) { return S.cats[id] || { name: "—", icon: "📦", color: "#64748B" }; }
// Shared budget: a small initial on records written by another family member.
const FAM_COLORS = ["#7C3AED", "#EC4899", "#0EA5E9", "#16A34A", "#F59E0B", "#EF4444"];
const famPeople = () => (S.me?.family && S.me.family.role !== "none" ? S.me.family.people || [] : []);
function famWho(authorId) {
  const f = S.me?.family; if (!f || f.role === "none" || (f.people || []).length < 2) return "";
  const id = authorId || f.owner_id; const p = f.people.find((x) => x.id === id); if (!p) return "";
  const i = f.people.indexOf(p);
  return `<span class="who" style="background:${FAM_COLORS[i % FAM_COLORS.length]}" title="${esc(p.name)}">${esc((p.name || "?").slice(0, 1).toUpperCase())}</span>`;
}
function whoBlock(r) {
  const ru = S.lang === "ru", key = S.reportKind === "income" ? "income" : "expense";
  const ppl = famPeople(), total = r.by_author.reduce((a, x) => a + x[key], 0);
  const rows = ppl.map((p, i) => ({ p, i, v: (r.by_author.find((x) => x.id === p.id) || {})[key] || 0 })).sort((a, b) => b.v - a.v);
  return `<div class="section-title">${ru ? (key === "expense" ? "Кто сколько потратил" : "Кто сколько заработал") : (key === "expense" ? "Kim qancha sarfladi" : "Kim qancha topdi")}</div>
    <div class="card">${rows.map(({ p, i, v }) => `<div class="row link" data-who-go="${p.id}"><div class="ico fam-ava" style="background:${FAM_COLORS[i % FAM_COLORS.length]}22;color:${FAM_COLORS[i % FAM_COLORS.length]}">${esc((p.name || "?").slice(0, 1).toUpperCase())}</div><div class="grow">
      <div style="display:flex;justify-content:space-between"><span class="title">${esc(p.name)}${p.me ? ` <span class="muted">(${ru ? "вы" : "siz"})</span>` : ""}</span><b>${fmt(v)}</b></div>
      <div class="bar"><i style="width:${total ? v * 100 / total : 0}%;background:${FAM_COLORS[i % FAM_COLORS.length]}"></i></div>
      <div class="sub">${total ? Math.round(v * 100 / total) : 0}%</div></div></div>`).join("")}</div>`;
}
function openVideo(lang) {
  lang = lang || (S.lang === "ru" ? "ru" : "uz");
  const ru = S.lang === "ru";
  openSheet(`<div class="sheet-title">🎬 ${ru ? "Видео-инструкция" : "Video-qo'llanma"}</div>
    <div class="seg" id="vid-lang" style="margin-bottom:10px"><button data-l="uz" class="${lang === "uz" ? "on" : ""}">O'zbekcha</button><button data-l="ru" class="${lang === "ru" ? "on" : ""}">Русский</button></div>
    <video class="tut-video" src="/static/tutorial_${lang}.mp4?v=3" controls playsinline preload="metadata"></video>
    <div class="muted" style="font-size:12.5px;margin:8px 2px 0">${ru ? "Звук включается кнопкой на видео." : "Ovozni videodagi tugma bilan yoqing."}</div>`, (root) => {
    root.querySelector("video").play?.().catch(() => {});
    root.querySelector("#vid-lang").onclick = (e) => {
      const b = e.target.closest("[data-l]"); if (!b || b.dataset.l === lang) return;
      haptic(); root.querySelector("video").pause(); openVideo(b.dataset.l);
    };
  });
}

function famSub() {
  const f = S.me?.family, ru = S.lang === "ru";
  if (!f || f.role === "none") return ru ? "Ведите бюджет вместе с семьёй" : "Budjetni oila bilan birga yuriting";
  const others = f.people.filter((p) => !p.me).map((p) => p.name);
  if (!others.length) return ru ? "Включён · пригласите участников" : "Yoqilgan · a'zolarni taklif qiling";
  return (ru ? "Вы и " : "Siz va ") + others.join(", ");
}
async function openFamily() {
  const ru = S.lang === "ru", u = S.me.user;
  let f = await api("/api/family");
  const draw = (root) => {
    const people = (f.people || []).map((p) => `<div class="row"><div class="ico fam-ava" style="background:var(--primary-soft)">${esc((p.name || "?").slice(0, 1).toUpperCase())}</div>
      <div class="grow">${esc(p.name)}${p.me ? ` <span class="muted">(${ru ? "вы" : "siz"})</span>` : ""}<div class="sub">${p.owner ? (ru ? "Владелец бюджета" : "Budjet egasi") : (ru ? "Участник" : "A'zo")}${p.username ? " · @" + esc(p.username) : ""}</div></div>
      ${f.role === "owner" && !p.owner ? `<button class="neg fam-rm" data-rm="${p.id}" aria-label="remove">✕</button>` : ""}</div>`).join("");
    let body;
    if (f.role === "none") {
      body = `<div class="fam-hero">👨‍👩‍👧</div>
        <div class="fam-text">${ru ? "Общий бюджет — это одни траты, карты, цели и долги на всю семью. Каждый пишет со своего Telegram, а в Отчёте видно общую картину и кто что записал."
          : "Umumiy budjet — butun oila uchun bitta xarajatlar, kartalar, maqsadlar va qarzlar. Har kim o'z Telegramidan yozadi, Hisobotda umumiy holat va kim nima yozgani ko'rinadi."}</div>
        <ul class="gd-tips"><li>${ru ? `До ${f.max} участников по ссылке-приглашению` : `Taklif havolasi orqali ${f.max} tagacha a'zo`}</li>
        <li>${ru ? "У участников тоже работает Pro, пока он есть у вас" : "Sizda Pro bo'lsa, a'zolarda ham ishlaydi"}</li>
        <li>${ru ? "Личные записи участника не пропадают: вернутся, если он выйдет" : "A'zoning shaxsiy yozuvlari yo'qolmaydi: chiqsa, qaytadi"}</li></ul>
        <button class="btn" id="fam-create">${ru ? "Создать общий бюджет" : "Umumiy budjet yaratish"}${u.pro ? "" : ` <span class="xl-pro">PRO</span>`}</button>`;
    } else if (f.role === "owner") {
      body = `<div class="section-title">${ru ? "Участники" : "A'zolar"} · ${f.people.length}/${f.max + 1}</div><div class="card">${people}</div>
        <div class="section-title">${ru ? "Пригласить" : "Taklif qilish"}</div>
        <div class="fam-link"><code>${esc(f.link || "")}</code></div>
        <div class="fam-btns"><button class="btn" id="fam-share">📨 ${ru ? "Отправить приглашение" : "Taklif yuborish"}</button>
          <button class="btn ghost" id="fam-copy">${ru ? "Скопировать" : "Nusxalash"}</button></div>
        <div class="muted" style="font-size:12px;margin:8px 2px 0">${ru ? "Человек открывает ссылку, бот спрашивает подтверждение — и он в бюджете." : "Odam havolani ochadi, bot tasdiq so'raydi — va u budjetda."}</div>
        <button class="danger-link" id="fam-relink">🔄 ${ru ? "Сделать новую ссылку (старая перестанет работать)" : "Yangi havola (eskisi ishlamay qoladi)"}</button>
        <button class="danger-link" id="fam-stop">⛔ ${ru ? "Выключить общий бюджет" : "Umumiy budjetni o'chirish"}</button>`;
    } else {
      const owner = f.people.find((p) => p.owner);
      body = `<div class="fam-text">${ru ? `Вы в общем бюджете <b>${esc(owner?.name || "")}</b>. Всё, что вы записываете, попадает в общий бюджет.` : `Siz <b>${esc(owner?.name || "")}</b>ning umumiy budjetidasiz. Yozgan hamma narsangiz umumiy budjetga tushadi.`}</div>
        <div class="section-title">${ru ? "Участники" : "A'zolar"}</div><div class="card">${people}</div>
        <button class="danger-link" id="fam-leave">🚪 ${ru ? "Выйти из общего бюджета" : "Umumiy budjetdan chiqish"}</button>`;
    }
    const rules = (ru ? ["Траты, доходы, карты, цели, долги, бюджеты и регулярные платежи общие: их видят и меняют все участники.", "Каждый пишет со своего Telegram: текстом, голосом или фото чека. Записи сразу попадают в общий бюджет.", "У каждой записи стоит буква автора, так видно, кто что записал.", "В Истории можно выбрать «Кто» и посмотреть записи одного человека, а в Отчёте видно, кто сколько потратил.", "Карту можно отметить «🔒 Только моя карта» в её настройках. Тогда её баланс и траты по ней видите только вы. Снять отметку может только хозяин карты.", "Язык, PIN-код, отпечаток, уведомления и оформление у каждого свои.", "Создать общий бюджет можно с Pro. Pro владельца работает у всех участников.", "В бюджете может быть до {max} участников, кроме владельца. Пригласить можно по ссылке, а ссылку можно заменить на новую, тогда старая перестанет работать.", "Владелец может убрать любого участника или выключить общий бюджет. Участник может выйти сам.", "Личные записи участника, сделанные до вступления, не пропадают: после выхода он снова их видит.", "Если участник выходит или его убирают, его личные карты становятся обычными и остаются в общем бюджете. Записи, которые он сделал в общем бюджете, тоже остаются там."] : ["Xarajatlar, daromadlar, kartalar, maqsadlar, qarzlar, budjetlar va doimiy to'lovlar umumiy: ularni barcha a'zolar ko'radi va o'zgartira oladi.", "Har kim o'z Telegramidan yozadi: matn, ovoz yoki chek surati bilan. Yozuvlar darhol umumiy budjetga tushadi.", "Har bir yozuvda muallifning harfi bor, kim nima yozgani ko'rinadi.", "Tarixda «Kim» orqali bitta odamning yozuvlarini ko'rish mumkin, Hisobotda esa kim qancha sarflagani ko'rinadi.", "Karta sozlamalarida «🔒 Faqat mening kartam»ni yoqish mumkin. Shunda uning balansi va xarajatlarini faqat siz ko'rasiz. Belgini faqat karta egasi olib tashlay oladi.", "Til, PIN-kod, barmoq izi, bildirishnomalar va ko'rinish har kimda o'ziniki.", "Umumiy budjetni Pro bilan yaratish mumkin. Egasining Pro'si barcha a'zolarda ishlaydi.", "Budjetda egasidan tashqari {max} tagacha a'zo bo'lishi mumkin. Havola orqali taklif qilinadi, havolani yangisiga almashtirsangiz, eskisi ishlamay qoladi.", "Egasi istalgan a'zoni chiqarishi yoki umumiy budjetni o'chirishi mumkin. A'zo o'zi chiqishi mumkin.", "A'zoning qo'shilishdan oldingi shaxsiy yozuvlari yo'qolmaydi: chiqqandan keyin ular yana ko'rinadi.", "A'zo chiqsa yoki chiqarilsa, uning shaxsiy kartalari oddiy kartaga aylanadi va umumiy budjetda qoladi. U umumiy budjetda qilgan yozuvlar ham o'sha yerda qoladi."]).map((x) => x.replace("{max}", f.max));
    const rulesHtml = `<details class="fam-rules"><summary>📋 ${ru ? "Как это работает" : "Qanday ishlaydi"}</summary><ol>${rules.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></details>`;
    { const k = body.indexOf('<button class="danger-link"'); body = k >= 0 ? body.slice(0, k) + rulesHtml + body.slice(k) : body + rulesHtml; }
    root.innerHTML = `<div class="sheet-title">👨‍👩‍👧 ${ru ? "Общий бюджет" : "Umumiy budjet"}</div>${body}`;
    const on = (id, fn) => { const el = root.querySelector(id); if (el) el.onclick = fn; };
    const after = async (nf) => { f = nf; S.me = null; await reloadMe(); draw(root); if (S.tab === "profile") renderProfile(); };
    on("#fam-create", async () => {
      haptic(); if (!u.pro) { openPro(); return; }
      try { await after(await api("/api/family/create", { method: "POST" })); } catch (e) { toast(e.message); }
    });
    on("#fam-share", () => {
      const text = ru ? "Присоединяйся к нашему общему бюджету в Pulim Hisobot 👨‍👩‍👧" : "Pulim Hisobot'dagi umumiy budjetimizga qo'shiling 👨‍👩‍👧";
      const url = `https://t.me/share/url?url=${encodeURIComponent(f.link)}&text=${encodeURIComponent(text)}`;
      tg?.openTelegramLink ? tg.openTelegramLink(url) : window.open(url, "_blank");
    });
    on("#fam-copy", async () => { try { await navigator.clipboard.writeText(f.link); } catch (e) {} toast(ru ? "Ссылка скопирована" : "Havola nusxalandi"); });
    on("#fam-relink", async () => { if (await confirmDialog(ru ? "Старая ссылка перестанет работать. Участники останутся." : "Eski havola ishlamay qoladi. A'zolar qoladi.")) after(await api("/api/family/link", { method: "POST" })); });
    on("#fam-stop", async () => {
      if (!(await confirmDialog(ru ? "Выключить общий бюджет? Участники вернутся к своим личным записям, общие записи останутся у вас." : "Umumiy budjet o'chirilsinmi? A'zolar shaxsiy yozuvlariga qaytadi, umumiy yozuvlar sizda qoladi."))) return;
      await after(await api("/api/family/stop", { method: "POST" }));
    });
    on("#fam-leave", async () => {
      if (!(await confirmDialog(ru ? "Выйти из общего бюджета? Вы снова увидите свои личные записи." : "Umumiy budjetdan chiqasizmi? Shaxsiy yozuvlaringiz yana ko'rinadi."))) return;
      await api("/api/family/leave", { method: "POST" }); closeSheet(); S.tab = "home"; await boot();
    });
    root.querySelectorAll("[data-rm]").forEach((b) => b.onclick = async () => {
      const p = f.people.find((x) => String(x.id) === b.dataset.rm);
      if (!(await confirmDialog((ru ? "Убрать из общего бюджета: " : "Umumiy budjetdan chiqarish: ") + (p?.name || "") + "?"))) return;
      await after(await api(`/api/family/member/${b.dataset.rm}`, { method: "DELETE" }));
    });
  };
  openSheet("", draw);
}

function entryRow(e) {
  const c = catOf(e.category_id); const acc = S.accs[e.account_id];
  const src = e.source === "photo" ? " 🧾" : e.source === "voice" ? " 🎙" : "";
  const orig = e.orig_currency && e.orig_amount ? `${+e.orig_amount.toFixed(2)} ${e.orig_currency}` : "";
  const sbn = subOf(e.subcategory_id)?.name;
  const sub = [e.description && e.description.toLowerCase() !== (sbn || "").toLowerCase() ? e.description : "", orig, acc?.name, e.time].filter(Boolean).join(" · ");
  const who = famWho(e.author_id);
  return `<div class="row link" data-entry="${e.id}">
    <div class="ico" style="background:${c.color}22">${c.icon}${who}</div>
    <div class="grow"><div class="title">${esc(catLabel(c, e.subcategory_id))}<span class="badge">${src}</span></div><div class="sub">${esc(sub)}</div></div>
    <div class="amt ${e.kind === "income" ? "pos" : ""}">${hidden() ? MASK : `${e.kind === "income" ? "+" : "−"}${fmt(e.amount)}`}</div></div>`;
}
// Long press (or right click) on a record starts selection; then taps add/remove records; the bar at the bottom deletes them.
const SEL = { on: false, ids: new Set(), root: null };
function bindEntryRows(root, list) {
  root.querySelectorAll("[data-entry]").forEach((el) => {
    let timer = null, long = false, y0 = 0;
    const cancel = () => clearTimeout(timer);
    el.addEventListener("pointerdown", (e) => {
      long = false; y0 = e.clientY; cancel();
      timer = setTimeout(() => { long = true; haptic("medium"); if (!SEL.on) startSelect(root); toggleSel(el); }, 450);
    });
    el.addEventListener("pointermove", (e) => { if (Math.abs(e.clientY - y0) > 8) cancel(); });
    ["pointerup", "pointerleave", "pointercancel"].forEach((ev) => el.addEventListener(ev, cancel));
    el.addEventListener("contextmenu", (e) => { e.preventDefault(); cancel(); if (long) return; long = true; if (!SEL.on) startSelect(root); toggleSel(el); });
    el.onclick = () => {
      if (long) { long = false; return; }
      if (SEL.on) toggleSel(el); else openEntrySheet(list.find((x) => x.id == el.dataset.entry));
    };
  });
}
function startSelect(root) {
  SEL.on = true; SEL.ids.clear(); SEL.root = root; document.body.classList.add("selecting");
  let bar = $("#selbar");
  if (!bar) { bar = document.createElement("div"); bar.id = "selbar"; document.body.appendChild(bar); }
  bar.innerHTML = `<button id="sel-x" aria-label="cancel">✕</button><span id="sel-n"></span><button id="sel-all">${L("select_all")}</button>
    <button id="sel-do" class="${S.historyDeleted ? "restore" : "del"}">${S.historyDeleted ? "↩ " + L("restore") : "🗑 " + L("delete")}</button>`;
  $("#sel-x").onclick = exitSelect;
  $("#sel-all").onclick = () => {
    const rows = [...SEL.root.querySelectorAll("[data-entry]")];
    const all = rows.every((r) => SEL.ids.has(+r.dataset.entry));
    rows.forEach((r) => { const id = +r.dataset.entry; if (all) SEL.ids.delete(id); else SEL.ids.add(id); r.classList.toggle("sel", !all); });
    haptic(); selCount();
  };
  $("#sel-do").onclick = async () => {
    const ids = [...SEL.ids]; if (!ids.length) return;
    const restore = !!S.historyDeleted;
    if (!restore && !(await confirmDialog(L("delete_n_confirm", { n: ids.length })))) return;
    try {
      const r = await api("/api/entries/bulk-delete", { method: "POST", json: { ids, restore } });
      tg?.HapticFeedback?.notificationOccurred?.("success");
      toast((restore ? L("restored") : L("removed")) + ` · ${r.count}`);
    } catch (e) { toast("Error"); }
    exitSelect(); render();
  };
  selCount();
}
function toggleSel(el) {
  const id = +el.dataset.entry;
  if (SEL.ids.has(id)) SEL.ids.delete(id); else SEL.ids.add(id);
  el.classList.toggle("sel", SEL.ids.has(id)); haptic(); selCount();
  if (!SEL.ids.size) exitSelect();
}
function selCount() { const n = $("#sel-n"); if (n) n.textContent = L("selected_n", { n: SEL.ids.size }); }
function exitSelect() {
  SEL.on = false; SEL.ids.clear(); document.body.classList.remove("selecting");
  document.querySelectorAll("[data-entry].sel").forEach((r) => r.classList.remove("sel"));
  $("#selbar")?.remove();
}

/* ---------------- Home ---------------- */
// Support chat button on Home: a red badge with the number of new answers, refreshed while Home is open.
const SUP_ICO = `<svg viewBox="0 0 24 24"><path d="M4 12a8 8 0 0 1 16 0v4a2 2 0 0 1-2 2h-1v-6h3M4 12v4a2 2 0 0 0 2 2h1v-6H4"/><path d="M18 18c0 1.7-2 3-5 3h-1"/></svg>`;
function supBtn(n) {
  return `<button class="icon-btn sup-btn${n ? " has" : ""}" id="sup-btn" aria-label="support">${SUP_ICO}<span class="sup-badge" id="sup-badge"${n ? "" : " hidden"}>${n > 9 ? "9+" : n || ""}</span></button>`;
}
let SUP_POLL = null, SUP_LAST = 0, DATA_VER = null, WIN_GONE = false;
const WIN_ID = Math.random().toString(36).slice(2, 12) + Date.now().toString(36);
function claimWindow() { return api("/api/window", { method: "POST", json: { sid: WIN_ID } }).catch(() => {}); }
function windowTaken() {
  if (WIN_GONE) return; WIN_GONE = true; clearInterval(SUP_POLL); clearInterval(SUP_TIMER);
  const ru = S.lang === "ru";
  const el = document.createElement("div"); el.id = "win-taken";
  el.innerHTML = `<div class="wt-box"><div class="wt-ico">🪟</div><b>${ru ? "Приложение открыто в другом окне" : "Ilova boshqa oynada ochilgan"}</b>
    <p>${ru ? "Это окно закроется, чтобы данные не путались." : "Ma'lumotlar aralashmasligi uchun bu oyna yopiladi."}</p>
    <button class="btn" id="wt-here">${ru ? "Открыть здесь" : "Shu yerda ochish"}</button></div>`;
  document.body.appendChild(el);
  const t = setTimeout(() => tg?.close?.(), 2500);
  $("#wt-here").onclick = async () => { clearTimeout(t); await claimWindow(); location.reload(); };
}
function setSupBadge(n) {
  const grew = n > SUP_LAST; SUP_LAST = n;
  const b = document.getElementById("sup-badge");
  if (grew) {
    tg?.HapticFeedback?.notificationOccurred?.("success");
    if (!supChatOpen()) showNotice(S.lang === "ru" ? "💬 Новый ответ от поддержки — открыть" : "💬 Qo'llab-quvvatlashdan yangi javob — ochish", () => { setSupBadge(0); openSupport(); });
  }
  if (!b) return;
  if (grew) { b.parentElement.classList.remove("ring"); void b.offsetWidth; b.parentElement.classList.add("ring"); }
  b.hidden = !n; b.textContent = n > 9 ? "9+" : n || ""; b.parentElement.classList.toggle("has", !!n);
}
function showNotice(text, onTap) {
  let el = document.getElementById("notice");
  if (!el) { el = document.createElement("div"); el.id = "notice"; document.body.appendChild(el); }
  el.textContent = text; el.onclick = () => { el.classList.remove("show"); haptic(); onTap?.(); };
  el.classList.add("show"); clearTimeout(showNotice.t); showNotice.t = setTimeout(() => el.classList.remove("show"), 8000);
}
// the sheet keeps its content after closing, so "open" = the sheet is shown AND it holds the support chat
const supChatOpen = () => document.body.classList.contains("sheet-open") && !!document.getElementById("sup-log");
let POLL_BUSY = false, POLL_AT = 0, PING_OK = 0, PING_ERR = "";
const BUILD = (document.querySelector('script[src*="/static/app.js"]')?.src.match(/v=(\d+)/) || [])[1] || "?";
function pingInfo() {  // shown small in the Profile footer: which build is loaded and whether live checks work
  const ago = PING_OK ? Math.round((Date.now() - PING_OK) / 1000) + "s" : "—";
  return `b${BUILD} · ⟳ ${PING_ERR ? "⚠️ " + esc(PING_ERR) : ago}`;
}
async function pollUpdates() {
  if (WIN_GONE || POLL_BUSY) return;
  // a covered or background window still checks, just less often: the badge is ready when you look
  if (document.hidden && !document.hasFocus() && Date.now() - POLL_AT < 30000) return;
  POLL_BUSY = true; POLL_AT = Date.now();
  try {
    const r = await api("/api/ping"); PING_OK = Date.now(); PING_ERR = "";
    if (r.win && r.win !== WIN_ID) { windowTaken(); return; }
    if (supChatOpen()) { SUP_LAST = 0; const bd = document.getElementById("sup-badge"); if (bd) { bd.hidden = true; bd.parentElement.classList.remove("has"); } }
    else setSupBadge(r.unread);
    if (DATA_VER === null || r.ver === DATA_VER) { DATA_VER = r.ver; return; }
    if (!["home", "history", "report", "cards"].includes(S.tab)) { DATA_VER = r.ver; return; }  // those screens load fresh when opened
    // busy (an open window, typing, selecting): keep the old version so the refresh happens on the next check
    if (document.body.classList.contains("sheet-open") || document.activeElement?.matches?.("input,textarea") || SEL.on) return;
    DATA_VER = r.ver; render();
  } catch (e) { PING_ERR = String(e.message || e).slice(0, 40); }
  finally { POLL_BUSY = false; const pi = document.getElementById("ping-info"); if (pi) pi.innerHTML = pingInfo(); }
}
function startSupPoll() {
  clearInterval(SUP_POLL);
  if (DATA_VER === null) api("/api/ping").then((r) => { if (DATA_VER === null) DATA_VER = r.ver; }).catch(() => {});
  SUP_POLL = setInterval(pollUpdates, 8000);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) pollUpdates(); });
window.addEventListener("focus", () => pollUpdates());
tg?.onEvent?.("activated", () => pollUpdates());
function streakChip(st) {
  if (!st || st.days < 2) return "";
  const ru = S.lang === "ru";
  const tip = st.today ? (ru ? `Серия ${st.days} дн. подряд` : `Ketma-ket ${st.days} kun`) : (ru ? "Запишите что-нибудь сегодня, чтобы не прервать серию" : "Seriyani uzmaslik uchun bugun yozing");
  return `<button class="streak${st.today ? "" : " dim"}" id="streak" title="${esc(tip)}">🔥 ${st.days}</button>`;
}
// ---------- first-visit tour: a short tip next to each main button (new users only, once) ----------
const TOUR = {
  ru: [["#hero-track", "💰 Баланс", "Здесь видно, сколько потрачено сегодня и сколько денег осталось. Листайте вбок, чтобы увидеть каждую карту."],
       ["#quick", "✍️ Быстрая запись", "Напишите трату своими словами, например «обед 45к». 📷 слева распознает чек, 🎤 справа запишет голосом."],
       ["#fab", "➕ Добавить вручную", "Открывает форму: сумма, категория, карта и дата."],
       [".actions", "🎯 Цели, долги, бюджет, карты", "Копите на цель, следите за долгами, ставьте лимиты на месяц и добавляйте свои карты."],
       ["#adv-card", "🧠 ИИ-советник", "Задайте вопрос о своих деньгах, и советник ответит по вашим записям."],
       ["#sup-btn", "🎧 Поддержка", "Если что-то непонятно, напишите сюда. Ответим в этом же чате."],
       ["#tabbar", "📋 Разделы", "История всех записей, отчёт с графиками и профиль с настройками."]],
  uz: [["#hero-track", "💰 Balans", "Bugun qancha sarflaganingiz va qancha pul qolgani shu yerda. Har bir kartani ko'rish uchun yon tomonga suring."],
       ["#quick", "✍️ Tez yozish", "Xarajatni o'z so'zlaringiz bilan yozing, masalan «tushlik 45k». Chapdagi 📷 chekni o'qiydi, o'ngdagi 🎤 ovoz bilan yozadi."],
       ["#fab", "➕ Qo'lda qo'shish", "Forma ochiladi: summa, kategoriya, karta va sana."],
       [".actions", "🎯 Maqsadlar, qarzlar, byudjet, kartalar", "Maqsadga jamg'aring, qarzlarni kuzating, oylik limit qo'ying va kartalaringizni qo'shing."],
       ["#adv-card", "🧠 AI-maslahatchi", "Pulingiz haqida savol bering, maslahatchi yozuvlaringiz asosida javob beradi."],
       ["#sup-btn", "🎧 Yordam", "Biror narsa tushunarsiz bo'lsa, shu yerga yozing. Shu chatda javob beramiz."],
       ["#tabbar", "📋 Bo'limlar", "Barcha yozuvlar tarixi, grafikli hisobot va sozlamalar bilan profil."]],
};
function maybeTour() {
  if (!S.me?.user?.is_new || localStorage.getItem("tour_done") === "1" || document.body.classList.contains("sheet-open")) return;
  const lang = S.me.user.lang === "ru" ? "ru" : "uz";
  const steps = TOUR[lang].filter(([sel]) => document.querySelector(sel));
  if (!steps.length) return;
  const words = lang === "ru" ? ["Далее", "Пропустить", "Понятно"] : ["Keyingi", "O'tkazish", "Tushunarli"];
  const ov = document.createElement("div"); ov.id = "tour";
  ov.innerHTML = `<div class="tour-hole"></div><div class="tour-tip"><b></b><p></p><div class="tour-row"><span class="tour-n"></span><button class="tour-skip"></button><button class="tour-next"></button></div></div>`;
  document.body.appendChild(ov);
  const hole = ov.querySelector(".tour-hole"), tip = ov.querySelector(".tour-tip");
  let i = 0;
  const end = () => { localStorage.setItem("tour_done", "1"); ov.remove(); window.removeEventListener("resize", show); };
  function show() {
    const [sel, title, text] = steps[i];
    const el = document.querySelector(sel);
    if (!el) { end(); return; }
    el.scrollIntoView({ block: "center", behavior: "instant" });
    const r = el.getBoundingClientRect(), pad = 6;
    Object.assign(hole.style, { left: r.left - pad + "px", top: r.top - pad + "px", width: r.width + pad * 2 + "px", height: r.height + pad * 2 + "px" });
    tip.querySelector("b").textContent = title; tip.querySelector("p").textContent = text;
    ov.querySelector(".tour-n").textContent = `${i + 1}/${steps.length}`;
    ov.querySelector(".tour-skip").textContent = words[1];
    ov.querySelector(".tour-skip").hidden = i === steps.length - 1;
    ov.querySelector(".tour-next").textContent = i === steps.length - 1 ? words[2] : words[0];
    const below = r.bottom + 14 + 150 < innerHeight;
    tip.style.top = below ? r.bottom + 14 + "px" : "";
    tip.style.bottom = below ? "" : innerHeight - r.top + 14 + "px";
  }
  ov.querySelector(".tour-next").onclick = () => { haptic(); if (++i >= steps.length) end(); else show(); };
  ov.querySelector(".tour-skip").onclick = end;
  window.addEventListener("resize", show);
  show();
}

async function renderHome() {
  const v = $("#view");
  const pre = S.preSum; S.preSum = null;
  const sum = (pre && await pre) || await api("/api/summary");
  const u = S.me.user; const h = new Date().getHours();
  const greet = L(h < 5 ? "night" : h < 12 ? "morning" : h < 18 ? "day" : h < 23 ? "evening" : "night");
  const heroAccs = sortAccounts((S.me.accounts || []).filter((a) => !a.archived));
  v.innerHTML = `
    <div class="hello"><div class="avatar${avaClass(u)}">${avatarInner(u)}</div><div class="grow"><small>${greet}</small><b>${esc(u.first_name || "")}</b></div>${streakChip(sum.streak)}${supBtn(sum.support_unread)}</div>
    <div class="hero-wrap"><div class="hero-track" id="hero-track"><div class="hero">
      <button class="eye" id="eye" aria-label="${L(hidden() ? "show_sums" : "hide_sums")}">${hidden() ? EYE_OFF : EYE_OPEN}</button>
      <div class="label">${L("spent_today")}</div>
      <div class="big">${hm(fmt(sum.today_spent))}<small>${L("currency")}</small></div>
      <div class="line"><span>${L("wallet")}</span><b>${hm(fmt(sum.balance))}</b></div>
      <div class="line" style="margin-top:4px;opacity:.85"><span>${L("this_month")}</span><span>${hm(`+${short(sum.month_income)} · −${short(sum.month_expense)}`)}</span></div>
    </div>${heroAccs.map((a) => `<div class="hero-slide">${plastic(a, sum.balances?.[a.id] ?? 0, sum)}</div>`).join("")}</div>
    ${heroAccs.length ? `<button class="hero-prev" aria-label="prev"><svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6"/></svg></button><button class="hero-next" aria-label="next"><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></button>` : ""}
    ${heroAccs.length ? `<div class="hero-dots" id="hero-dots">${[0, ...heroAccs].map((_, i) => `<span class="${i ? "" : "on"}"></span>`).join("")}</div>` : ""}</div>
    <form class="quick" id="quick">
      <button type="button" id="q-photo" aria-label="photo"><svg viewBox="0 0 24 24"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg></button>
      <input id="q-text" placeholder="${L("quick_ph")}" autocomplete="off" enterkeyhint="send">
      <button type="button" id="q-mic" aria-label="voice"><svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></button>
    </form>
    <div class="actions">
      <button class="action" data-act="goals"><div class="ico">🎯</div>${L("tab_goals")}<small class="act-val" id="ov-goals"></small></button>
      <button class="action" data-act="debts"><div class="ico">🤝</div>${L("tab_debts")}<small class="act-val" id="ov-debts"></small></button>
      <button class="action" data-act="budget"><div class="ico">📊</div>${L("budget")}</button>
      <button class="action" data-act="cards"><div class="ico">💳</div>${L("acc_title")}</button>
    </div>
    <button class="adv-card" id="adv-card"><div class="adv-ico">🧠</div>
      <div class="grow"><b>${L("advisor")}${u.pro ? "" : ` <span class="pro-tag">PRO</span>`}</b><span>${L("adv_card_s")}</span></div>
      <svg viewBox="0 0 24 24" class="adv-go"><path d="M9 6l6 6-6 6"/></svg></button>
    <div class="section-title">${L("recent")} <button id="see-all">${L("see_all")}</button></div>
    <div class="card" id="recent">${sum.recent.length ? sum.recent.map(entryRow).join("") : `<div class="empty">${L("no_entries")}</div>`}</div>
    <div class="section-title">${L("rates")}</div>
    <div class="card rates" id="rates"><div class="row"><div class="spinner"></div></div></div>`;
  bindEntryRows($("#recent"), sum.recent);
  setTimeout(maybeTour, 600);
  const track = $("#hero-track");
  if (track && heroAccs.length) {
    const dots = [...document.querySelectorAll("#hero-dots span")];
    const at = S.heroSlide || 0;
    if (at) requestAnimationFrame(() => { track.scrollLeft = at * (track.firstElementChild.getBoundingClientRect().width + 10); });
    let last = -1;
    track.addEventListener("scroll", () => {
      const w = track.firstElementChild.getBoundingClientRect().width + 10;
      const i = Math.max(0, Math.min(dots.length - 1, Math.round(track.scrollLeft / w)));
      if (i !== last) { last = i; S.heroSlide = i; dots.forEach((d, k) => d.classList.toggle("on", k === i)); if (at !== i) haptic(); }
    }, { passive: true });
    // PC: drag with the mouse, arrows on hover, tap the dots
    const step = () => track.firstElementChild.getBoundingClientRect().width + 10;
    const goTo = (i) => track.scrollTo({ left: Math.max(0, Math.min(dots.length - 1, i)) * step(), behavior: "smooth" });
    dots.forEach((d, k) => d.onclick = () => goTo(k));
    const wrap = track.parentElement;
    wrap.querySelector(".hero-prev").onclick = () => goTo((S.heroSlide || 0) - 1);
    wrap.querySelector(".hero-next").onclick = () => goTo((S.heroSlide || 0) + 1);
    let drag = null, moved = false;
    track.addEventListener("pointerdown", (e) => {
      if (e.pointerType !== "mouse" || e.button !== 0 || e.target.closest("#eye")) return;
      drag = { x: e.clientX, left: track.scrollLeft }; moved = false;
      track.classList.add("dragging");
    });
    window.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const dx = e.clientX - drag.x; if (Math.abs(dx) > 4) moved = true;
      track.scrollLeft = drag.left - dx;
    });
    window.addEventListener("pointerup", (e) => {
      if (!drag) return;
      const dx = e.clientX - drag.x, from = Math.round(drag.left / step());
      drag = null; track.classList.remove("dragging");
      goTo(Math.abs(dx) > 40 ? from + (dx < 0 ? 1 : -1) : from);
    });
    track.addEventListener("click", (e) => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);
    track.querySelectorAll(".hero-slide [data-acc]").forEach((el) => el.onclick = () => {
      const a = S.me.accounts.find((x) => String(x.id) === el.dataset.acc); if (a) openCardSheet(a);
    });
  }
  $("#eye").onclick = () => { localStorage.setItem("hideSums", hidden() ? "0" : "1"); haptic(); renderHome(); };
  if ($("#streak")) $("#streak").onclick = () => { haptic(); toast($("#streak").title); };
  SUP_LAST = sum.support_unread || 0; startSupPoll();
  $("#sup-btn").onclick = () => { haptic(); setSupBadge(0); SUP_LAST = 0; openSupport(); };
  loadRates(); loadOverview();
  $("#see-all").onclick = () => go("history");
  $("#adv-card").onclick = () => { haptic(); openAdvisor(); };
  v.querySelectorAll("[data-act]").forEach((b) => b.onclick = () => {
    const a = b.dataset.act;
    if (a === "goals" || a === "debts") go(a);
    else if (a === "budget") openBudgets();
    else go("cards");
  });
  $("#q-mic").onclick = () => { toast(L("voice_hint")); haptic(); setTimeout(() => tg?.close?.(), 1800); };
  $("#q-photo").onclick = () => $("#photo-input").click();
  const input = $("#q-text"); const micBtn = $("#q-mic");
  input.oninput = () => {
    micBtn.classList.toggle("send", !!input.value.trim());
    micBtn.innerHTML = input.value.trim() ? '<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>' : '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';
    micBtn.onclick = input.value.trim() ? () => $("#quick").requestSubmit() : () => { toast(L("voice_hint")); setTimeout(() => tg?.close?.(), 1800); };
  };
  $("#quick").onsubmit = async (ev) => {
    ev.preventDefault(); const text = input.value.trim(); if (!text) return;
    micBtn.innerHTML = '<div class="spinner"></div>'; input.disabled = true;
    try {
      const r = await api("/api/parse", { method: "POST", json: { text } });
      if (!r.entries.length) { toast(L("not_found_amount")); input.disabled = false; input.oninput(); return; }
      haptic("medium"); toast(L("added_n", { n: r.entries.length }) + (r.ai_limit ? " · " + L("ai_limit_short") : "")); renderHome();
    } catch (e) { toast(L("ai_fail")); input.disabled = false; input.oninput(); }
  };
}

$("#photo-input").onchange = async (ev) => {
  const file = ev.target.files[0]; ev.target.value = ""; if (!file) return;
  toast(L("reading"));
  const fd = new FormData(); fd.append("file", file); fd.append("mode", "photo");
  try {
    const r = await api("/api/parse-media", { method: "POST", body: fd });
    toast(r.entries.length ? L("added_n", { n: r.entries.length }) : L("not_found_amount"));
    haptic("medium"); render();
  } catch (e) { if (e.message.startsWith("402")) { toast(L("limit_media")); openPro(); } else toast(L("ai_fail")); }
};

/* ---------------- History ---------------- */
const HF = { kind: "", q: "", cat: null, period: "all", from: null, to: null, who: 0 };  // history filters

function periodRange(p) {
  const d = new Date(); const iso = localISO;
  const day = (n) => { const x = new Date(d); x.setDate(x.getDate() + n); return iso(x); };
  if (p === "today") return [iso(d), iso(d)];
  if (p === "yesterday") return [day(-1), day(-1)];
  if (p === "week") return [day(-6), iso(d)];
  if (p === "month") return [iso(new Date(d.getFullYear(), d.getMonth(), 1)), iso(d)];
  if (p === "prev_month") return [iso(new Date(d.getFullYear(), d.getMonth() - 1, 1)), iso(new Date(d.getFullYear(), d.getMonth(), 0))];
  if (p === "custom") return [HF.from, HF.to];
  return [null, null];
}
function periodLabel() {
  if (HF.period === "custom") {
    const f = (x) => x ? x.split("-").reverse().slice(0, 2).join(".") : "…";
    return `${f(HF.from)} – ${f(HF.to)}`;
  }
  return L("p_" + HF.period);
}

async function renderHistory() {
  const v = $("#view");
  const cat = HF.cat ? catOf(HF.cat) : null;
  v.innerHTML = `
    <div class="head-actions"><h1>${S.historyDeleted ? L("deleted") : L("history")}</h1>
      <div class="icons">
        ${S.historyDeleted ? `<button class="icon-btn" id="h-back"><svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6"/></svg></button>` :
        `<button class="xl-btn" id="h-export" aria-label="Excel"><svg viewBox="0 0 24 24"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>Excel${S.me.user.pro ? "" : `<span class="xl-pro">PRO</span>`}</button>
         <button class="icon-btn" id="h-deleted" aria-label="deleted"><svg viewBox="0 0 24 24"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg></button>`}
      </div></div>
    <div class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="h-q" placeholder="${L("search")}" value="${esc(HF.q)}"></div>
    <div class="seg" id="h-kind">
      ${[["", "all"], ["expense", "expense"], ["income", "income"]].map(([k, l]) => `<button class="${HF.kind === k ? "on" : ""}" data-k="${k}">${L(l)}</button>`).join("")}
    </div>
    <div class="hf-row">
      <button class="hf ${cat ? "on" : ""}" id="h-cat"><span class="hf-ico">${cat ? cat.icon : `<svg viewBox="0 0 24 24"><rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/></svg>`}</span>
        <span class="hf-t">${cat ? esc(cat.name) : L("f_category")}</span>${cat ? `<span class="x" data-clear="cat">✕</span>` : `<span class="caret">▾</span>`}</button>
      <button class="hf ${HF.period !== "all" ? "on" : ""}" id="h-period"><span class="hf-ico"><svg viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="15" rx="3"/><path d="M4 10h16M9 3v4M15 3v4"/></svg></span>
        <span class="hf-t">${HF.period !== "all" ? esc(periodLabel()) : L("f_period")}</span>${HF.period !== "all" ? `<span class="x" data-clear="period">✕</span>` : `<span class="caret">▾</span>`}</button>
    </div>
    ${famPeople().length > 1 ? `<div class="chips who-chips" id="h-who"><button class="chip ${HF.who ? "" : "on"}" data-w="">${S.lang === "ru" ? "Все" : "Hammasi"}</button>${famPeople().map((p, i) => `<button class="chip ${HF.who === p.id ? "on" : ""}" data-w="${p.id}"><span class="who-dot" style="background:${FAM_COLORS[i % FAM_COLORS.length]}">${esc((p.name || "?").slice(0, 1).toUpperCase())}</span>${p.me ? (S.lang === "ru" ? "Я" : "Men") : esc(p.name)}</button>`).join("")}</div>` : ""}
    <div class="muted" id="h-count" style="margin:4px 4px 0;font-size:14px"></div>
    <div id="h-list"></div>`;
  const load = async () => {
    const params = new URLSearchParams({ limit: 1000 });
    if (HF.q) params.set("q", HF.q); if (HF.kind) params.set("kind", HF.kind); if (HF.cat) params.set("category_id", HF.cat);
    const [a, b] = periodRange(HF.period); if (a) params.set("start", a); if (b) params.set("end", b);
    if (S.historyDeleted) params.set("deleted", "true");
    if (HF.who && famPeople().length > 1) params.set("who", HF.who);
    const { entries } = await api("/api/entries?" + params);
    const total = entries.reduce((s, e) => s + (e.kind === "income" ? e.amount : -e.amount), 0);
    $("#h-count").textContent = `${entries.length} ${L("entries_n")} · ${total >= 0 ? "+" : "−"}${fmt(Math.abs(total))}`;
    const filtered = HF.q || HF.cat || HF.period !== "all" || HF.kind || HF.who;
    if (!entries.length) { $("#h-list").innerHTML = `<div class="empty">${filtered ? L("nothing_found") : L("no_entries")}</div>`; return; }
    const groups = {};
    entries.forEach((e) => (groups[e.date] ||= []).push(e));
    $("#h-list").innerHTML = Object.entries(groups).map(([d, list]) => {
      const t = list.reduce((s, e) => s + (e.kind === "income" ? e.amount : -e.amount), 0);
      return `<div class="day-head"><span>${dayLabel(d)}</span><span>${t >= 0 ? "+" : "−"}${fmt(Math.abs(t))}</span></div><div class="card">${list.map(entryRow).join("")}</div>`;
    }).join("");
    bindEntryRows($("#h-list"), entries);
  };
  let timer; $("#h-q").oninput = (e) => { clearTimeout(timer); timer = setTimeout(() => { HF.q = e.target.value.trim(); load(); }, 250); };
  $("#h-kind").onclick = (e) => {
    const b = e.target.closest("[data-k]"); if (!b) return; HF.kind = b.dataset.k;
    if (HF.cat && HF.kind && catOf(HF.cat).kind !== HF.kind) HF.cat = null;
    renderHistory();
  };
  if ($("#h-who")) $("#h-who").onclick = (e) => { const b = e.target.closest("[data-w]"); if (!b) return; HF.who = +b.dataset.w || 0; haptic(); renderHistory(); };
  $("#h-cat").onclick = (e) => { if (e.target.dataset.clear) { HF.cat = null; renderHistory(); } else openCategoryFilter(); };
  $("#h-period").onclick = (e) => { if (e.target.dataset.clear) { HF.period = "all"; renderHistory(); } else openPeriodFilter(); };
  if (S.historyDeleted) $("#h-back").onclick = () => { S.historyDeleted = false; renderHistory(); };
  else {
    $("#h-deleted").onclick = () => { S.historyDeleted = true; renderHistory(); };
    $("#h-export").onclick = () => {
      const [a, b] = periodRange(HF.period);
      exportCsv({ start: a || null, end: b || null, q: HF.q || null, kind: HF.kind || null, category_id: HF.cat || null });
    };
  }
  await load();
}

function openCategoryFilter() {
  const kinds = HF.kind ? [HF.kind] : ["expense", "income"];
  openSheet("", (root) => {
    root.innerHTML = `<div class="sheet-title">${L("f_category")}</div>
      <div class="card"><div class="row link" data-c=""><div class="ico" style="background:var(--primary-soft)">🗂</div><div class="grow">${L("all")}</div>${!HF.cat ? "✓" : ""}</div></div>
      ${kinds.map((k) => `<div class="section-title">${L(k)}</div><div class="card">${S.me.categories.filter((c) => c.kind === k).map((c) =>
        `<div class="row link" data-c="${c.id}"><div class="ico" style="background:${c.color}22">${c.icon}</div><div class="grow">${esc(c.name)}</div>${HF.cat === c.id ? `<b style="color:var(--primary)">✓</b>` : ""}</div>`).join("")}</div>`).join("")}`;
    root.querySelectorAll("[data-c]").forEach((el) => el.onclick = () => {
      HF.cat = el.dataset.c ? +el.dataset.c : null; haptic(); closeSheet(); renderHistory();
    });
  });
}

function openPeriodFilter() {
  const opts = ["all", "today", "yesterday", "week", "month", "prev_month", "custom"];
  openSheet("", (root) => {
    const today = localISO(new Date());
    root.innerHTML = `<div class="sheet-title">${L("f_period")}</div>
      <div class="card">${opts.map((p) => `<div class="row link" data-p="${p}"><div class="grow">${L("p_" + p)}</div>${HF.period === p ? `<b style="color:var(--primary)">✓</b>` : ""}</div>`).join("")}</div>
      <div id="p-custom" class="${HF.period === "custom" ? "" : "hidden"}">
        <div style="display:flex;gap:8px">
          <label style="flex:1"><span class="muted" style="font-size:13px">${L("p_from")}</span>${dateField("p-from", HF.from || "", { max: today })}</label>
          <label style="flex:1"><span class="muted" style="font-size:13px">${L("p_to")}</span>${dateField("p-to", HF.to || today, { max: today })}</label>
        </div>
        <button class="btn" id="p-apply">${L("apply")}</button>
      </div>`;
    root.querySelectorAll("[data-p]").forEach((el) => el.onclick = () => {
      const p = el.dataset.p; haptic();
      if (p === "custom") { $("#p-custom", root).classList.remove("hidden"); return; }
      HF.period = p; closeSheet(); renderHistory();
    });
    $("#p-apply", root).onclick = () => {
      let a = $("#p-from", root).value, b = $("#p-to", root).value;
      if (!a && !b) return;
      if (a && b && a > b) [a, b] = [b, a];
      HF.period = "custom"; HF.from = a || null; HF.to = b || null; closeSheet(); renderHistory();
    };
  });
}

async function exportCsv(filters) {
  toast(L("export_sending"));
  try { await api("/api/export/send", { method: "POST", json: filters || {} }); toast(L("export_sent")); tg?.HapticFeedback?.notificationOccurred?.("success"); return; }
  catch (e) { if (String(e.message).includes("pro")) return; }
  const url = `${location.origin}/api/export.xlsx?init=${encodeURIComponent(INIT)}&t=${encodeURIComponent(LINK_TOKEN)}&pin=${encodeURIComponent(sessionStorage.getItem("ph_pin") || "")}`;
  if (tg?.downloadFile) tg.downloadFile({ url, file_name: "pulim_hisobot.xlsx" });
  else if (tg?.openLink) tg.openLink(url); else window.open(url);
}

/* ---------------- Entry sheet (add / edit) ---------------- */
function openSheet(html, onReady) {
  $("#sheet-body").innerHTML = html; document.body.classList.add("sheet-open");
  tg?.BackButton?.show(); onReady?.($("#sheet-body"));
}
function closeSheet() { document.querySelectorAll("#sheet video").forEach((v) => v.pause()); document.body.classList.remove("sheet-open"); if (S.tab === "home") tg?.BackButton?.hide(); setTimeout(pollUpdates, 400); }
$("#sheet-backdrop").onclick = closeSheet;
// The grabber on top of every sheet: tap closes, dragging it (or the sheet scrolled to the top) down closes.
(() => {
  const sheet = $("#sheet"), grab = $("#grab");
  grab.onclick = () => { haptic(); closeSheet(); };
  let y0 = null, dy = 0, fromGrab = false;
  sheet.addEventListener("touchstart", (e) => {
    fromGrab = !!e.target.closest("#grab");
    if (!fromGrab && sheet.scrollTop > 0) { y0 = null; return; }
    // a scrolled list inside the sheet (support chat, advisor): pulling down scrolls it up, it does not close the sheet
    for (let el = e.target; !fromGrab && el && el !== sheet; el = el.parentElement)
      if (el.scrollHeight > el.clientHeight + 2 && el.scrollTop > 0) { y0 = null; return; }
    y0 = e.touches[0].clientY; dy = 0;
  }, { passive: true });
  sheet.addEventListener("touchmove", (e) => {
    if (y0 === null) return;
    dy = e.touches[0].clientY - y0;
    if (dy > 0 && (fromGrab || sheet.scrollTop <= 0)) { sheet.style.transition = "none"; sheet.style.transform = `translateY(${dy}px)`; }
  }, { passive: true });
  sheet.addEventListener("touchend", () => {
    if (y0 === null) return;
    sheet.style.transition = ""; sheet.style.transform = "";
    if (dy > 90) { haptic(); closeSheet(); }
    y0 = null; dy = 0;
  });
})();
tg?.BackButton?.onClick(() => document.body.classList.contains("sheet-open") ? closeSheet() : go("home"));

function openEntrySheet(entry, kind = "expense") {
  const st = entry ? { ...entry, catManual: true, subManual: true } : { kind, amount: 0, category_id: null, subcategory_id: null, account_id: S.me.accounts.find((a) => a.is_default)?.id, description: "", date: localISO(new Date()) };
  let amountStr = st.amount ? String(st.amount) : "";
  const draw = (root) => {
    const cats = S.me.categories.filter((c) => c.kind === st.kind);
    if (!cats.some((c) => c.id === st.category_id)) st.category_id = null;
    const subs = st.category_id ? subsOf(st.category_id) : [];
    if (!subs.some((x) => x.id === st.subcategory_id)) st.subcategory_id = null;
    const sheetEl = $("#sheet"); const keepScroll = sheetEl ? sheetEl.scrollTop : 0;
    const descEl = root.querySelector("#e-desc"); if (descEl) st.description = descEl.value;  // keep text typed with any keyboard/IME
    root.innerHTML = `
      <div class="seg" id="e-kind"><button data-k="expense" class="${st.kind === "expense" ? "on" : ""}">${L("expense")}</button><button data-k="income" class="${st.kind === "income" ? "on" : ""}">${L("income")}</button></div>
      <div style="text-align:center"><button type="button" class="chip" id="e-date">📅 <span>${dayLabel(st.date)}</span></button></div>
      <input class="field" id="e-desc" placeholder="${L("description")}" value="${esc(st.description)}" maxlength="200">
      <div class="e-label">${L("account")}</div>
      <div class="acc-strip" id="e-acc">${sortAccounts(S.me.accounts).map((a) => accChip(a, a.id === st.account_id)).join("")}</div>
      <div class="cat-grid" id="e-cats">${cats.map((c) => `<button class="cat ${c.id === st.category_id ? "on" : ""}" data-c="${c.id}"><div class="ico" style="background:${c.color}22">${c.icon}</div>${esc(c.name)}</button>`).join("")}</div>
      ${st.category_id ? `<div class="e-label">${L("subcat")}</div>
      <div class="chips sub-chips" id="e-subs">${subs.map((x) => `<button class="chip ${x.id === st.subcategory_id ? "on" : ""}" data-s="${x.id}">${esc(x.name)}</button>`).join("")}<button class="chip add" data-s="new">＋</button></div>
      <div class="sub-new hidden" id="e-subnew"><input class="field" id="e-subname" placeholder="${L("sub_name")}" maxlength="40"><button class="btn" id="e-subadd">${L("add_sub")}</button></div>` : ""}
      ${entry ? `<button class="btn danger" id="e-del" style="margin-bottom:8px">${entry.deleted ? L("restore") : L("delete")}</button>` : ""}
      <div class="entry-foot">
        <div class="amount-line ${st.kind}"><span class="amt-cat">${(() => { const c = cats.find((x) => x.id === st.category_id); return c ? `${st.catAuto ? "✨ " : ""}${c.icon} ${esc(catLabel(c, st.subcategory_id))}` : (st.kind === "expense" ? "−" : "+"); })()}</span>
          <span class="amt-val"><b id="e-amt">${amountStr ? fmt(+amountStr) : "0"}</b> <small>${L("currency")}</small></span></div>
        <div class="keypad" id="e-pad">${["1", "2", "3", "4", "5", "6", "7", "8", "9", "000", "0", "⌫"].map((k) => `<button data-p="${k}">${k}</button>`).join("")}</div>
        <button class="btn" id="e-save">${L("save")}</button>
      </div>`;
    if (sheetEl) sheetEl.scrollTop = keepScroll;
    { const strip = $("#e-acc", root), on = $("#e-acc .on", root); if (strip && on) strip.scrollLeft = Math.max(0, on.offsetLeft - strip.offsetLeft - 8); }
    $("#e-kind", root).onclick = (e) => { const b = e.target.closest("[data-k]"); if (b) { st.kind = b.dataset.k; st.catManual = false; st.catAuto = false; draw(root); } };
    $("#e-date", root).onclick = () => pickDate(st.date, { max: localISO(new Date()) }, (v) => { if (v) { st.date = v; draw(root); } });
    let sugTimer = null;
    const markCat = () => {
      root.querySelectorAll("#e-cats [data-c]").forEach((b) => b.classList.toggle("on", +b.dataset.c === st.category_id));
      const c = cats.find((x) => x.id === st.category_id);
      const lab = $(".amt-cat", root); if (lab) lab.innerHTML = c ? `${st.catAuto ? "✨ " : ""}${c.icon} ${esc(catLabel(c, st.subcategory_id))}` : (st.kind === "expense" ? "−" : "+");
    };
    const keepDesc = (e) => {
      st.description = e.target.value;
      if (st.catManual || e.type !== "input") return;
      clearTimeout(sugTimer);
      sugTimer = setTimeout(async () => {
        try {
          const r = await api(`/api/suggest-category?kind=${st.kind}&text=${encodeURIComponent(st.description)}`);
          if (st.catManual) return;
          if (r.category_id && (r.category_id !== st.category_id || (r.subcategory_id && r.subcategory_id !== st.subcategory_id && !st.subManual))) {
            const catChanged = r.category_id !== st.category_id;
            st.category_id = r.category_id; st.subcategory_id = r.subcategory_id || null; st.catAuto = true; haptic();
            if (catChanged || r.subcategory_id) draw(root); else markCat();  // the subcategory row depends on the category
          }
        } catch (err) {}
      }, 350);
    };
    ["input", "change", "keyup", "compositionend", "blur"].forEach((ev) => $("#e-desc", root).addEventListener(ev, keepDesc));
    // While the phone keyboard is open, fold the amount keypad so the description field stays visible.
    $("#e-desc", root).addEventListener("focus", (e) => { root.classList.add("typing"); setTimeout(() => e.target.scrollIntoView({ block: "center", behavior: "smooth" }), 250); });
    $("#e-desc", root).addEventListener("blur", () => setTimeout(() => root.classList.remove("typing"), 150));
    $("#e-desc", root).addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); e.target.blur(); } });
    $("#e-acc", root).onclick = (e) => {
      const b = e.target.closest("[data-a]"); if (!b) return;
      st.account_id = +b.dataset.a; haptic();
      root.querySelectorAll("#e-acc [data-a]").forEach((x) => x.classList.toggle("on", x === b));
    };
    $("#e-cats", root).onclick = (e) => {
      const b = e.target.closest("[data-c]"); if (!b) return;
      if (+b.dataset.c !== st.category_id) { st.subcategory_id = null; st.subManual = false; }
      st.category_id = +b.dataset.c; st.catManual = true; st.catAuto = false; haptic(); draw(root);
      const row = $("#e-subs", root); if (row && subsOf(st.category_id).length) row.scrollIntoView({ block: "nearest", behavior: "smooth" });
    };
    const subsEl = $("#e-subs", root);
    if (subsEl) {
      subsEl.onclick = (e) => {
        const b = e.target.closest("[data-s]"); if (!b) return;
        if (b.dataset.s === "new") { $("#e-subnew", root).classList.toggle("hidden"); $("#e-subname", root).focus(); return; }
        const id = +b.dataset.s; st.subcategory_id = st.subcategory_id === id ? null : id; st.subManual = true; haptic();
        root.querySelectorAll("#e-subs [data-s]").forEach((x) => x.classList.toggle("on", +x.dataset.s === st.subcategory_id)); markCat();
      };
      const addSub = async () => {
        const name = $("#e-subname", root).value.trim(); if (!name) return;
        try {
          const x = await api("/api/subcategories", { method: "POST", json: { category_id: st.category_id, name } });
          await reloadMe(); st.subcategory_id = x.id; st.subManual = true; draw(root);
        } catch (err) { toast("Error"); }
      };
      $("#e-subadd", root).onclick = addSub;
      $("#e-subname", root).addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addSub(); } });
    }
    const press = (p) => {
      amountStr = p === "⌫" ? amountStr.slice(0, -1) : (amountStr + p).replace(/^0+/, "").slice(0, 13);
      const el = $("#e-amt", root); el.textContent = amountStr ? fmt(+amountStr) : "0";
      el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump");
    };
    $("#e-pad", root).onclick = (e) => { const b = e.target.closest("[data-p]"); if (!b) return; haptic(); press(b.dataset.p); };
    // physical keyboard (Telegram Desktop): digits, Backspace, Enter
    document.onkeydown = (e) => {
      if (!document.body.classList.contains("sheet-open") || !$("#e-pad")) { document.onkeydown = null; return; }
      const tag = (e.target && e.target.tagName) || ""; if (tag === "INPUT" || tag === "TEXTAREA" || e.target.isContentEditable) return;
      if (/^[0-9]$/.test(e.key)) { press(e.key); e.preventDefault(); }
      else if (e.key === "Backspace") { press("⌫"); e.preventDefault(); }
      else if (e.key === "Enter") { $("#e-save", root).click(); e.preventDefault(); }
    };
    $("#e-save", root).onclick = async () => {
      const amount = +amountStr; if (!amount) { toast(L("enter_amount")); $("#e-amt", root).classList.add("shake"); setTimeout(() => $("#e-amt", root)?.classList.remove("shake"), 500); return; }
      const btn = $("#e-save", root); if (btn.disabled) return; btn.disabled = true;
      const cat = st.category_id || null;  // none chosen: the server picks one from the description or "Other"
      st.description = $("#e-desc", root)?.value ?? st.description;
      const body = { kind: st.kind, amount, category_id: cat, subcategory_id: cat ? st.subcategory_id : null, account_id: st.account_id, description: st.description, date: st.date };
      try {
        const saved = await api(entry ? `/api/entries/${entry.id}` : "/api/entries", { method: entry ? "PUT" : "POST", json: body });
        if (saved?.streak?.milestone) setTimeout(() => { tg?.HapticFeedback?.notificationOccurred?.("success"); toast(`🔥 ${saved.streak.milestone} ${S.lang === "ru" ? "дней подряд!" : "kun ketma-ket!"}`); }, 600);
        tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); document.onkeydown = null; closeSheet(); render();
      } catch (e) { btn.disabled = false; toast("Error " + e.message); }
    };
    if (entry) $("#e-del", root).onclick = async () => {
      if (S.historyDeleted) { await api(`/api/entries/${entry.id}/restore`, { method: "POST" }); toast(L("restored")); }
      else { await api(`/api/entries/${entry.id}`, { method: "DELETE" }); toast(L("removed")); }
      closeSheet(); render();
    };
  };
  if (entry) entry.deleted = S.historyDeleted;
  openSheet("", draw);
}

const CCY_SIGN = { USD: "$", EUR: "€", RUB: "₽", GBP: "£", CNY: "¥", KZT: "₸" };
async function loadRates() {
  const box = $("#rates"); if (!box) return;
  try {
    const r = S.rates && Date.now() - S.ratesAt < 30 * 60e3 ? S.rates : await api("/api/rates");
    S.rates = r; S.ratesAt = Date.now();
    const num = (x) => x.toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    box.innerHTML = r.rates.map((x) => `<div class="row rate"><div class="ccy-badge">${CCY_SIGN[x.ccy] || x.ccy[0]}</div>
        <div class="grow"><b>${x.ccy}</b></div><div class="rate-val">${num(x.rate)} <small>UZS</small></div>
        <div class="rate-diff ${x.diff > 0 ? "pos" : x.diff < 0 ? "neg" : "muted"}">${x.diff > 0 ? "▲ +" : x.diff < 0 ? "▼ −" : ""}${num(Math.abs(x.diff))}</div></div>`).join("")
      + `<div class="rates-src">${L("rates_src")}${r.date ? " · " + esc(r.date) : ""}</div>`;
  } catch (e) { box.closest(".card").previousElementSibling?.remove(); box.remove(); }
}


/* ---------------- Goals & debts ---------------- */
const CURS = ["UZS", "USD", "EUR", "RUB"];
const CARD_COLORS = ["#111827", "#334155", "#7C3AED", "#4F46E5", "#2563EB", "#0EA5E9", "#14B8A6", "#16A34A", "#D97706", "#F05A28", "#E11D48", "#DB2777", "#B8860B"];
const GOAL_ICONS = ["🎯", "🏠", "🚗", "✈️", "💻", "📱", "👗", "🎓", "💍", "🏖", "🛋", "🎮", "⌚", "📷", "🏋️", "🐕"];
const GOAL_COLORS = ["#7C3AED", "#4F46E5", "#0EA5E9", "#14B8A6", "#22A045", "#F05A28", "#E1306C", "#D97706", "#334155"];
function money(a, cur) {
  if (hidden()) return MASK;
  return (cur || "UZS") === "UZS" ? `${fmt(a)} ${L("currency")}` : `${(+a).toLocaleString("ru-RU", { maximumFractionDigits: 2 })} ${CCY_SIGN[cur] || cur}`;
}
const todayISO = () => localISO(new Date());
const daysTo = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(todayISO() + "T00:00:00")) / 864e5);
const dmy = (iso) => iso ? iso.split("-").reverse().join(".") : "";
function accOptions(sel, allowNone) {
  return (allowNone ? `<option value="">${L("no_card")}</option>` : "") +
    sortAccounts(S.me.accounts).map((a) => `<option value="${a.id}" ${a.id === sel ? "selected" : ""}>${a.kind === "cash" ? "💵" : "💳"} ${esc(a.name)}</option>`).join("");
}
const defAcc = () => S.me.accounts.find((a) => a.is_default)?.id || S.me.accounts[0]?.id;
const numVal = (el) => +(String(el.value).replace(/\s/g, "").replace(",", ".")) || 0;
function bindNum(el) {  // "1500000" -> "1 500 000" while typing
  el.addEventListener("input", () => {
    const neg = /^\s*-/.test(el.value), raw = el.value.replace(/[^\d.,]/g, ""); const [i, d] = raw.split(/[.,]/);
    el.value = (neg ? "-" : "") + (i ? fmt(+i).replace(/\u00a0/g, " ") : "") + (d !== undefined ? "," + d.slice(0, 2) : "");
  });
}

async function loadGoals() { S.gd = await api("/api/goals"); return S.gd; }

// ---------- "How to write to the bot" guide: the "?" button on top of every screen ----------
const GOAL_STOP = /^(купить|куплю|накопить|копить|на|для|новый|новая|новую|свой|свою|мой|моя|sotib|olish|olishga|uchun|yangi|buy|new|my)$/i;
function goalWord(name) {
  const ws = String(name || "").split(/\s+/).filter((w) => w && !/^\d+$/.test(w));
  return ws.find((w) => !GOAL_STOP.test(w)) || ws[0] || "iPhone";
}
function guideData() {
  const g = goalWord(S.gd?.goals?.[0]?.name || "iPhone");
  const card = (S.me.accounts || []).find((a) => a.kind !== "cash")?.name?.split(" ")[0] || "Uzum";
  const ru = S.lang === "ru";
  return [
    { id: "expense", icon: "💸", t: ru ? "Расходы" : "Xarajatlar",
      ex: ru ? ["обед 45к", "такси 30к", "бензин 200 000", "вчера кофе 18к", "обед 45к, такси 20к"]
             : ["tushlik 45k", "taksi 30k", "benzin 200 000", "kecha kofe 18k", "tushlik 45k, taksi 20k"],
      tips: ru ? ["«к» — это тысяча: 45к = 45 000", "Просто «обед 45» тоже поймём как 45 000", "Несколько трат — через запятую", "«вчера» — запишем вчерашним днём"]
               : ["«k» — ming: 45k = 45 000", "«tushlik 45» ham 45 000 deb tushuniladi", "Bir nechta xarajat — vergul bilan", "«kecha» — kechagi kunga yoziladi"] },
    { id: "income", icon: "💰", t: ru ? "Доходы" : "Daromadlar",
      ex: ru ? ["зарплата 7 млн", "+500к", "получил 2 млн за фриланс", "подарили 300к"]
             : ["oylik 7 mln", "+500k", "maosh tushdi 6 mln", "+300k sovg'a"],
      tips: ru ? ["Плюс в начале — всегда доход", "Слова «зарплата», «получил», «премия» бот понимает сам"]
               : ["Boshida plyus — har doim daromad", "«oylik», «maosh», «tushdi» so'zlarini bot o'zi tushunadi"] },
    { id: "goals", icon: "🎯", t: ru ? "Цели" : "Maqsadlar",
      ex: ru ? [`отложил 100к на ${g}`, `коплю на ${g} 50 тысяч`, `в копилку на ${g} 20к`]
             : [`${g} uchun 100k yig'dim`, `${g} uchun 50 ming jamg'ardim`, `${g}ga 20k chetga qo'ydim`],
      tips: ru ? ["Назовите цель хотя бы одним словом из названия", "Если цель одна — хватит «отложил 100к»", "Сначала создайте цель на экране «Цели»"]
               : ["Maqsad nomidan bitta so'z yetarli", "Maqsad bitta bo'lsa — «100k yig'dim» kifoya", "Avval «Maqsadlar» ekranida maqsad yarating"] },
    { id: "debts", icon: "🤝", t: ru ? "Долги" : "Qarzlar",
      ex: ru ? ["дал в долг Азизу 200к", "взял в долг у Сардора 1 млн", "я должен Сардору 100к", "Азиз вернул 50к", "вернул долг Сардору 100к"]
             : ["Azizga 200k qarz berdim", "Sardordan 1 mln qarz oldim", "Aziz qarzni qaytardi 50k", "Sardorga qarzimni qaytardim 100k"],
      tips: ru ? ["Новый долг — «дал в долг» или «взял в долг» и имя", "Возврат запишется в уже открытый долг этого человека"]
               : ["Yangi qarz — «qarz berdim» yoki «qarz oldim» va ism", "Qaytarish shu odamning ochiq qarziga yoziladi"] },
    { id: "cards", icon: "💳", t: ru ? "Карты и валюта" : "Kartalar va valyuta",
      ex: ru ? [`такси 30к ${card}`, "обед 45к наличными", "такси 30к картой", "кофе 5$", "отель 100 долларов"]
             : [`taksi 30k ${card}`, "tushlik 45k naqd", "taksi 30k kartadan", "kofe 5$", "mehmonxona 100 dollar"],
      tips: ru ? ["Напишите название карты — спишем с неё", "Без карты — со счёта по умолчанию", "Доллары переведём по курсу ЦБ"]
               : ["Karta nomini yozing — o'shandan yechiladi", "Karta yozilmasa — asosiy hisobdan", "Dollar MB kursi bo'yicha hisoblanadi"] },
    { id: "voice", icon: "🎤", t: ru ? "Голос и чеки" : "Ovoz va cheklar",
      ex: ru ? ["обед сорок пять тысяч", "отложил сто тысяч на " + g, "дал в долг Азизу двести тысяч"]
             : ["tushlik qirq besh ming", g + " uchun yuz ming yig'dim", "Azizga ikki yuz ming qarz berdim"],
      tips: ru ? ["Говорите так же, как пишете — суммы можно словами", "Фото чека: бот сам найдёт сумму и покупки", "Бесплатно — несколько голосовых и чеков в день, в Pro без лимита"]
               : ["Yozgandek gapiring — summani so'z bilan aytsa ham bo'ladi", "Chek rasmi: bot summa va xaridlarni o'zi topadi", "Bepul — kuniga bir nechta ovoz va chek, Pro'da cheksiz"] },
  ];
}
const CHAT_ICO = `<svg viewBox="0 0 24 24"><path d="M5 18.5V6.5A2.5 2.5 0 0 1 7.5 4h9A2.5 2.5 0 0 1 19 6.5v7a2.5 2.5 0 0 1-2.5 2.5H9l-4 2.5z"/><path d="M9 9h6M9 12h4"/></svg>`;
function guideBtn(section) {
  return `<button class="icon-btn guide-btn" data-guide="${section}" aria-label="help">${CHAT_ICO}</button>`;
}
function openGuide(section) {
  const data = guideData();
  let cur = data.find((d) => d.id === section) ? section : "expense";
  const ru = S.lang === "ru";
  const draw = (box) => {
    const d = data.find((x) => x.id === cur);
    box.querySelector("#gd-tabs").innerHTML = data.map((x) => `<button class="gd-tab${x.id === cur ? " on" : ""}" data-gd="${x.id}">${x.icon} ${x.t}</button>`).join("");
    box.querySelector("#gd-body").innerHTML = `
      <div class="gd-ex">${d.ex.map((e) => `<button class="gd-chip" data-copy="${esc(e)}"><span>${esc(e)}</span><svg viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a1 1 0 0 1 1-1h10"/></svg></button>`).join("")}</div>
      <ul class="gd-tips">${d.tips.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>`;
    box.querySelectorAll("[data-gd]").forEach((b) => b.onclick = () => { haptic(); cur = b.dataset.gd; draw(box); b.scrollIntoView?.({ inline: "center", block: "nearest" }); });
    box.querySelectorAll("[data-copy]").forEach((b) => b.onclick = async () => {
      haptic();
      try { await navigator.clipboard.writeText(b.dataset.copy); } catch (e) {
        const ta = document.createElement("textarea"); ta.value = b.dataset.copy; document.body.appendChild(ta); ta.select();
        try { document.execCommand("copy"); } catch (_) {} ta.remove();
      }
      toast(ru ? "Скопировано — вставьте в чат с ботом" : "Nusxalandi — bot chatiga qo'ying");
    });
  };
  openSheet(`<div class="sheet-title">📖 ${ru ? "Как писать боту" : "Botga qanday yozish"}</div>
    <div class="muted gd-sub">${ru ? "Пишите или говорите боту обычными словами. Нажмите на пример, чтобы скопировать." : "Botga oddiy so'zlar bilan yozing yoki gapiring. Nusxalash uchun misolga bosing."}</div>
    <div class="gd-tabs" id="gd-tabs"></div><div id="gd-body"></div>
    <button class="btn" id="gd-chat" style="margin-top:14px">${ru ? "✍️ Перейти в чат с ботом" : "✍️ Bot chatiga o'tish"}</button>`, (box) => {
    draw(box);
    box.querySelector(".gd-tab.on")?.scrollIntoView?.({ inline: "center", block: "nearest" });
    box.querySelector("#gd-chat").onclick = () => { haptic(); if (tg?.close) tg.close(); else closeSheet(); };
  });
}
document.addEventListener("click", (e) => {
  const b = e.target.closest?.("[data-guide]"); if (!b) return;
  e.stopPropagation(); haptic(); openGuide(b.dataset.guide);
});

// "You can also do this from the chat": examples of bot phrases, shown under goals and debts until dismissed.
function chatHint(kind, goalName) {
  if (localStorage.getItem("hint_" + kind) === "off") return "";
  const n = esc(goalWord(goalName));
  const ex = kind === "goals"
    ? (S.lang === "ru" ? [`отложил 100к на ${n}`, `коплю на ${n} 50 тысяч`] : [`${n} uchun 100k yig'dim`, `${n} uchun 50 ming jamg'ardim`])
    : (S.lang === "ru" ? ["дал в долг Азизу 200к", "взял в долг у Сардора 1 млн", "Азиз вернул 50к"] : ["qarzga berdim Aziz 200k", "qarz oldim Sardor 1 mln", "Aziz qarzni qaytardi 50k"]);
  return `<div class="chat-hint" data-hint="${kind}"><button class="x" data-hint-x="${kind}" aria-label="close">✕</button>
    <b>💬 ${L("hint_title")}</b><span>${L(kind === "goals" ? "hint_goals" : "hint_debts")}</span>
    <div class="hint-ex">${ex.map((e) => `<code>${e}</code>`).join("")}</div><small>🎤 ${L("hint_voice")} · <a data-guide="${kind}">${S.lang === "ru" ? "все подсказки" : "barcha maslahatlar"}</a></small></div>`;
}
function bindChatHint(box) {
  box.querySelectorAll("[data-hint-x]").forEach((b) => b.onclick = (e) => {
    e.stopPropagation(); localStorage.setItem("hint_" + b.dataset.hintX, "off"); b.closest(".chat-hint").remove();
  });
}

async function renderGoals(box) {
  const d = await loadGoals();
  if (!d.goals.length) {
    box.innerHTML = `<div class="empty-card"><div style="font-size:42px">🎯</div><div class="muted">${L("goals_empty")}</div>
      <button class="btn" id="g-new" style="margin-top:14px">${L("new_goal")}</button></div>`;
    $("#g-new").onclick = () => openGoalSheet(null); return;
  }
  box.innerHTML = d.goals.map((g) => {
    const left = g.deadline ? daysTo(g.deadline) : null;
    const remain = Math.max(0, g.target - g.saved);
    const months = left && left > 0 ? Math.max(1, Math.ceil(left / 30.4)) : 0;
    const meta = g.saved >= g.target ? L("goal_done") : left === null ? "" : left < 0 ? L("goal_overdue") :
      `${L("goal_days_left", { n: left })}${months && remain ? " · " + L("goal_per_month", { a: money(remain / months, g.currency) }) : ""}`;
    return `<div class="goal-card" data-goal="${g.id}" style="--gc:${g.color}">
      <div class="goal-top"><div class="goal-ico">${esc(g.icon)}</div><div class="grow"><b>${esc(g.name)}</b>
        <span>${L("goal_saved_of", { a: money(g.saved, g.currency), b: money(g.target, g.currency) })}</span></div><div class="goal-pct">${g.progress}%</div></div>
      <div class="goal-bar"><i style="width:${g.progress}%"></i></div>
      ${meta ? `<div class="goal-meta">${meta}${g.deadline ? ` · ${dmy(g.deadline)}` : ""}</div>` : ""}</div>`;
  }).join("") + `<button class="btn ghost" id="g-new" style="margin-top:4px">＋ ${L("new_goal")}</button>` + chatHint("goals", d.goals[0].name);
  $("#g-new").onclick = () => openGoalSheet(null);
  bindChatHint(box);
  box.querySelectorAll("[data-goal]").forEach((el) => el.onclick = () => openGoalDetail(d.goals.find((g) => g.id == el.dataset.goal)));
}

function openGoalSheet(goal) {
  const st = goal ? { ...goal } : { icon: "🎯", name: "", target: "", currency: "UZS", deadline: "", color: GOAL_COLORS[0] };
  openSheet("", (root) => {
    root.innerHTML = `<div class="sheet-title">${goal ? L("goal_edit") : L("new_goal")}</div>
      <div class="f-label up">${L("goal_icon")}</div>
      <div class="icon-row"><div class="icon-big" id="g-ico">${esc(st.icon)}</div><input class="field" id="g-emoji" placeholder="${L("goal_emoji_ph")}" maxlength="4"></div>
      <div class="icon-grid" id="g-icons">${GOAL_ICONS.map((i) => `<button data-i="${i}" class="${i === st.icon ? "on" : ""}">${i}</button>`).join("")}</div>
      <div class="f-label">${L("goal_name")}</div><input class="field" id="g-name" maxlength="64" placeholder="${L("goal_name_ph")}" value="${esc(st.name)}">
      <div class="two"><div><div class="f-label">${L("goal_target")}</div><input class="field" id="g-target" inputmode="decimal" placeholder="0" value="${st.target ? fmt(st.target) : ""}"></div>
        <div><div class="f-label">${L("goal_currency")}</div><select class="field" id="g-cur">${CURS.map((c) => `<option ${c === st.currency ? "selected" : ""}>${c}</option>`).join("")}</select></div></div>
      <div class="f-label">${L("goal_date")}</div>${dateField("g-date", st.deadline || "", { min: todayISO(), clear: true })}
      <div class="f-label">${L("goal_color")}</div>
      <div class="color-row" id="g-colors">${GOAL_COLORS.map((c) => `<button data-c="${c}" class="${c === st.color ? "on" : ""}" style="background:linear-gradient(135deg, ${c}, ${c}AA)"></button>`).join("")}</div>
      <button class="btn" id="g-save" disabled>${goal ? L("save") : L("goal_create")}</button>`;
    const check = () => { $("#g-save", root).disabled = !($("#g-name", root).value.trim() && numVal($("#g-target", root)) > 0); };
    bindNum($("#g-target", root));
    ["input", "change"].forEach((ev) => { $("#g-name", root).addEventListener(ev, check); $("#g-target", root).addEventListener(ev, check); });
    check();
    const setIcon = (i) => { st.icon = i; $("#g-ico", root).textContent = i; root.querySelectorAll("#g-icons [data-i]").forEach((b) => b.classList.toggle("on", b.dataset.i === i)); };
    $("#g-icons", root).onclick = (e) => { const b = e.target.closest("[data-i]"); if (b) { haptic(); setIcon(b.dataset.i); } };
    $("#g-emoji", root).oninput = (e) => { const v = e.target.value.trim(); if (v) setIcon(v); };
    $("#g-colors", root).onclick = (e) => { const b = e.target.closest("[data-c]"); if (!b) return; haptic(); st.color = b.dataset.c; root.querySelectorAll("#g-colors [data-c]").forEach((x) => x.classList.toggle("on", x === b)); };
    $("#g-save", root).onclick = async () => {
      const btn = $("#g-save", root); btn.disabled = true;
      const body = { name: $("#g-name", root).value.trim(), icon: st.icon, color: st.color, target: numVal($("#g-target", root)),
        currency: $("#g-cur", root).value, deadline: $("#g-date", root).value || null };
      try { await api(goal ? `/api/goals/${goal.id}` : "/api/goals", { method: goal ? "PUT" : "POST", json: body });
        tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); closeSheet(); go("goals"); }
      catch (e) { btn.disabled = false; toast("Error"); }
    };
  });
}

function openGoalDetail(g) {
  openSheet("", (root) => {
    root.innerHTML = `<div class="goal-card big" style="--gc:${g.color}">
        <div class="goal-top"><div class="goal-ico">${esc(g.icon)}</div><div class="grow"><b>${esc(g.name)}</b><span>${g.deadline ? dmy(g.deadline) : ""}</span></div><div class="goal-pct">${g.progress}%</div></div>
        <div class="goal-sum">${money(g.saved, g.currency)}</div><div class="goal-meta">${L("goal_saved_of", { a: "", b: money(g.target, g.currency) }).trim()}</div>
        <div class="goal-bar"><i style="width:${g.progress}%"></i></div></div>
      <div class="two" style="margin-top:12px"><button class="btn" id="gd-add">＋ ${L("goal_add_money")}</button><button class="btn ghost" id="gd-take" ${g.saved > 0 ? "" : "disabled"}>− ${L("goal_take")}</button></div>
      <div class="two" style="margin-top:8px"><button class="btn ghost" id="gd-edit">✏️ ${L("goal_edit")}</button><button class="btn danger" id="gd-del">${L("delete")}</button></div>`;
    $("#gd-add", root).onclick = () => openMoveSheet({ title: `${g.icon} ${L("goal_add_money")}`, cur: g.currency, accLabel: L("from_card"), url: `/api/goals/${g.id}/move`, after: "goals" });
    $("#gd-take", root).onclick = () => openMoveSheet({ title: `${g.icon} ${L("goal_take")}`, cur: g.currency, accLabel: L("to_card"), url: `/api/goals/${g.id}/move`, withdraw: true, max: g.saved, after: "goals" });
    $("#gd-edit", root).onclick = () => openGoalSheet(g);
    $("#gd-del", root).onclick = async () => { if (!(await confirmDialog(L("goal_delete_confirm")))) return; await api(`/api/goals/${g.id}`, { method: "DELETE" }); closeSheet(); go("goals"); };
  });
}

function openMoveSheet(o) {
  openSheet("", (root) => {
    root.innerHTML = `<div class="sheet-title">${esc(o.title)}</div>
      <div class="f-label">${L("amount")}${o.cur !== "UZS" ? ", " + o.cur : ""}</div>
      <input class="field big-num" id="m-amt" inputmode="decimal" placeholder="0" value="${o.preset ? fmt(o.preset) : ""}">
      <div class="f-label">${o.accLabel}</div><select class="field" id="m-acc">${accOptions(defAcc(), true)}</select>
      <button class="btn" id="m-save">${L("save")}</button>`;
    bindNum($("#m-amt", root)); setTimeout(() => $("#m-amt", root)?.focus(), 250);
    $("#m-save", root).onclick = async () => {
      const amount = numVal($("#m-amt", root)); if (!amount) { toast(L("enter_amount")); return; }
      if (o.max !== undefined && amount > o.max + 0.005) { toast(L("goal_more_than_saved")); return; }
      const btn = $("#m-save", root); btn.disabled = true;
      try {
        const r = await api(o.url, { method: "POST", json: { amount, account_id: +$("#m-acc", root).value || null, withdraw: !!o.withdraw } });
        tg?.HapticFeedback?.notificationOccurred?.("success"); toast(r?.closed ? "🎉 " + L("saved") : L("saved")); closeSheet(); go(o.after);
      } catch (e) { btn.disabled = false; toast("Error"); }
    };
  });
}

async function renderDebts(box) {
  const d = await loadGoals();
  const owe = d.debts.filter((x) => x.direction === "owe"), lent = d.debts.filter((x) => x.direction === "lent");
  const row = (x) => {
    const left = x.due ? daysTo(x.due) : null;
    const badge = x.closed ? "" : left === null ? "" : left < 0 ? `<span class="due late">${L("goal_overdue")}</span>` : left <= 3 ? `<span class="due soon">${L("debt_due", { d: dmy(x.due) })}</span>` : `<span class="due">${L("debt_due", { d: dmy(x.due) })}</span>`;
    return `<div class="row link debt" data-debt="${x.id}"><div class="ico avatar-s ${x.direction}">${esc((x.person || "?").slice(0, 1).toUpperCase())}</div>
      <div class="grow"><div class="title">${esc(x.person)} ${badge}</div>${x.paid > 0 && !x.closed ? `<div class="goal-bar thin"><i style="width:${x.progress}%"></i></div>` : x.note ? `<div class="sub">${esc(x.note)}</div>` : ""}</div>
      <div style="text-align:right"><div class="amt ${x.direction === "lent" ? "pos" : "neg"}">${money(x.closed ? x.total : x.left, x.currency)}</div>${x.paid > 0 && !x.closed ? `<div class="sub">${L("debt_left")}</div>` : ""}</div></div>`;
  };
  const sumUZS = (list) => list.reduce((t, x) => t + (x.currency === "UZS" ? x.left : 0), 0);
  const section = (title, list, cls) => list.length ? `<div class="section-title">${title} <span class="${cls}" style="letter-spacing:0">${list.some((x) => x.currency !== "UZS") ? "" : money(sumUZS(list), "UZS")}</span></div><div class="card">${list.map(row).join("")}</div>` : "";
  box.innerHTML = (d.debts.length ? section(L("i_owe"), owe, "neg") + section(L("owed_me"), lent, "pos")
      : `<div class="empty-card"><div style="font-size:42px">🤝</div><div class="muted">${L("debts_empty")}</div></div>`)
    + `<button class="btn ghost" id="d-new" style="margin-top:12px">＋ ${L("add_debt")}</button>` + chatHint("debts")
    + (d.closed_debts.length ? `<details class="closed"><summary>${L("closed_debts")} (${d.closed_debts.length})</summary><div class="card">${d.closed_debts.map(row).join("")}</div></details>` : "");
  $("#d-new").onclick = () => openDebtSheet(null);
  bindChatHint(box);
  box.querySelectorAll("[data-debt]").forEach((el) => el.onclick = () => openDebtDetail([...d.debts, ...d.closed_debts].find((x) => x.id == el.dataset.debt)));
}

function openDebtSheet(debt, dir = "owe") {
  const st = { direction: debt?.direction || dir, interest: !!debt?.interest };
  let first = !!debt;
  openSheet("", (root) => {
    const draw = () => {
      const keep = {}; root.querySelectorAll("[data-keep]").forEach((el) => keep[el.id] = el.value);
      root.innerHTML = `<div class="sheet-title">${debt ? L("edit_debt") : L("add_debt")}</div>
        <div class="seg" id="d-dir"><button data-d="owe" class="${st.direction === "owe" ? "on" : ""}">${L("i_owe")}</button><button data-d="lent" class="${st.direction === "lent" ? "on" : ""}">${L("owed_me")}</button></div>
        <div class="f-label">${st.direction === "owe" ? L("creditor") : L("debtor")}</div><input class="field" id="d-person" data-keep maxlength="64" placeholder="${L("person_ph")}">
        <div class="two"><div><div class="f-label">${L("amount")}</div><input class="field" id="d-amt" data-keep inputmode="decimal" placeholder="0"></div>
          <div><div class="f-label">${L("goal_currency")}</div><select class="field" id="d-cur" data-keep>${CURS.map((c) => `<option>${c}</option>`).join("")}</select></div></div>
        <div class="f-label">${st.direction === "owe" ? L("credit_to") : L("debit_from")}</div>
        <select class="field" id="d-acc" data-keep><option value="">${L("choose_acc")}</option>${accOptions(null, false)}</select>
        <div class="toggle-row"><span>${L("add_interest")}</span><div class="switch ${st.interest ? "on" : ""}" id="d-int-sw"></div></div>
        ${st.interest ? `<div class="f-label">${L("interest")}</div><input class="field" id="d-int" data-keep inputmode="decimal" placeholder="0">` : ""}
        <div class="f-label">${L("due_date")}</div>${dateField("d-due", "", { clear: true, keep: true })}
        <div class="f-label">${L("comment")}</div><textarea class="field" id="d-note" data-keep rows="2" maxlength="300" placeholder="${L("note_ph")}"></textarea>
        <button class="btn" id="d-save" disabled>${debt ? L("save") : L("add_debt")}</button>`;
      if (first) {  // editing: fill in the debt once
        first = false;
        Object.assign(keep, { "d-person": debt.person, "d-amt": fmt(debt.amount), "d-cur": debt.currency, "d-acc": debt.account_id || "",
          "d-int": debt.interest ? fmt(debt.interest) : "", "d-due": debt.due || "", "d-note": debt.note || "" });
      }
      Object.entries(keep).forEach(([id, v]) => { const el = root.querySelector("#" + id); if (el) el.value = v; });
      refreshDateBtns(root);
      bindNum($("#d-amt", root)); if (st.interest) bindNum($("#d-int", root));
      const check = () => { $("#d-save", root).disabled = !($("#d-person", root).value.trim() && numVal($("#d-amt", root)) > 0); };
      ["input", "change"].forEach((ev) => { $("#d-person", root).addEventListener(ev, check); $("#d-amt", root).addEventListener(ev, check); }); check();
      $("#d-dir", root).onclick = (e) => { const b = e.target.closest("[data-d]"); if (b && b.dataset.d !== st.direction) { st.direction = b.dataset.d; haptic(); draw(); } };
      $("#d-int-sw", root).onclick = () => { st.interest = !st.interest; haptic(); draw(); };
      $("#d-save", root).onclick = async () => {
        const btn = $("#d-save", root); btn.disabled = true;
        const body = { direction: st.direction, person: $("#d-person", root).value.trim(), amount: numVal($("#d-amt", root)),
          interest: st.interest ? numVal($("#d-int", root)) : 0, currency: $("#d-cur", root).value, account_id: +$("#d-acc", root).value || null,
          due: $("#d-due", root).value || null, note: $("#d-note", root).value.trim() };
        try { await api(debt ? `/api/debts/${debt.id}` : "/api/debts", { method: debt ? "PUT" : "POST", json: body }); tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); closeSheet(); go("debts"); }
        catch (e) { btn.disabled = false; toast("Error"); }
      };
    };
    draw();
  });
}

function openDebtDetail(x) {
  openSheet("", (root) => {
    const acc = S.accs[x.account_id];
    root.innerHTML = `<div class="debt-head"><div class="ico avatar-s big ${x.direction}">${esc((x.person || "?").slice(0, 1).toUpperCase())}</div>
        <div><div class="sheet-title" style="margin:0">${esc(x.person)}</div><div class="muted">${x.direction === "owe" ? L("i_owe") : L("owed_me")}${x.due ? " · " + L("debt_due", { d: dmy(x.due) }) : ""}</div></div></div>
      <div class="card"><div class="row"><div class="grow">${L("amount")}</div><b>${money(x.amount, x.currency)}</b></div>
        ${x.interest ? `<div class="row"><div class="grow">${L("total_with_interest")}</div><b>${money(x.total, x.currency)}</b></div>` : ""}
        ${x.paid ? `<div class="row"><div class="grow">${x.direction === "owe" ? L("debt_pay") : L("debt_got")}</div><b>${money(x.paid, x.currency)}</b></div>` : ""}
        <div class="row"><div class="grow">${L("debt_left")}</div><b class="${x.direction === "lent" ? "pos" : "neg"}">${money(x.left, x.currency)}</b></div>
        ${acc ? `<div class="row"><div class="grow muted">${x.direction === "owe" ? L("credit_to") : L("debit_from")}</div><span>${esc(acc.name)}</span></div>` : ""}
        <div class="row link" id="dd-note"><div class="grow ${x.note ? "" : "muted"}">💬 ${x.note ? esc(x.note) : L("add_comment")}</div><span class="muted">✏️</span></div></div>
      <div class="goal-bar" style="margin:12px 4px"><i style="width:${x.progress}%;background:var(--primary)"></i></div>
      ${x.closed ? "" : `<button class="btn" id="dd-pay">${x.direction === "owe" ? L("debt_pay") : L("debt_got")}</button>
      <div class="two" style="margin-top:8px"><button class="btn ghost" id="dd-close">✓ ${L("debt_close")}</button><button class="btn danger" id="dd-del">${L("delete")}</button></div>`}
      ${x.closed ? `<button class="btn danger" id="dd-del">${L("delete")}</button>` : ""}
      <button class="btn ghost" id="dd-edit" style="margin-top:8px">✏️ ${L("edit")}</button>`;
    $("#dd-edit", root).onclick = () => openDebtSheet(x);
    $("#dd-note", root).onclick = () => { openDebtSheet(x); setTimeout(() => $("#d-note")?.focus(), 250); };
    $("#dd-pay", root) && ($("#dd-pay", root).onclick = () => openMoveSheet({ title: `${x.person}: ${x.direction === "owe" ? L("debt_pay") : L("debt_got")}`, cur: x.currency,
      accLabel: x.direction === "owe" ? L("from_card") : L("to_card"), url: `/api/debts/${x.id}/pay`, preset: x.currency === "UZS" ? x.left : 0, after: "debts" }));
    $("#dd-close", root) && ($("#dd-close", root).onclick = async () => { await api(`/api/debts/${x.id}/close`, { method: "POST" }); toast(L("saved")); closeSheet(); go("debts"); });
    $("#dd-del", root).onclick = async () => { if (!(await confirmDialog(L("debt_delete_confirm")))) return; await api(`/api/debts/${x.id}`, { method: "DELETE" }); closeSheet(); go("debts"); };
  });
}

async function loadOverview() {  // small values under the Goals / Debts buttons
  try {
    const o = await api("/api/goals/overview");
    const g = $("#ov-goals"), d = $("#ov-debts"); if (!g || !d) return;
    if (o.goals) g.textContent = hidden() ? "•••" : (o.target ? Math.min(100, Math.round(o.saved / o.target * 100)) : 0) + "%";
    if (o.owe || o.lent) {
      const net = o.lent - o.owe;
      d.textContent = hidden() ? "•••" : (net >= 0 ? "+" : "−") + short(Math.abs(net));
      d.className = "act-val " + (net >= 0 ? "pos" : "neg");
    }
  } catch (e) {}
}

/* ---------------- Report ---------------- */
async function renderReport() {
  const v = $("#view");
  const now = new Date();
  S.reportMonth ||= { y: now.getFullYear(), m: now.getMonth() + 1 };
  const { y, m } = S.reportMonth;
  const key = `${y}-${String(m).padStart(2, "0")}`;
  const r = await api(`/api/report?month=${key}`);
  const isCurrent = y === now.getFullYear() && m === now.getMonth() + 1;
  const rows = r.by_category[S.reportKind];
  const kindTotal = S.reportKind === "expense" ? r.expense : r.income;
  const big = r.biggest ? catOf(r.biggest.category_id) : null;
  v.innerHTML = `
    <div class="month-switch">
      <button id="m-prev"><svg viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6"/></svg></button>
      <b>${MONTHS[S.lang][m - 1]} ${y}</b>
      <button id="m-next" ${isCurrent ? 'style="visibility:hidden"' : ""}><svg viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></button>
    </div>
    <div class="total-big"><div class="muted">${L("spent_in")}</div><div class="big">${fmt(r.expense)} <small class="muted" style="font-size:18px">${L("currency")}</small></div>
      <div class="pos">${L("income_label")}: +${fmt(r.income)}</div></div>
    ${r.count ? `
    <div class="section-title">${L("highlights")}</div>
    <div class="card">
      ${r.biggest ? `<div class="row"><div class="ico" style="background:${big.color}22">${big.icon}</div><div class="grow">${L("biggest")} — <b>${esc(r.biggest.description || big.name)}</b>: ${short(r.biggest.amount)} (${r.expense ? Math.round(r.biggest.amount * 100 / r.expense) : 0}%)</div></div>` : ""}
      ${isCurrent && r.expense ? `<div class="row"><div class="ico" style="background:var(--primary-soft)">📈</div><div class="grow">${L("forecast", { x: short(r.forecast) })}</div></div>` : ""}
    </div>
    ${isCurrent ? `<div class="card pad tip" id="tip"><div class="ico">✨</div><div class="grow"><div class="muted" style="font-size:13px">${L("tip")}</div><div id="tip-text"><div class="spinner" style="border-color:var(--primary-soft);border-top-color:var(--primary);margin-top:6px"></div></div>
      <button class="tip-ask" id="tip-ask">🧠 ${S.lang === "ru" ? "Спросить советника" : "Maslahatchidan so'rash"}${S.me.user.pro ? "" : ` <span class="xl-pro">PRO</span>`}</button></div></div>` : ""}
    <div class="seg" id="r-kind"><button data-k="expense" class="${S.reportKind === "expense" ? "on" : ""}">${L("expense")}</button><button data-k="income" class="${S.reportKind === "income" ? "on" : ""}">${L("income")}</button></div>
    <div class="card">${rows.length ? rows.map((row) => { const c = catOf(row.category_id); return `
      <div class="row"><div class="ico" style="background:${c.color}22">${c.icon}</div><div class="grow">
        <div style="display:flex;justify-content:space-between"><span class="title">${esc(c.name)}</span><b>${fmt(row.amount)}</b></div>
        <div class="bar"><i style="width:${kindTotal ? row.amount * 100 / kindTotal : 0}%;background:${c.color}"></i></div>
        <div class="sub">${row.count} · ${row.pct}%</div></div></div>`; }).join("") : `<div class="empty">—</div>`}</div>
    ${famPeople().length > 1 && (r.by_author || []).length ? whoBlock(r) : ""}
    ${r.budgets.length ? `<div class="section-title">${L("budgets")}</div><div class="card">${budgetRows(r.budgets)}</div>` : ""}
    <div class="section-title">${L("running")}</div>
    <div class="card pad"><div class="legend"><span><i></i>${L("this_month_l")}</span>${isCurrent ? `<span><i class="dash"></i>${L("forecast_l")}</span>` : ""}</div>${runningChart(r, isCurrent)}</div>
    <div class="section-title">${L("by_day")}</div>
    <div class="card pad">${dayBars(r)}</div>` : `<div class="empty">${L("no_entries")}</div>`}`;
  $("#m-prev").onclick = () => { S.reportMonth = m === 1 ? { y: y - 1, m: 12 } : { y, m: m - 1 }; renderReport(); };
  $("#m-next").onclick = () => { S.reportMonth = m === 12 ? { y: y + 1, m: 1 } : { y, m: m + 1 }; renderReport(); };
  $("#r-kind")?.addEventListener("click", (e) => { const b = e.target.closest("[data-k]"); if (b) { S.reportKind = b.dataset.k; renderReport(); } });
  document.querySelectorAll("[data-who-go]").forEach((el) => el.onclick = () => { HF.who = +el.dataset.whoGo; HF.kind = S.reportKind === "income" ? "income" : "expense"; go("history"); });
  if (r.count) bindReportCharts(r);
  if ($("#tip-ask")) $("#tip-ask").onclick = () => { haptic(); S.me.user.pro ? openAdvisor() : openPro(); };
  if ($("#tip")) api(`/api/tip?month=${key}`).then((t) => { const el = $("#tip-text"); if (el) el.textContent = t.tip || L("no_tip"); }).catch(() => { const el = $("#tip-text"); if (el) el.textContent = L("no_tip"); });
}

function budgetRows(list) {
  return list.map((b) => {
    const c = b.category_id ? catOf(b.category_id) : { icon: "🎯", name: L("limit_total"), color: "#6C47FF" };
    const pct = Math.min(100, b.spent * 100 / b.limit); const over = b.spent > b.limit;
    return `<div class="row"><div class="ico" style="background:${c.color}22">${c.icon}</div><div class="grow">
      <div style="display:flex;justify-content:space-between"><span class="title">${esc(c.name)}</span><span>${short(b.spent)} / ${short(b.limit)}</span></div>
      <div class="bar"><i style="width:${pct}%;background:${over ? "var(--red)" : pct > 80 ? "var(--accent)" : "var(--green)"}"></i></div>
      <div class="sub ${over ? "neg" : ""}">${over ? L("over") + " " + fmt(b.spent - b.limit) : L("left") + " " + fmt(b.limit - b.spent)}</div></div></div>`;
  }).join("");
}

/* ---------- Report charts: plain SVG at a fixed viewBox (no stretching), tap/hover shows the exact value ---------- */
const axisShort = (n) => {
  if (!n) return "0";
  const ru = S.lang === "ru";
  if (n >= 1e6) return String(+(n / 1e6).toFixed(n % 1e6 ? 1 : 0)).replace(".", ",") + (ru ? " млн" : " mln");
  if (n >= 1e3) return Math.round(n / 1e3) + (ru ? " тыс" : " ming");
  return String(n);
};
function niceMax(v) {
  if (v <= 0) return 1000;
  const p = Math.pow(10, Math.floor(Math.log10(v))); const f = v / p;
  return ([1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find((x) => f <= x) || 10) * p;
}
const dayDate = (d) => `${String(d).padStart(2, "0")}.${String(S.reportMonth?.m || new Date().getMonth() + 1).padStart(2, "0")}`;

function runningChart(r, isCurrent) {
  const W = 340, H = 190, P = { l: 52, r: 14, t: 22, b: 24 };
  let acc = 0; const pts = r.by_day.slice(0, r.elapsed || r.days).map((d) => (acc += d.expense));
  const top = niceMax(Math.max(acc, isCurrent ? r.forecast : 0) * 1.05);
  const x = (d) => P.l + (d - 1) / Math.max(r.days - 1, 1) * (W - P.l - P.r);
  const yv = (v) => H - P.b - v / top * (H - P.t - P.b);
  const grid = [0, top / 2, top].map((t) => `<line class="grid" x1="${P.l}" x2="${W - P.r}" y1="${yv(t)}" y2="${yv(t)}"/><text class="ax" x="${P.l - 8}" y="${yv(t) + 4}" text-anchor="end">${axisShort(t)}</text>`).join("");
  const days = [1, 8, 15, 22, r.days].map((d) => `<text class="ax" x="${x(d)}" y="${H - 6}" text-anchor="middle">${d}</text>`).join("");
  const line = pts.map((v, i) => `${i ? "L" : "M"}${x(i + 1).toFixed(1)},${yv(v).toFixed(1)}`).join("");
  const area = pts.length ? `${line}L${x(pts.length).toFixed(1)},${yv(0)}L${x(1)},${yv(0)}Z` : "";
  const last = pts.length, lx = x(last || 1), ly = yv(acc);
  const fc = isCurrent && last && last < r.days ? `<line class="fc" x1="${lx}" y1="${ly}" x2="${x(r.days)}" y2="${yv(r.forecast)}"/>
    <circle class="fc-dot" cx="${x(r.days)}" cy="${yv(r.forecast)}" r="4"/>
    <text class="lbl fc-l" x="${x(r.days)}" y="${yv(r.forecast) - 9}" text-anchor="end">~${axisShort(r.forecast)}</text>` : "";
  const nowLbl = last ? `<text class="lbl" x="${Math.min(lx, W - P.r - 30)}" y="${ly - 10}" text-anchor="middle">${axisShort(acc)}</text>` : "";
  return `<div class="chart-wrap" data-chart="run"><svg class="chart2" viewBox="0 0 ${W} ${H}" role="img" aria-label="${L("running")}">
    <defs><linearGradient id="rg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color:var(--primary);stop-opacity:.25"/><stop offset="1" style="stop-color:var(--primary);stop-opacity:0"/></linearGradient></defs>
    ${grid}${days}<path class="area" d="${area}"/><path class="ln" d="${line}"/>${fc}
    ${last ? `<circle class="now-dot" cx="${lx}" cy="${ly}" r="5"/>` : ""}${nowLbl}
    <g class="hover" style="display:none"><line class="cross" y1="${P.t - 6}" y2="${H - P.b}"/><circle class="hdot" r="5"/></g>
    <rect class="hit" x="${P.l}" y="0" width="${W - P.l - P.r}" height="${H}"/></svg><div class="chart-tip"></div></div>`;
}

function dayBars(r) {
  const W = 340, H = 170, P = { l: 52, r: 14, t: 16, b: 24 };
  const vals = r.by_day.map((d) => d.expense);
  const top = niceMax(Math.max(...vals, 1));
  const avg = r.elapsed ? r.expense / r.elapsed : 0;
  const slot = (W - P.l - P.r) / r.days, bw = Math.max(3, Math.min(14, slot - 2));
  const cx = (i) => P.l + slot * i + slot / 2;
  const yv = (v) => H - P.b - v / top * (H - P.t - P.b);
  const today = r.elapsed && r.elapsed < r.days ? r.elapsed : 0;
  const bars = vals.map((v, i) => {
    if (!v) return `<rect class="stub" x="${(cx(i) - bw / 2).toFixed(1)}" y="${H - P.b - 2}" width="${bw.toFixed(1)}" height="2" rx="1"/>`;
    const y = yv(v), h = H - P.b - y, rr = Math.min(4, bw / 2, h);
    const x0 = cx(i) - bw / 2, x1 = cx(i) + bw / 2, b = H - P.b;
    const d = `M${x0.toFixed(1)},${b}V${(y + rr).toFixed(1)}Q${x0.toFixed(1)},${y.toFixed(1)} ${(x0 + rr).toFixed(1)},${y.toFixed(1)}H${(x1 - rr).toFixed(1)}Q${x1.toFixed(1)},${y.toFixed(1)} ${x1.toFixed(1)},${(y + rr).toFixed(1)}V${b}Z`;
    return `<path class="bar${i + 1 === today ? " today" : ""}" d="${d}"/>`;
  }).join("");
  const grid = [0, top / 2, top].map((t) => `<line class="grid" x1="${P.l}" x2="${W - P.r}" y1="${yv(t)}" y2="${yv(t)}"/><text class="ax" x="${P.l - 8}" y="${yv(t) + 4}" text-anchor="end">${axisShort(t)}</text>`).join("");
  const avgLine = avg ? `<line class="avg" x1="${P.l}" x2="${W - P.r}" y1="${yv(avg)}" y2="${yv(avg)}"/><text class="lbl avg-l" x="${W - P.r}" y="${yv(avg) - 5}" text-anchor="end">${L("avg")} ${axisShort(Math.round(avg))}</text>` : "";
  const labels = [1, 8, 15, 22, r.days].map((d) => `<text class="ax" x="${cx(d - 1)}" y="${H - 6}" text-anchor="middle">${d}</text>`).join("");
  return `<div class="chart-wrap" data-chart="bars"><svg class="chart2" viewBox="0 0 ${W} ${H}" role="img" aria-label="${L("by_day")}">
    ${grid}${bars}${avgLine}${labels}
    <g class="hover" style="display:none"><rect class="hbar" rx="4"/></g>
    <rect class="hit" x="${P.l}" y="0" width="${W - P.l - P.r}" height="${H}"/></svg><div class="chart-tip"></div></div>`;
}

function bindReportCharts(r) {
  const W = 340;
  document.querySelectorAll(".chart-wrap").forEach((wrap) => {
    const svg = wrap.querySelector("svg"), tip = wrap.querySelector(".chart-tip"), hov = wrap.querySelector(".hover"), hit = wrap.querySelector(".hit");
    const kind = wrap.dataset.chart;
    const n = kind === "run" ? (r.elapsed || r.days) : r.days;
    const l = +hit.getAttribute("x"), w = +hit.getAttribute("width");
    let acc = 0; const cum = r.by_day.map((d) => (acc += d.expense));
    const show = (ev) => {
      const box = svg.getBoundingClientRect(); const scale = box.width / W;
      const px = (ev.clientX - box.left) / scale;
      let i = kind === "run" ? Math.round((px - l) / w * (r.days - 1)) : Math.floor((px - l) / w * r.days);
      i = Math.max(0, Math.min(n - 1, i));
      const day = i + 1, d = r.by_day[i];
      let hx, hy;
      if (kind === "run") {
        const P = { t: 22, b: 24 }, H = 190;
        const top = niceMax(Math.max(cum[(r.elapsed || r.days) - 1] || 0, r.elapsed && r.elapsed < r.days ? r.forecast : 0) * 1.05);
        hx = l + i / Math.max(r.days - 1, 1) * w; hy = H - P.b - cum[i] / top * (H - P.t - P.b);
        hov.querySelector(".cross").setAttribute("x1", hx); hov.querySelector(".cross").setAttribute("x2", hx);
        const c = hov.querySelector(".hdot"); c.setAttribute("cx", hx); c.setAttribute("cy", hy);
        tip.innerHTML = `<small>${dayDate(day)}</small><b>${fmt(cum[i])} ${L("currency")}</b><span>${d.expense ? "+" + fmt(d.expense) + " " + L("this_day") : L("no_spend")}</span>`;
      } else {
        const slot = w / r.days; hx = l + slot * i + slot / 2; hy = 30;
        const hb = hov.querySelector(".hbar"); hb.setAttribute("x", l + slot * i); hb.setAttribute("width", slot); hb.setAttribute("y", 8); hb.setAttribute("height", 170 - 8 - 24);
        tip.innerHTML = `<small>${dayDate(day)}</small><b>${d.expense ? fmt(d.expense) + " " + L("currency") : L("no_spend")}</b>`;
      }
      hov.style.display = "";
      tip.style.display = "block";
      const tx = hx * scale, tw = tip.offsetWidth;
      tip.style.left = Math.max(4, Math.min(box.width - tw - 4, tx - tw / 2)) + "px";
      tip.style.top = Math.max(0, hy * scale - tip.offsetHeight - 12) + "px";
    };
    const hide = () => { hov.style.display = "none"; tip.style.display = "none"; };
    hit.addEventListener("pointerdown", (e) => { show(e); haptic(); });
    hit.addEventListener("pointermove", show);
    hit.addEventListener("pointerleave", hide);
    svg.addEventListener("pointerup", (e) => { if (e.pointerType !== "mouse") setTimeout(hide, 1800); });
  });
}

/* ---------------- Profile ---------------- */
const lookSub = () => [L("th_" + (S.me.user.theme || "auto")), L("acc_" + (localStorage.getItem("accent") || "violet")), L("bg_" + (localStorage.getItem("bg") || "none"))].join(" · ");
function openLook() {
  const u = S.me.user;
  const cur = (k, d) => localStorage.getItem(k) || d;
  openSheet(`<div class="sheet-title">🎨 ${L("look")}</div>
    <div class="look-preview"><div class="lp-hero"><small>${L("spent_today")}</small><b>45 000 <span>${L("currency")}</span></b></div>
      <div class="lp-row"><span class="lp-ico">🛒</span><span class="grow">${L("acc_sample")}</span><b>−12 000</b></div></div>
    <div class="look-label">${L("theme")}</div>
    <div class="seg" id="lk-theme">${["auto", "light", "dark"].map((x) => `<button data-t="${x}" class="${(u.theme || "auto") === x ? "on" : ""}">${L("th_" + x)}</button>`).join("")}</div>
    <div class="look-label">${L("accent")}</div>
    <div class="accents" id="lk-accent">${Object.entries(ACCENTS).map(([k, c]) => `<button data-a="${k}" aria-label="${k}" style="background:${c}" class="${cur("accent", "violet") === k ? "on" : ""}"></button>`).join("")}</div>
    <div class="look-label">${L("bg")}</div>
    <div class="bgs" id="lk-bg">${Object.entries(BGS).map(([k, g]) => `<button data-b="${k}" aria-label="${k}" style="${g ? `background:${g}` : ""}" class="${cur("bg", "none") === k ? "on" : ""}">${bgAllowed(k) ? "" : `<span class="lock">🔒</span>`}</button>`).join("")}</div>
    ${S.me.user.pro ? "" : `<div class="muted" style="font-size:12px;margin:8px 2px 0">🔒 ${L("bg_pro_note")}</div>`}
    <button class="btn" id="lk-done" style="margin-top:16px">${L("done")}</button>`, (root) => {
    const upd = () => { const x = $("#p-look-sub"); if (x) x.textContent = lookSub(); const d = document.querySelector(".look-dot"); if (d) d.style.background = ACCENTS[cur("accent", "violet")]; };
    const pick = (sel, attr, fn) => $(sel, root).onclick = (e) => {
      const b = e.target.closest(`[${attr}]`); if (!b) return; haptic();
      $(sel, root).querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); fn(b); upd();
    };
    pick("#lk-accent", "data-a", (b) => { localStorage.setItem("accent", b.dataset.a); applyAccent(); });
    $("#lk-bg", root).onclick = (e) => {
      const b = e.target.closest("[data-b]"); if (!b) return; haptic();
      if (!bgAllowed(b.dataset.b)) { toast(L("pz_need")); setTimeout(openPro, 50); return; }
      $("#lk-bg", root).querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
      localStorage.setItem("bg", b.dataset.b); applyBg(); upd();
    };
    pick("#lk-theme", "data-t", (b) => { u.theme = b.dataset.t; applyTheme(); api("/api/settings", { method: "PATCH", json: { theme: u.theme } }).catch(() => {}); });
    $("#lk-done", root).onclick = closeSheet;
  });
}
let SUP_TIMER = null;
function openSupport() {
  document.getElementById("notice")?.classList.remove("show");
  openSheet(`<div class="adv-head"><div class="adv-ico" style="background:linear-gradient(135deg,#22C55E,#0EA5E9)">💬</div><div><div class="sheet-title" style="margin:0">${L("sup_title")}</div>
      <div class="muted" style="font-size:13px">${L("sup_hint")}</div></div></div>
    <div id="sup-log" class="adv-log sup-log"><div class="empty"><div class="spinner"></div></div></div>
    <form class="adv-input" id="sup-form" style="margin-top:10px"><textarea class="field" id="sup-in" rows="1" placeholder="${L("sup_ph")}" maxlength="3000"></textarea>
      <button class="btn" id="sup-send" aria-label="send">➤</button></form>`, (root) => {
    const log = $("#sup-log", root), input = $("#sup-in", root);
    let last = "";
    const time = (iso) => iso ? new Date(iso).toLocaleString(S.lang === "ru" ? "ru-RU" : "uz-UZ", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";
    const render = (msgs) => {
      const key = JSON.stringify(msgs.map((m) => m.id)); if (key === last) return;
      const atBottom = !last || log.scrollHeight - log.scrollTop - log.clientHeight < 60; last = key;
      log.innerHTML = `<div class="adv-msg bot">${L("sup_hello")}</div>` + msgs.map((m) =>
        `<div class="adv-msg ${m.admin ? "bot" : "me"}">${m.admin ? `<b class="sup-from">${m.text.startsWith("🤖 ") ? "💬 Pulim Hisobot support" : L("sup_team")}</b>` : ""}${esc(m.admin && m.text.startsWith("🤖 ") ? m.text.slice(3) : m.text).replace(/\n/g, "<br>")}<span class="sup-t">${time(m.at)}</span></div>`).join("");
      if (atBottom) log.scrollTop = log.scrollHeight;  // reading older messages: a new reply does not yank the list down
    };
    const load = async () => {
      if (!document.body.contains(log) || !document.body.classList.contains("sheet-open")) { clearInterval(SUP_TIMER); return; }
      try { const r = await api("/api/support"); if (!r.enabled) { log.innerHTML = `<div class="empty">${L("sup_off")}</div>`; $("#sup-form", root).style.display = "none"; return; } render(r.messages); } catch (e) {}
    };
    clearInterval(SUP_TIMER); load(); SUP_TIMER = setInterval(load, 6000);
    input.oninput = () => { input.style.height = "auto"; input.style.height = Math.min(120, input.scrollHeight) + "px"; };
    $("#sup-form", root).onsubmit = async (e) => {
      e.preventDefault(); const text = input.value.trim(); if (!text) return;
      const btn = $("#sup-send", root); btn.disabled = true;
      try {
        const r = await api("/api/support", { method: "POST", json: { text } }); input.value = ""; input.oninput(); haptic("medium"); last = ""; await load();
        if (r.ai) {  // the assistant answered: offer a person if it did not help
          log.insertAdjacentHTML("beforeend", `<button class="btn ghost sup-human" id="sup-human">👤 ${S.lang === "ru" ? "Не помогло? Связаться со специалистом" : "Yordam bermadimi? Mutaxassis bilan bog'lanish"}</button>`);
          log.scrollTop = log.scrollHeight;
          $("#sup-human", root).onclick = async (ev) => {
            ev.currentTarget.disabled = true;
            try { await api("/api/support", { method: "POST", json: { text: "__last__", human: true } }); ev.currentTarget.remove(); toast(L("sup_sent")); }
            catch (err2) { toast(L("sup_fail")); ev.currentTarget.disabled = false; }
          };
        } else toast(L("sup_sent"));
      }
      catch (err) { toast(L("sup_fail")); }
      btn.disabled = false;
    };
  });
}
const notifSub = (u) => [u.daily_report && `${L("daily_report")} ${u.report_time}`, u.weekly_report && L("weekly_report"), u.reminders && L("reminders")].filter(Boolean).join(" · ") || L("notif_off");
function openNotif() {
  const u = S.me.user;
  const sw = (k) => `<div class="switch ${u[k] ? "on" : ""}" data-sw="${k}"></div>`;
  const times = []; for (let h = 6; h <= 23; h++) for (const m of ["00", "30"]) times.push(`${String(h).padStart(2, "0")}:${m}`);
  if (!times.includes(u.report_time)) times.push(u.report_time);
  openSheet(`<div class="sheet-title">🔔 ${L("notif")}</div>
    <div class="card">
      <div class="row"><div class="ico" style="background:#F59E0B22">🔔</div><div class="grow">${L("daily_report")}</div>${sw("daily_report")}</div>
      <div class="row"><div class="ico" style="background:#F9731622">⏰</div><div class="grow">${L("report_time")}</div>
        <select class="inline-input" id="n-time" style="width:auto">${times.map((x) => `<option ${x === u.report_time ? "selected" : ""}>${x}</option>`).join("")}</select></div>
      <div class="row"><div class="ico" style="background:#3B82F622">🗓</div><div class="grow">${L("weekly_report")}</div>${sw("weekly_report")}</div>
      <div class="row"><div class="ico" style="background:#22C55E22">💬</div><div class="grow">${L("reminders")}</div>${sw("reminders")}</div>
    </div>
    <button class="btn ghost" id="n-close" style="margin-top:8px">${L("close")}</button>`, (root) => {
    const upd = () => { const x = $("#p-notif-sub"); if (x) x.textContent = notifSub(u); };
    root.querySelectorAll("[data-sw]").forEach((el) => el.onclick = async () => {
      const k = el.dataset.sw; u[k] = !u[k]; el.classList.toggle("on", u[k]); haptic(); upd();
      await api("/api/settings", { method: "PATCH", json: { [k]: u[k] } });
    });
    $("#n-time", root).onchange = async (e) => { u.report_time = e.target.value; upd(); await api("/api/settings", { method: "PATCH", json: { report_time: u.report_time } }); toast(L("saved")); };
    $("#n-close", root).onclick = closeSheet;
  });
}
// ---- avatars: drawn presets (m0..m7, f0..f7), Telegram photo, own photo, or initials ----
const AVA_N = 12;  // avatars/m0..m11.svg and f0..f11.svg (Avataaars, free for commercial use)
const avaImg = (key) => `<img src="/static/avatars/${key}.svg" alt="" loading="lazy">`;
function tgPhoto() { return tg?.initDataUnsafe?.user?.photo_url || ""; }
function avatarInner(u) {
  const a = u.avatar || "";
  if (a === "photo" && u.avatar_img) return `<img src="${u.avatar_img}" alt="">`;
  if (a === "tg" && tgPhoto()) return `<img src="${esc(tgPhoto())}" alt="" referrerpolicy="no-referrer">`;
  if (/^[mf]\d+$/.test(a)) return avaImg(a);
  return esc((u.first_name || "?").trim().slice(0, 2).toUpperCase());
}
function avaClass(u) { const a = u.avatar || ""; return (a === "photo" && u.avatar_img) || (a === "tg" && tgPhoto()) || /^[mf]\d+$/.test(a) ? " pic" : ""; }

function openAvatar() {
  const ru = S.lang === "ru", u = S.me.user;
  let tab = (u.avatar || "")[0] === "f" ? "f" : "m";
  const tile = (key, inner, cls = "") => `<button class="ava-opt${cls}${(u.avatar || "") === key ? " on" : ""}" data-ava="${key}">${inner}</button>`;
  const draw = () => {
    const grid = Array.from({ length: AVA_N }, (_, i) => tile(tab + i, avaImg(tab + i))).join("");
    const tp = tgPhoto();
    $("#sheet-body").innerHTML = `<div class="sheet-title">${ru ? "Фото профиля" : "Profil rasmi"}</div>
      <div class="ava-preview avatar big${avaClass(u)}">${avatarInner(u)}</div>
      <div class="ava-src">
        <label class="ava-btn">📷 ${ru ? "Своё фото" : "O'z rasmim"}<input type="file" accept="image/*" id="ava-file" hidden></label>
        ${tp ? `<button class="ava-btn" data-ava="tg">✈️ ${ru ? "Из Telegram" : "Telegramdan"}</button>` : ""}
        <button class="ava-btn" data-ava="">Aa ${ru ? "Инициалы" : "Bosh harflar"}</button>
      </div>
      <div class="seg ava-tabs"><button class="${tab === "m" ? "on" : ""}" data-tab="m">👨 ${ru ? "Мужские" : "Erkaklar"}</button><button class="${tab === "f" ? "on" : ""}" data-tab="f">👩 ${ru ? "Женские" : "Ayollar"}</button></div>
      <div class="ava-grid">${grid}</div>`;
    const b = $("#sheet-body");
    b.querySelectorAll("[data-tab]").forEach((x) => (x.onclick = () => { haptic(); tab = x.dataset.tab; draw(); }));
    b.querySelectorAll("[data-ava]").forEach((x) => (x.onclick = () => save(x.dataset.ava)));
    $("#ava-file").onchange = (e) => { const fl = e.target.files[0]; if (fl) upload(fl); };
  };
  const done = () => { haptic("medium"); toast(ru ? "Фото обновлено" : "Rasm yangilandi"); draw(); if (S.tab === "profile") renderProfile(); };
  const save = async (key) => {
    try { await api("/api/settings", { method: "PATCH", json: { avatar: key } }); u.avatar = key; u.avatar_img = null; done(); }
    catch (e) { toast("⚠️ " + e.message); }
  };
  const upload = (file) => {
    const img = new Image(), url = URL.createObjectURL(file);
    img.onload = async () => {
      const n = 256, c = document.createElement("canvas"); c.width = c.height = n;
      const s = Math.min(img.width, img.height), ctx = c.getContext("2d");
      ctx.drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, n, n); URL.revokeObjectURL(url);
      let data = c.toDataURL("image/jpeg", 0.82);
      if (data.length > 140000) data = c.toDataURL("image/jpeg", 0.6);
      try { await api("/api/avatar", { method: "POST", json: { img: data } }); u.avatar = "photo"; u.avatar_img = data; done(); }
      catch (e) { toast("⚠️ " + e.message); }
    };
    img.onerror = () => toast(ru ? "Не удалось открыть фото" : "Rasmni ochib bo'lmadi");
    img.src = url;
  };
  openSheet("", draw);
}

async function renderProfile() {
  const v = $("#view"); const u = S.me.user;
  const nExp = S.me.categories.filter((c) => c.kind === "expense").length, nInc = S.me.categories.filter((c) => c.kind === "income").length;
  const chev = `<svg class="chev" viewBox="0 0 24 24" style="width:18px"><path d="M9 6l6 6-6 6"/></svg>`;
  v.innerHTML = `
    <div class="profile-head"><button class="avatar big ava-edit${avaClass(u)}" id="p-ava">${avatarInner(u)}<span class="ava-pen"><svg viewBox="0 0 24 24"><path d="M4 20h4L19 9l-4-4L4 16v4zM14 6l4 4"/></svg></span></button><b>${esc(u.first_name)}</b>${u.username ? `<span class="muted">@${esc(u.username)}</span>` : ""}</div>
    <div class="stats-grid" id="p-stats">
      <div class="stat"><b id="st-since">—</b><span>${L("since")}</span></div>
      <div class="stat"><b id="st-count">—</b><span>${L("entries_total")}</span></div>
      <div class="stat"><b id="st-streak">—</b><span>${S.lang === "ru" ? "Дней с записями" : "Yozuvli kunlar"}</span></div>
    </div>
    <div class="pro-banner${u.pro ? " on" : ""}" data-go="pro"><div class="pro-crown">👑</div>
      <div class="grow"><b>Pulim Hisobot Pro</b><span>${u.owner ? L("pro_forever") : u.pro ? L("pro_until", { d: fmtDate(u.pro_until) }) : L("pro_pitch")}</span></div>
      <div class="pro-cta">${u.pro ? "✓" : L("pro_try")}</div></div>
    <div class="tools">
      <button class="tool" data-go="cats-expense"><div class="ico" style="background:#6C47FF22">🗂</div><b>${L("categories")}</b><span>${nExp + nInc}</span></button>
      <button class="tool" data-go="recurring"><div class="ico" style="background:#F59E0B22">🔁</div><b>${L("recurring")}</b>${u.pro ? "<span>&nbsp;</span>" : `<span class="pro-tag">PRO</span>`}</button>
      <button class="tool" data-go="advisor"><div class="ico" style="background:#8B5CF622">🧠</div><b>${L("advisor")}</b>${u.pro ? "<span>&nbsp;</span>" : `<span class="pro-tag">PRO</span>`}</button>
      <button class="tool" data-go="export"><div class="ico" style="background:#16A34A22">📊</div><b>Excel</b>${u.pro ? "<span>&nbsp;</span>" : `<span class="pro-tag">PRO</span>`}</button>
    </div>
    <div class="section-title">${L("settings")}</div>
    <div class="card">
      <div class="row link" data-go="notif"><div class="ico" style="background:#F59E0B22">🔔</div><div class="grow">${L("notif")}<div class="sub" id="p-notif-sub">${notifSub(u)}</div></div>${chev}</div>
      <div class="row link" data-go="lang"><div class="ico" style="background:#A855F722">🌐</div><div class="grow">${L("language")}</div><span class="muted">${S.lang === "ru" ? "Русский" : "O'zbekcha"}</span>${chev}</div>
      <div class="row link" data-go="look"><div class="ico" style="background:#EC489922">🎨</div><div class="grow">${L("look")}<div class="sub" id="p-look-sub">${lookSub()}</div></div><span class="look-dot" style="background:${ACCENTS[localStorage.getItem("accent") || "violet"]}"></span>${chev}</div>
      <div class="row"><div class="ico" style="background:#16A34A22">💱</div><div class="grow">${L("def_currency")}</div>
        <select class="inline-input" id="p-cur" style="width:auto">${["UZS", "USD", "EUR", "RUB"].map((c) => `<option ${c === u.currency ? "selected" : ""}>${c}</option>`).join("")}</select></div>
      <div class="row link" data-go="security"><div class="ico" style="background:#6C47FF22">🛡</div><div class="grow">${L("security")}<div class="sub">${securitySub(u)}</div></div>${chev}</div>
    </div>
    <div class="card">
      <div class="row link" data-go="family"><div class="ico" style="background:#F59E0B22">👨‍👩‍👧</div><div class="grow">${S.lang === "ru" ? "Общий бюджет" : "Umumiy budjet"}<div class="sub">${esc(famSub())}</div></div>${u.pro || S.me.family?.role !== "none" ? "" : `<span class="pro-tag">PRO</span>`}${chev}</div>
      <div class="row link" data-guide="expense"><div class="ico" style="background:#6C47FF22">📖</div><div class="grow">${S.lang === "ru" ? "Как писать боту" : "Botga qanday yozish"}<div class="sub">${S.lang === "ru" ? "Примеры для чата и голосовых" : "Chat va ovozli xabarlar uchun misollar"}</div></div>${chev}</div>
      <div class="row link" data-go="video"><div class="ico" style="background:#EF444422">🎬</div><div class="grow">${S.lang === "ru" ? "Видео-инструкция" : "Video-qo'llanma"}<div class="sub">${S.lang === "ru" ? "3 минуты: всё о боте и приложении" : "3 daqiqa: bot va ilova haqida hammasi"}</div></div>${chev}</div>
      <div class="row link" data-go="support"><div class="ico" style="background:#22C55E22">💬</div><div class="grow">${L("sup_title")}<div class="sub">${L("sup_sub")}</div></div>${chev}</div>
      <div class="row link" data-go="share"><div class="ico" style="background:#0EA5E922">🎁</div><div class="grow">${L("share")}<div class="sub" id="st-invited"></div></div>${chev}</div>
      <div class="row link" data-go="offer"><div class="ico" style="background:#64748B22">📄</div><div class="grow">${L("legal_offer")}</div>${chev}</div>
      <div class="row link" data-go="privacy"><div class="ico" style="background:#16A34A22">🛡</div><div class="grow">${L("legal_privacy")}<div class="sub">${L("legal_privacy_s")}</div></div>${chev}</div>
    </div>
    <button class="danger-link" data-go="delete">🗑 ${L("delete_data")}</button>
    <div class="thanks">${L("thanks")} <span class="heart">💜</span></div>
    <div class="foot">Pulim Hisobot · ${L("version")} 1.4.0 · <span id="ping-info">${pingInfo()}</span></div>`;
  api("/api/stats").then((st) => {
    if (!$("#st-since")) return;
    $("#st-since").textContent = st.since ? st.since.split("-").reverse().join(".") : "—";
    $("#st-count").textContent = fmt(st.count);
    $("#st-streak").textContent = `📅 ${st.active_days}`;
    $("#st-invited").textContent = `${L("invited")}: ${st.invited}`;
  }).catch(() => {});
  $("#p-cur").onchange = async (e) => { u.currency = e.target.value; await api("/api/settings", { method: "PATCH", json: { currency: u.currency } }); toast(L("saved")); };
  $("#p-ava").onclick = () => { haptic(); openAvatar(); };
  v.querySelectorAll("[data-go]").forEach((el) => el.onclick = async () => {
    const g = el.dataset.go;
    if (g === "lang") { const lang = S.lang === "uz" ? "ru" : "uz"; await api("/api/settings", { method: "PATCH", json: { lang } }); await boot(); }
    else if (g === "notif") openNotif();
    else if (g === "look") openLook();
    else if (g === "security") openSecurity();
    else if (g === "family") openFamily();
    else if (g === "video") openVideo();
    else if (g === "support") openSupport();
    else if (g === "budgets") openBudgets();
    else if (g === "accounts") go("cards");
    else if (g === "recurring") openRecurring();
    else if (g === "offer" || g === "privacy") openLegal(g);
    else if (g === "advisor") openAdvisor();
    else if (g === "export") u.pro ? exportCsv() : openPro();
    else if (g === "pro") openPro();
    else if (g === "share") shareBot();
    else if (g === "delete") {
      const ru = S.lang === "ru", fam = S.me.family?.role || "none";
      if (fam === "member") {
        const msg = ru ? "Вы в общем бюджете. Удалить общие данные нельзя: сначала выйдите из него в Профиль → Общий бюджет." : "Siz umumiy budjetdasiz. Umumiy ma'lumotlarni o'chirib bo'lmaydi: avval Profil → Umumiy budjet orqali chiqing.";
        tg?.showAlert ? tg.showAlert(msg) : alert(msg); return;
      }
      const famNote = fam === "owner" ? (ru ? "\n\nОбщий бюджет будет выключен, участники вернутся к своим записям." : "\n\nUmumiy budjet o'chiriladi, a'zolar o'z yozuvlariga qaytadi.") : "";
      if (!(await confirmDialog(L("delete_confirm") + famNote))) return;
      if (!(await confirmDialog(ru ? "⚠️ Точно удалить всё? Вернуть данные будет нельзя." : "⚠️ Hammasi o'chirilsinmi? Ma'lumotlarni qaytarib bo'lmaydi."))) return;
      if (true) { await api("/api/data", { method: "DELETE" });
      sessionStorage.removeItem("ph_pin"); ["hint_goals", "hint_debts", "bt"].forEach((k) => localStorage.removeItem(k));
      try { tg?.BiometricManager?.updateBiometricToken?.("", () => {}); } catch (e) {}
      S.tab = "home"; await boot(); toast(S.lang === "ru" ? "Данные удалены" : "Ma'lumotlar o'chirildi"); } }
    else openCategories(g.split("-")[1]);
  });
}

/* ---------------- AI advisor (Pro) ---------------- */
function openAdvisor() {
  const pro = S.me.user.pro;
  const chips = L("adv_examples").split("|");
  openSheet(`<div class="adv-head"><div class="adv-ico">🧠</div><div><div class="sheet-title" style="margin:0">${L("advisor")}</div>
      <div class="muted" style="font-size:13px">${L("adv_sub")}</div></div></div>
    <div id="adv-log" class="adv-log"><div class="adv-msg bot">${L("adv_hello")}</div></div>
    <div class="adv-chips">${chips.map((c) => `<button class="chip" data-q="${esc(c)}">${esc(c)}</button>`).join("")}</div>
    <button class="btn ghost" id="adv-week" style="margin:4px 0 10px">📅 ${L("adv_week_btn")}</button>
    <div class="adv-input"><input class="field" id="adv-q" maxlength="500" placeholder="${L("adv_ph")}"><button class="btn" id="adv-send">➤</button></div>
    ${pro ? "" : `<div class="muted" style="text-align:center;font-size:13px;margin-top:8px">👑 ${L("adv_pro_note")}</div>`}`, (root) => {
    const log = $("#adv-log", root);
    const add = (cls, html) => { const d = document.createElement("div"); d.className = "adv-msg " + cls; d.innerHTML = html; log.appendChild(d); log.scrollTop = log.scrollHeight; return d; };
    const run = async (q, url, opts) => {
      if (!pro) { openPro(); return; }
      if (q) add("me", esc(q));
      const wait = add("bot", `<span class="dots"><i></i><i></i><i></i></span>`);
      try { const r = await api(url, opts); wait.innerHTML = (r.answer ?? r.text ?? L("adv_week_empty")).replace(/\n/g, "<br>"); }
      catch (e) { wait.innerHTML = e.message.startsWith("503 limit") ? L("adv_limit") : L("adv_fail"); }
      log.scrollTop = log.scrollHeight;
    };
    const send = () => { const q = $("#adv-q", root).value.trim(); if (q.length < 2) return; $("#adv-q", root).value = "";
      run(q, "/api/advisor/ask", { method: "POST", json: { q } }); };
    $("#adv-send", root).onclick = send;
    $("#adv-q", root).onkeydown = (e) => { if (e.key === "Enter") send(); };
    root.querySelectorAll("[data-q]").forEach((b) => b.onclick = () => { haptic(); run(b.dataset.q, "/api/advisor/ask", { method: "POST", json: { q: b.dataset.q } }); });
    $("#adv-week", root).onclick = () => { haptic(); run(L("adv_week_btn"), "/api/advisor/digest"); };
  });
}

/* ---------------- Regular payments (Pro) ---------------- */
const WEEKDAYS = { uz: ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"],
  ru: ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"] };
function recWhen(r) { return r.period === "week" ? L("rec_every_wd", { d: WEEKDAYS[S.lang][r.day] }) : L("rec_every_md", { d: r.day }); }
async function openRecurring() {
  openSheet(`<div class="empty"><div class="spinner"></div></div>`);
  let d; try { d = await api("/api/recurring"); } catch (e) { toast("Error"); closeSheet(); return; }
  const row = (r) => { const c = catOf(r.category_id);
    return `<div class="row link" data-rec="${r.id}" style="${r.active ? "" : "opacity:.5"}"><div class="ico" style="background:${c.color}22">${c.icon}</div>
      <div class="grow"><b>${esc(r.description || c.name)}</b><div class="sub">${recWhen(r)} · ${L("rec_next")}: ${dmy(r.next_date)}${r.auto ? "" : " · " + L("rec_manual_s")}</div></div>
      <b class="${r.kind === "income" ? "pos" : ""}">${r.kind === "income" ? "+" : "−"}${short(r.amount)}</b></div>`; };
  const total = d.items.filter((r) => r.active && r.kind === "expense" && r.period === "month").reduce((a, r) => a + r.amount, 0);
  $("#sheet-body").innerHTML = `<div class="sheet-title">🔁 ${L("recurring")}</div>
    <div class="muted" style="margin:-6px 2px 12px;font-size:14px">${L("rec_hint")}</div>
    ${d.items.length ? `<div class="card">${d.items.map(row).join("")}</div>
      ${total ? `<div class="muted" style="text-align:center;font-size:13px;margin:8px 0">${L("rec_month_total", { x: money(total) })}</div>` : ""}`
      : `<div class="empty-card"><div style="font-size:40px">🔁</div><div class="muted">${L("rec_empty")}</div></div>`}
    <button class="btn" id="rec-add" style="margin-top:12px">＋ ${L("rec_add")}</button>
    ${d.pro ? "" : `<div class="muted" style="text-align:center;font-size:13px;margin-top:8px">👑 ${L("rec_pro")}</div>`}`;
  $("#rec-add").onclick = () => d.pro ? openRecurringSheet(null) : openPro();
  document.querySelectorAll("[data-rec]").forEach((el) => el.onclick = () => openRecurringSheet(d.items.find((r) => r.id === +el.dataset.rec)));
}
function openRecurringSheet(r) {
  const st = r ? { ...r } : { kind: "expense", period: "month", day: new Date().getDate(), auto: true, remind: true, active: true,
    category_id: null, account_id: defAcc(), amount: 0, description: "" };
  openSheet("", (root) => {
    const draw = () => {
      const keep = {}; root.querySelectorAll("[data-keep]").forEach((el) => keep[el.id] = el.value);
      const cats = S.me.categories.filter((c) => c.kind === st.kind && !c.archived);
      root.innerHTML = `<div class="sheet-title">🔁 ${r ? L("rec_edit") : L("rec_add")}</div>
        <div class="seg" id="r-kind"><button data-k="expense" class="${st.kind === "expense" ? "on" : ""}">${L("expense")}</button><button data-k="income" class="${st.kind === "income" ? "on" : ""}">${L("income")}</button></div>
        <div class="f-label">${L("rec_name")}</div><input class="field" id="r-desc" data-keep maxlength="120" placeholder="${L("rec_name_ph")}">
        <div class="f-label">${L("amount")}</div><input class="field" id="r-amt" data-keep inputmode="numeric" placeholder="0">
        <div class="f-label">${L("f_category")}</div><select class="field" id="r-cat" data-keep>${cats.map((c) => `<option value="${c.id}">${c.icon} ${esc(c.name)}</option>`).join("")}</select>
        <div class="f-label">${st.kind === "income" ? L("to_card") : L("from_card")}</div><select class="field" id="r-acc" data-keep>${accOptions(null, false)}</select>
        <div class="f-label">${L("rec_repeat")}</div>
        <div class="seg" id="r-per"><button data-p="month" class="${st.period === "month" ? "on" : ""}">${L("rec_monthly")}</button><button data-p="week" class="${st.period === "week" ? "on" : ""}">${L("rec_weekly")}</button></div>
        ${st.period === "month"
          ? `<div class="f-label">${L("rec_day")}</div><select class="field" id="r-day">${Array.from({ length: 31 }, (_, i) => `<option value="${i + 1}" ${i + 1 === st.day ? "selected" : ""}>${i + 1}</option>`).join("")}</select>`
          : `<div class="f-label">${L("rec_wd")}</div><select class="field" id="r-day">${WEEKDAYS[S.lang].map((w, i) => `<option value="${i}" ${i === st.day ? "selected" : ""}>${w}</option>`).join("")}</select>`}
        <div class="toggle-row"><span>${L("rec_auto")}<div class="sub muted" style="font-size:12px">${L("rec_auto_s")}</div></span><div class="switch ${st.auto ? "on" : ""}" id="r-auto"></div></div>
        <div class="toggle-row"><span>${L("rec_remind")}</span><div class="switch ${st.remind ? "on" : ""}" id="r-rem"></div></div>
        ${r ? `<div class="toggle-row"><span>${L("rec_active")}</span><div class="switch ${st.active ? "on" : ""}" id="r-act"></div></div>` : ""}
        <button class="btn" id="r-save">${L("save")}</button>
        ${r ? `<button class="btn danger" id="r-del" style="margin-top:8px">${L("delete")}</button>` : ""}`;
      if (!Object.keys(keep).length) Object.assign(keep, { "r-desc": st.description, "r-amt": st.amount ? fmt(st.amount) : "",
        "r-cat": st.category_id || "", "r-acc": st.account_id || "" });
      Object.entries(keep).forEach(([id, v]) => { const el = root.querySelector("#" + id); if (el && v !== "") el.value = v; });
      bindNum($("#r-amt", root));
      $("#r-desc", root).addEventListener("change", async () => {  // "Интернет" -> Связь
        const t = $("#r-desc", root).value.trim(); if (t.length < 3) return;
        try { const s = await api(`/api/suggest-category?kind=${st.kind}&text=${encodeURIComponent(t)}`); if (s.category_id) $("#r-cat", root).value = s.category_id; } catch (e) {}
      });
      $("#r-day", root).onchange = (e) => { st.day = +e.target.value; };
      $("#r-kind", root).onclick = (e) => { const b = e.target.closest("[data-k]"); if (b && b.dataset.k !== st.kind) { st.kind = b.dataset.k; haptic(); delete keep["r-cat"]; draw(); } };
      $("#r-per", root).onclick = (e) => { const b = e.target.closest("[data-p]"); if (b && b.dataset.p !== st.period) { st.period = b.dataset.p; st.day = st.period === "week" ? new Date().getDay() === 0 ? 6 : new Date().getDay() - 1 : new Date().getDate(); haptic(); draw(); } };
      [["r-auto", "auto"], ["r-rem", "remind"], ["r-act", "active"]].forEach(([id, k]) => { const el = $("#" + id, root); if (el) el.onclick = () => { st[k] = !st[k]; el.classList.toggle("on", st[k]); haptic(); }; });
      $("#r-save", root).onclick = async () => {
        const body = { kind: st.kind, amount: Math.round(numVal($("#r-amt", root))), category_id: +$("#r-cat", root).value || null,
          account_id: +$("#r-acc", root).value || null, description: $("#r-desc", root).value.trim(), period: st.period, day: st.day,
          auto: st.auto, remind: st.remind, active: st.active };
        if (!body.amount) { toast(L("enter_amount")); return; }
        try { await api(r ? `/api/recurring/${r.id}` : "/api/recurring", { method: r ? "PUT" : "POST", json: body });
          tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); openRecurring(); }
        catch (e) { if (!e.message.startsWith("402")) toast("Error " + e.message); }
      };
      if ($("#r-del", root)) $("#r-del", root).onclick = async () => { if (!(await confirmDialog(L("rec_del_confirm")))) return; await api(`/api/recurring/${r.id}`, { method: "DELETE" }); openRecurring(); };
    };
    draw();
  });
}

/* ---------------- Offer and privacy ---------------- */
const LEGAL = {
  ru: {
    offer: [["Публичная оферта", "Редакция от 11.12.2026"],
      ["1. Общие положения", "Pulim Hisobot (далее — Сервис) — Telegram-бот и мини-приложение для личного учёта доходов и расходов. Используя Сервис или оплачивая тариф Pro, вы принимаете условия этой оферты."],
      ["2. Что входит", "Бесплатно: запись расходов и доходов, счета, цели, долги, бюджеты, отчёты, курсы валют. В день доступно ограниченное число AI-записей, голосовых и фото чеков. Pro снимает эти ограничения и открывает ИИ-советника, регулярные платежи и выгрузку в Excel."],
      ["3. Оплата", "Стоимость и срок тарифов указаны на экране Pro. Оплата разовая, автоматического продления и списаний нет. Pro включается после подтверждения оплаты и действует до даты, указанной в приложении. Пробный период предоставляется один раз."],
      ["4. Возврат", "Если после оплаты Pro не был включён, напишите в «Поддержку» в течение 14 дней — мы включим Pro или вернём деньги. После включения Pro оплата не возвращается, кроме случаев, когда Сервис не работал по нашей вине."],
      ["5. Ответственность", "Сервис — инструмент для учёта и не является финансовой, налоговой или инвестиционной консультацией. Распознавание текста, голоса и чеков и ответы ИИ-советника могут содержать ошибки — проверяйте важные суммы. Мы стараемся, чтобы Сервис работал без перерывов, но не гарантируем это."],
      ["6. Изменения и контакты", "Мы можем обновлять Сервис и эту оферту; новая редакция действует с момента публикации в приложении. Вопросы — кнопка «Поддержка» в боте или команда /support."]],
    privacy: [["Конфиденциальность и безопасность", "Ваши данные под надёжной защитой"],
      ["Несколько тёплых слов", "Прежде всего хотим сказать спасибо, что выбрали Pulim Hisobot. Мы знаем, что доверить приложению свои расходы и доходы — это шаг, который требует уверенности. Поэтому мы постарались простыми и понятными словами рассказать, как мы заботимся о ваших данных. Читайте в удобном темпе, а если что-то будет непонятно, мы всегда рады объяснить."],
      ["Наше обещание", "Ваши деньги и траты — это очень личное, и мы это понимаем. Pulim Hisobot создавался так, чтобы вы могли спокойно вести учёт, не думая о том, кто ещё может увидеть ваши записи. Ответ простой и неизменный: только вы. Безопасность ваших данных для нас важнее любых новых функций."],
      ["Зачем мы храним записи", "Чтобы бот мог показывать вам баланс по картам, историю, отчёты за неделю и месяц, бюджеты, цели и напоминания, ваши записи должны где-то бережно храниться. Иначе каждая новая запись «забывала» бы все прошлые, и учёт потерял бы смысл. Поэтому всё, что вы вносите, мы сохраняем в защищённом облачном хранилище и используем исключительно для того, чтобы показывать это вам."],
      ["Как мы относимся к вашим данным", "Мы относимся к вашим записям так же бережно, как хотели бы, чтобы относились к нашим собственным. Мы не собираем ничего лишнего, не пытаемся узнать о вас больше, чем нужно для учёта, и не используем ваши данные ни для чего, кроме работы самого бота. Наш принцип прост: чем меньше лишнего, тем спокойнее."],
      ["Что именно сохраняется", "Только самое необходимое для работы: ваш Telegram ID (номер, по которому Telegram узнаёт ваш аккаунт), имя и выбранный язык. И, конечно, то, что вы добавили сами: суммы, категории, комментарии, названия карт, цели, долги, бюджеты, регулярные платежи и настройки. Номер телефона мы не получаем и не храним."],
      ["Что мы никогда не попросим", "Номер карты, срок действия, CVV, пароли, SMS-коды и доступ к банковским приложениям. Бот не подключается к вашему банку и не может списать деньги. Названия карт в боте — это просто ваши подписи для удобства. Если вдруг кто-то от имени Pulim Hisobot попросит у вас такие данные, пожалуйста, не отвечайте и просто напишите нам. Мы обязательно поможем разобраться."],
      ["🔒 Защищённая передача", "Каждое действие в боте и в приложении передаётся только по зашифрованному соединению (HTTPS/TLS), так же, как в банках и почтовых сервисах. Связь между нашим сервером и хранилищем данных тоже зашифрована. Так что по дороге ваши данные надёжно укрыты от посторонних глаз."],
      ["🗄 Защищённое хранилище", "Данные хранятся в профессиональном облачном хранилище, где они зашифрованы и на диске. Доступ к нему закрыт паролем и есть только у сервера бота. Без этого пароля подключиться к хранилищу нельзя, а сам пароль хранится только в закрытых настройках сервера."],
      ["🪪 Только ваш аккаунт", "Приложение открывается только из вашего Telegram. При каждом запросе сервер проверяет цифровую подпись Telegram, поэтому подделать вход или открыть чужие записи невозможно: каждый видит только свои данные. Даже если кто-то узнает адрес приложения, без вашего Telegram он ничего не увидит."],
      ["🔑 PIN-код", "Для дополнительной защиты можно включить PIN-код в профиле. Тогда приложение попросит его при открытии, даже если ваш телефон в чужих руках. Сам PIN мы не храним, а сохраняем только его зашифрованный отпечаток. После 5 неверных попыток ввод блокируется на несколько минут, чтобы код нельзя было подобрать."],
      ["🤖 Распознавание ИИ", "Когда вы отправляете текст, голосовое или фото чека, их содержимое на мгновение передаётся в сервис Google Gemini, чтобы понять сумму и категорию. Передаётся только сам запрос, без вашего имени и Telegram ID. Если вы задаёте вопрос ИИ-советнику, вместе с вопросом передаётся краткая сводка ваших трат, чтобы ответ был полезным."],
      ["🤝 Никому не передаём", "Мы не продаём, не показываем и не передаём ваши данные другим компаниям и людям и не используем их для рекламы. Мы не заглядываем в ваши записи без вашей просьбы, например когда вы сами пишете в «Поддержку» о проблеме. Единственное исключение — прямое требование закона."],
      ["🧾 Оплата", "Оплата Pro проходит полностью на стороне платёжной системы или Telegram. Данные карты вводятся только там, и мы их никогда не видим. Нам приходит лишь подтверждение, что оплата прошла."],
      ["🗑 Вы всё контролируете", "Любую запись можно изменить или удалить в любой момент. Кнопка «Профиль → Удалить все данные» навсегда стирает все ваши записи, счета, цели, долги, бюджеты, категории и PIN-код. Остаётся только служебная отметка: ваш Telegram ID, язык, срок Pro-подписки и то, что пробный период уже был использован, чтобы оплаченная подписка не пропала. Вы также можете выгрузить свои данные в Excel или CSV и хранить копию у себя."],
      ["Сколько хранятся данные", "Ваши записи хранятся, пока вы пользуетесь ботом, чтобы история и отчёты всегда были под рукой. Если вы решите удалить данные, они будут стёрты сразу и вернуть их будет нельзя, поэтому перед удалением можно спокойно сделать выгрузку себе на память."],
      ["💡 Советы для вашей безопасности", "Включите PIN-код, если телефоном пользуется кто-то ещё. Не пересылайте скриншоты с балансом незнакомым людям. Включите двухэтапную проверку в настройках Telegram: это защитит и Telegram, и ваш учёт."],
      ["Изменения в этой политике", "Время от времени бот становится лучше, и эта страница тоже может обновляться. Мы всегда будем писать об изменениях честно и понятно, и никогда не станем менять правила так, чтобы это шло вам во вред. Актуальная версия всегда находится здесь, в вашем профиле."],
      ["Вопросы и связь", "Если у вас есть вопрос о данных или что-то показалось подозрительным, напишите в «Поддержку» (команда /support). Мы ответим как можно скорее. Если мы изменим эту политику, новая версия сразу появится здесь."],
      ["Спасибо за доверие 💜", "Мы понимаем, что вы доверяете нам личное, и каждый день делаем всё, чтобы это доверие оправдать."]],
  },
  uz: {
    offer: [["Ommaviy oferta", "11.12.2026 tahriri"],
      ["1. Umumiy qoidalar", "Pulim Hisobot (keyingi o'rinlarda — Servis) — shaxsiy daromad va xarajatlarni hisoblash uchun Telegram-bot va mini-ilova. Servisdan foydalanish yoki Pro tarifini to'lash orqali siz ushbu oferta shartlarini qabul qilasiz."],
      ["2. Nimalar kiradi", "Bepul: xarajat va daromadlarni yozish, hisoblar, maqsadlar, qarzlar, budjetlar, hisobotlar, valyuta kurslari. Kuniga AI yozuvlar, ovozli xabarlar va chek rasmlari soni cheklangan. Pro bu cheklovlarni olib tashlaydi va AI maslahatchi, doimiy to'lovlar hamda Excel'ga yuklashni ochadi."],
      ["3. To'lov", "Tariflar narxi va muddati Pro sahifasida ko'rsatilgan. To'lov bir martalik, avtomatik uzaytirish va yechib olish yo'q. Pro to'lov tasdiqlangach yoqiladi va ilovada ko'rsatilgan sanagacha amal qiladi. Sinov muddati bir marta beriladi."],
      ["4. Qaytarish", "Agar to'lovdan keyin Pro yoqilmagan bo'lsa, 14 kun ichida «Yordam xizmati»ga yozing — Pro'ni yoqamiz yoki pulni qaytaramiz. Pro yoqilgandan keyin to'lov qaytarilmaydi, Servis bizning aybimiz bilan ishlamagan holatlar bundan mustasno."],
      ["5. Javobgarlik", "Servis — hisob yuritish vositasi, moliyaviy, soliq yoki investitsiya maslahati emas. Matn, ovoz va cheklarni tanish hamda AI maslahatchi javoblarida xatolar bo'lishi mumkin — muhim summalarni tekshiring."],
      ["6. O'zgarishlar va aloqa", "Servis va ushbu oferta yangilanishi mumkin; yangi tahrir ilovada e'lon qilingan paytdan kuchga kiradi. Savollar — botdagi «Yordam xizmati» tugmasi yoki /support."]],
    privacy: [["Maxfiylik va xavfsizlik", "Ma'lumotlaringiz ishonchli himoyada"],
      ["Bir necha iliq so'z", "Avvalo Pulim Hisobot'ni tanlaganingiz uchun rahmat aytmoqchimiz. Ilovaga xarajat va daromadlaringizni ishonib topshirish — ishonch talab qiladigan qadam ekanini bilamiz. Shuning uchun ma'lumotlaringizga qanday g'amxo'rlik qilishimizni oddiy va tushunarli so'zlar bilan aytib berishga harakat qildik. Shoshilmasdan o'qing, biror narsa tushunarsiz bo'lsa, tushuntirishdan doim xursandmiz."],
      ["Bizning va'damiz", "Pulingiz va xarajatlaringiz — juda shaxsiy narsa, buni tushunamiz. Pulim Hisobot shunday yaratilganki, siz yozuvlaringizni yana kim ko'rishi haqida o'ylamasdan, xotirjam hisob yuritasiz. Javob oddiy va o'zgarmas: faqat siz. Ma'lumotlaringiz xavfsizligi biz uchun har qanday yangi imkoniyatdan muhimroq."],
      ["Nega yozuvlarni saqlaymiz", "Bot sizga kartalar bo'yicha balans, tarix, haftalik va oylik hisobotlar, budjetlar, maqsadlar va eslatmalarni ko'rsatishi uchun yozuvlaringiz qayerdadir ehtiyotkorlik bilan saqlanishi kerak. Aks holda har bir yangi yozuv oldingilarini «unutib» qo'yardi va hisobning ma'nosi qolmasdi. Shu sababli kiritgan hamma narsangizni himoyalangan bulutli xotirada saqlaymiz va faqat sizga ko'rsatish uchun ishlatamiz."],
      ["Ma'lumotlaringizga munosabatimiz", "Yozuvlaringizga o'zimiznikiga qanday munosabatda bo'lishlarini istasak, shunday ehtiyotkorlik bilan qaraymiz. Ortiqcha narsa yig'maymiz, hisob uchun keragidan ko'proq bilishga urinmaymiz va ma'lumotlaringizni botning o'z ishidan boshqa hech narsa uchun ishlatmaymiz. Tamoyilimiz oddiy: ortiqcha qancha kam bo'lsa, shuncha xotirjam."],
      ["Aynan nimalar saqlanadi", "Faqat ishlash uchun eng zarurlari: Telegram ID (Telegram akkauntingizni taniydigan raqam), ism va tanlangan til. Va albatta o'zingiz qo'shganlar: summalar, toifalar, izohlar, karta nomlari, maqsadlar, qarzlar, budjetlar, doimiy to'lovlar va sozlamalar. Telefon raqamingizni olmaymiz va saqlamaymiz."],
      ["Hech qachon so'ramaymiz", "Karta raqami, amal qilish muddati, CVV, parollar, SMS-kodlar va bank ilovalariga kirish. Bot bankingizga ulanmaydi va pul yecha olmaydi. Botdagi karta nomlari — qulaylik uchun qo'ygan belgilaringiz, xolos. Agar birdan kimdir Pulim Hisobot nomidan sizdan bunday ma'lumotlarni so'rasa, iltimos, javob bermang va bizga yozing. Albatta tushunib olishga yordam beramiz."],
      ["🔒 Himoyalangan uzatish", "Bot va ilovadagi har bir amal faqat shifrlangan ulanish (HTTPS/TLS) orqali uzatiladi — banklar va pochta xizmatlari ishlatadigan himoya. Serverimiz va ma'lumotlar xotirasi orasidagi aloqa ham shifrlangan. Shunday qilib, yo'lda ma'lumotlaringiz begona ko'zlardan ishonchli yashiringan."],
      ["🗄 Himoyalangan xotira", "Ma'lumotlar professional bulutli xotirada saqlanadi, u yerda diskda ham shifrlangan holda turadi. Unga kirish parol bilan yopilgan va faqat bot serveriga ochiq. Bu parolsiz xotiraga ulanib bo'lmaydi, parolning o'zi esa faqat serverning yopiq sozlamalarida saqlanadi."],
      ["🪪 Faqat sizning akkauntingiz", "Ilova faqat sizning Telegramingizdan ochiladi. Har bir so'rovda server Telegram raqamli imzosini tekshiradi, shuning uchun kirishni soxtalashtirib yoki boshqalarning yozuvlarini ochib bo'lmaydi: har kim faqat o'z ma'lumotlarini ko'radi. Kimdir ilova manzilini bilib olsa ham, sizning Telegramingizsiz hech narsani ko'rmaydi."],
      ["🔑 PIN-kod", "Qo'shimcha himoya uchun profilda PIN-kod yoqish mumkin. Shunda telefoningiz begona qo'lga tushsa ham, ilova ochilishda kodni so'raydi. PIN'ning o'zini saqlamaymiz, faqat uning shifrlangan izini saqlaymiz. 5 marta noto'g'ri kiritilsa, kodni tanlab topib bo'lmasligi uchun kiritish bir necha daqiqaga bloklanadi."],
      ["🤖 AI tanish", "Matn, ovozli xabar yoki chek rasmini yuborganingizda, summa va toifani aniqlash uchun ularning mazmuni bir lahzaga Google Gemini xizmatiga yuboriladi. Faqat so'rovning o'zi yuboriladi, ismingiz va Telegram ID'ingizsiz. AI maslahatchiga savol bersangiz, javob foydali bo'lishi uchun savol bilan birga xarajatlaringizning qisqa xulosasi ham yuboriladi."],
      ["🤝 Hech kimga bermaymiz", "Ma'lumotlaringizni sotmaymiz, boshqa kompaniya va odamlarga ko'rsatmaymiz va bermaymiz, reklama uchun ishlatmaymiz. So'rovingizsiz yozuvlaringizga qaramaymiz — masalan, muammo haqida o'zingiz «Yordam xizmati»ga yozganingizdagina. Yagona istisno — qonunning bevosita talabi."],
      ["🧾 To'lov", "Pro to'lovi to'liq to'lov tizimi yoki Telegram tomonida o'tadi. Karta ma'lumotlari faqat o'sha yerda kiritiladi va biz ularni hech qachon ko'rmaymiz. Bizga faqat to'lov o'tgani haqida tasdiq keladi."],
      ["🗑 Hammasi sizning nazoratingizda", "Har qanday yozuvni istalgan vaqtda o'zgartirish yoki o'chirish mumkin. «Profil → Barcha ma'lumotlarni o'chirish» tugmasi barcha yozuvlar, hisoblar, maqsadlar, qarzlar, budjetlar, kategoriyalar va PIN-kodni butunlay o'chiradi. Faqat xizmat belgisi qoladi: Telegram ID, til, Pro obuna muddati va sinov davridan foydalanilgani, to'langan obuna yo'qolmasligi uchun. Ma'lumotlaringizni Excel yoki CSV'ga yuklab, nusxasini o'zingizda saqlashingiz ham mumkin."],
      ["Ma'lumotlar qancha saqlanadi", "Tarix va hisobotlar doim qo'l ostida bo'lishi uchun yozuvlaringiz botdan foydalanayotganingizcha saqlanadi. Ma'lumotlarni o'chirishga qaror qilsangiz, ular darhol o'chiriladi va qaytarib bo'lmaydi, shuning uchun o'chirishdan oldin xotirjam o'zingiz uchun nusxa yuklab olishingiz mumkin."],
      ["💡 Xavfsizligingiz uchun maslahatlar", "Telefoningizdan boshqalar ham foydalansa, PIN-kodni yoqing. Balans ko'rinib turgan skrinshotlarni notanish odamlarga yubormang. Telegram sozlamalarida ikki bosqichli tekshiruvni yoqing: bu ham Telegramni, ham hisobingizni himoya qiladi."],
      ["Ushbu siyosatdagi o'zgarishlar", "Vaqti-vaqti bilan bot yaxshilanadi va bu sahifa ham yangilanishi mumkin. O'zgarishlar haqida doim halol va tushunarli yozamiz va qoidalarni hech qachon sizga zarar bo'ladigan tarzda o'zgartirmaymiz. Dolzarb tahrir doim shu yerda, profilingizda turadi."],
      ["Savollar va aloqa", "Ma'lumotlar bo'yicha savolingiz bo'lsa yoki biror narsa shubhali tuyulsa, «Yordam xizmati»ga yozing (/support buyrug'i). Imkon qadar tez javob beramiz. Agar ushbu siyosatni o'zgartirsak, yangi tahrir darhol shu yerda paydo bo'ladi."],
      ["Ishonchingiz uchun rahmat 💜", "Bizga shaxsiy narsangizni ishonib topshirayotganingizni tushunamiz va bu ishonchni oqlash uchun har kuni hammasini qilamiz."]],
  },
};
function openLegal(kind) {
  const [[title, sub], ...parts] = LEGAL[S.lang][kind];
  openSheet(`<div class="sheet-title">${kind === "offer" ? "📄" : "🛡"} ${title}</div><div class="muted" style="margin:-6px 2px 12px;font-size:13px">${sub}</div>
    <div class="legal ${kind}">${parts.map(([h, p]) => `<h4>${h}</h4><p>${p}</p>`).join("")}</div>
    <button class="btn ghost" id="lg-close" style="margin-top:8px">${L("close")}</button>`, (root) => { $("#lg-close", root).onclick = closeSheet; });
}

function shareBot() {
  const bot = S.me.bot_username; if (!bot) return;
  const link = `https://t.me/${bot}?start=ref_${S.me.user.id}`;
  const url = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${encodeURIComponent(L("share_text"))}`;
  if (tg?.openTelegramLink) tg.openTelegramLink(url); else window.open(url);
}

/* ---------------- Pro ---------------- */
const fmtDate = (iso) => iso ? new Date(iso).toLocaleDateString("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric" }) : "—";
async function openPro() {
  openSheet(`<div class="empty"><div class="spinner"></div></div>`);
  let P;
  try { P = await api("/api/pro"); } catch (e) { toast("Error " + e.message); closeSheet(); return; }
  const price = (n) => fmt(n) + " " + L("currency");
  let sel = P.plans.find((p) => p.id === "year") ? "year" : P.plans[P.plans.length - 1].id;
  const best = P.plans.reduce((a, b) => (b.save > a.save ? b : a), P.plans[0]).id;
  const canPay = P.online || P.card;
  const meter = (used, limit) => `<span class="pz-meter"><i style="width:${Math.min(100, used / limit * 100)}%"></i></span><b>${used}/${limit}</b>`;
  const feats = [["🧠", L("pz_f_adv"), L("pz_f_adv_s")], ["🔁", L("pz_f_rec"), L("pz_f_rec_s")],
    ["✨", L("pz_f_ai"), L("pz_free_n", { n: P.ai_limit })], ["🎙", L("pz_f_voice"), L("pz_free_n", { n: P.media_limit })],
    ["🧾", L("pz_f_photo"), L("pz_f_photo_s")], ["📥", L("pz_f_excel"), L("pz_f_excel_s")], ["🖼", L("pz_f_bg"), L("pz_f_bg_s")], ["💜", L("pz_f_support"), L("pz_f_support_s")]];
  $("#sheet-body").innerHTML = `<div class="pz">
    <div class="pz-hero"><div class="pz-star">★</div><h2>${L("pz_title")}</h2>
      <div>${P.owner ? L("pro_forever") : P.pro ? L("pro_until", { d: fmtDate(P.pro_until) }) : L("pz_sub")}</div></div>
    ${P.pro ? "" : `<div class="pz-usage"><div>🤖 ${L("pro_r_ai")}${meter(P.ai_used, P.ai_limit)}</div>
      <div>🎙 ${L("voice_photo")}${meter(P.media_used, P.media_limit)}</div><div class="pz-usage-t">${L("today_usage")}</div></div>`}
    ${P.owner ? "" : `<div class="pz-h">${L("pz_choose")}</div>
    <div class="pz-plans">${P.plans.map((p) => `<button class="pz-plan${p.id === sel ? " on" : ""}" data-plan="${p.id}">
        ${p.id === best && p.save ? `<span class="pz-badge">${L("pz_best")}</span>` : p.save ? `<span class="pz-save">−${p.save}%</span>` : ""}
        <span class="pz-name">${L("plan_" + p.id)}</span><b>${price(p.uzs)}</b>
        <span class="pz-per">${price(p.per_month)} / ${L("pz_mo")}</span></button>`).join("")}</div>`}
    <div class="pz-feats">${feats.map(([i, n, sub]) => `<div class="pz-feat"><div class="pz-ico">${i}</div><div><b>${n}</b><span>${sub}</span></div></div>`).join("")}</div>
    <div class="card"><div class="row link" id="pro-ref"><div class="ico" style="background:#16A34A22">🎁</div>
      <div class="grow">${L("invite_friend")}<div class="sub">${L("ref_rule", { n: P.ref_entries, d: P.ref_days })}</div>
      <div class="sub">${L("invited")}: ${P.invited} · ${L("ref_got")}: ${P.rewarded}</div></div>
      <svg class="chev" viewBox="0 0 24 24" style="width:18px"><path d="M9 6l6 6-6 6"/></svg></div></div>
    ${P.owner ? "" : `<div class="pz-note">${L("pz_once")}<br><a href="#" id="pz-offer">${L("pz_offer")}</a>${P.online ? "<br>Payme · Click · Uzum · Humo · Uzcard · Visa" : ""}</div>
    <div class="pz-buy">
      ${P.trial ? `<button class="btn pz-trial" id="pz-trial">🎁 ${L("pz_trial", { n: P.trial_days })}</button>` : ""}
      <button class="btn${P.trial ? " ghost" : ""}" id="pz-pay" ${canPay ? "" : "disabled"}></button>
      ${P.stars ? `<button class="btn ghost" id="pz-stars"></button>` : ""}
    </div>`}</div>`;
  const body = $("#sheet-body");
  const paint = () => {
    const p = P.plans.find((x) => x.id === sel);
    body.querySelectorAll(".pz-plan").forEach((b) => b.classList.toggle("on", b.dataset.plan === sel));
    if ($("#pz-pay", body)) $("#pz-pay", body).innerHTML = canPay ? `✨ ${L(P.pro ? "pz_extend" : "pz_buy", { p: price(p.uzs) })}` : L("pay_soon");
    if ($("#pz-stars", body)) $("#pz-stars", body).textContent = `⭐ ${p.stars} Telegram Stars`;
  };
  paint();
  $("#pro-ref", body).onclick = shareBot;
  if ($("#pz-offer", body)) $("#pz-offer", body).onclick = (e) => { e.preventDefault(); openLegal("offer"); };
  if ($("#pz-trial", body)) $("#pz-trial", body).onclick = async (ev) => {
    ev.currentTarget.disabled = true; haptic("medium");
    try { await api("/api/pro/trial", { method: "POST" }); tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("pro_on")); await reloadMe(); closeSheet(); render(); }
    catch (e) { toast("Error " + e.message); ev.currentTarget.disabled = false; }
  };
  body.querySelectorAll(".pz-plan").forEach((b) => b.onclick = () => { haptic(); sel = b.dataset.plan; paint(); });
  if ($("#pz-stars", body)) $("#pz-stars", body).onclick = async () => {
    haptic("medium");
    try {
      const { link } = await api("/api/pro/stars", { method: "POST", json: { plan: sel } });
      if (tg?.openInvoice) tg.openInvoice(link, async (status) => {
        if (status === "paid") { toast(L("pro_on")); await reloadMe(); closeSheet(); render(); }
      }); else window.open(link);
    } catch (e) { toast("Error " + e.message); }
  };
  if ($("#pz-pay", body) && canPay) $("#pz-pay", body).onclick = async (ev) => {
    const b = ev.currentTarget; haptic("medium"); b.disabled = true;
    try {
      let url = "";
      if (P.online) url = (await api("/api/pro/online", { method: "POST", json: { plan: sel } }).catch((e) => { if (!P.manual) throw e; return {}; })).url;
      if (url) {
        if (tg?.openLink) tg.openLink(url); else window.open(url);
        toast(L("pay_opened"));
      } else {
        const r = await api("/api/pro/card", { method: "POST", json: { plan: sel } });
        openCardPay(r, sel);
      }
    } catch (e) { toast(P.online ? L("pay_unavailable") : "Error " + e.message); }
    b.disabled = false;
  };
}
function loadQR() {
  if (window.qrcode) return Promise.resolve();
  return new Promise((ok, no) => { const sc = document.createElement("script"); sc.src = "/static/qrcode.js"; sc.onload = ok; sc.onerror = no; document.head.appendChild(sc); });
}
function openCardPay(r, planId) {
  const ru = S.lang === "ru";
  openSheet(`<div class="sheet-title" style="text-align:center">💳 ${r.link ? L("payment") : L("pay_by_card")}</div>
    <div class="card">
      <div class="row"><div class="grow">${L("plan")}</div><b>${L("plan_" + planId)}</b></div>
      <div class="row"><div class="grow">${L("amount")}</div><b>${fmt(r.amount)} ${L("currency")}</b></div>
      ${r.link ? "" : `<div class="row link" id="cp-copy"><div class="grow">${L("card_number")}<div class="sub">${esc(r.holder || "")}</div></div><b>${esc(r.card)}</b><span class="muted" style="margin-left:6px">⧉</span></div>`}
    </div>
    ${r.link ? `<button class="btn${r.click ? " click-btn" : ""}" id="cp-pay">${r.click ? (ru ? "Оплатить через Click" : "Click orqali to'lash") : "💳 " + L("pay_now")} — ${fmt(r.amount)} ${L("currency")}</button>` : ""}
    ${r.link ? `<div class="pay-qr"><div id="cp-qr"></div><span>${ru ? "Платите с другого телефона или с компьютера? Отсканируйте QR в приложении " + (r.click ? "Click" : "банка") + "." : "Boshqa telefon yoki kompyuterdan? QR'ni " + (r.click ? "Click" : "bank") + " ilovasida skanerlang."}</span></div>` : ""}
    ${r.ussd ? `<a class="pay-ussd" href="tel:${encodeURIComponent(r.ussd)}">📞 <span>${ru ? "Без интернета: наберите" : "Internetsiz: tering"} <b>${esc(r.ussd)}</b></span></a>` : ""}
    <ol class="steps"><li>${r.click ? (ru ? `Нажмите кнопку, откроется Click. Введите ровно ${fmt(r.amount)} ${L("currency")} и оплатите.` : `Tugmani bosing, Click ochiladi. Aynan ${fmt(r.amount)} ${L("currency")} kiriting va to'lang.`) : r.link ? L("cl_1") : L("cp_1")}</li><li>${L("cp_2")}</li><li>${L("cp_3")}</li></ol>
    <button class="btn ${r.link ? "ghost" : ""}" id="cp-chat">${L("go_chat")}</button>`, (root) => {
    if ($("#cp-copy", root)) $("#cp-copy", root).onclick = () => { navigator.clipboard?.writeText(r.card.replace(/\s/g, "")); haptic(); toast(L("copied")); };
    if ($("#cp-pay", root)) $("#cp-pay", root).onclick = () => { haptic("medium"); tg?.openLink ? tg.openLink(r.link) : window.open(r.link); };
    if (r.link) loadQR().then(() => {
      const q = qrcode(0, "M"); q.addData(r.link); q.make();
      $("#cp-qr", root).innerHTML = q.createSvgTag({ cellSize: 4, margin: 2, scalable: true });
    }).catch(() => $(".pay-qr", root)?.remove());
    $("#cp-chat", root).onclick = () => tg?.close ? tg.close() : closeSheet();
  });
}

/* ---------------- Theme & PIN ---------------- */
const ACCENTS = { violet: "#6C47FF", pink: "#E8457C", blue: "#2F6BFF", green: "#12A150", orange: "#F06A1B", teal: "#0E9F9E", graphite: "#374151" };
const BGS = {
  none: "", aurora: "linear-gradient(160deg, color-mix(in srgb, var(--primary) 35%, var(--bg)), var(--bg) 55%, color-mix(in srgb, var(--accent) 35%, var(--bg)))",
  sunset: "linear-gradient(160deg, #FFB4A8, #FFE0EC 50%, #FFE3A8)", ocean: "linear-gradient(160deg, #9CCBFF, #D8F5F3 50%, #C9C4FF)",
  mint: "linear-gradient(160deg, #C9F2D9, #F2F8C8 50%, #BFEBEA)", lavender: "linear-gradient(160deg, #DCC9FF, #FFD6F1 50%, #CFE0FF)",
  peach: "linear-gradient(160deg, #FFD0B5, #FFE6D6 50%, #FFE7B8)", sky: "linear-gradient(180deg, #A9D3FF, #E3F4FF 50%, #FFE1D2)",
  sakura: "linear-gradient(160deg, #FFC4D8, #FFE6EF 50%, #E5D2FF)", forest: "linear-gradient(160deg, #A8DDBF, #DCEFC4 50%, #9FD3C7)",
  candy: "conic-gradient(from 200deg, #FFC2E2, #C5DAFF, #C6F7E2, #FFF0C2, #FFC2E2)",
  night: "url('data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%22140%22%20height%3D%22140%22%20viewBox%3D%220%200%20140%20140%22%20fill%3D%22%23fff%22%3E%20%3Ccircle%20cx%3D%2212%22%20cy%3D%2220%22%20r%3D%221.2%22/%3E%3Ccircle%20cx%3D%2260%22%20cy%3D%228%22%20r%3D%22.9%22/%3E%3Ccircle%20cx%3D%22110%22%20cy%3D%2230%22%20r%3D%221.5%22/%3E%3Ccircle%20cx%3D%2235%22%20cy%3D%2270%22%20r%3D%221%22/%3E%3Ccircle%20cx%3D%2290%22%20cy%3D%2264%22%20r%3D%221.1%22/%3E%20%3Ccircle%20cx%3D%22128%22%20cy%3D%2296%22%20r%3D%22.9%22/%3E%3Ccircle%20cx%3D%2220%22%20cy%3D%22118%22%20r%3D%221.4%22/%3E%3Ccircle%20cx%3D%2270%22%20cy%3D%22110%22%20r%3D%221%22/%3E%3Cpath%20d%3D%22M100%20110l1.5%204%204%201.5-4%201.5-1.5%204-1.5-4-4-1.5%204-1.5z%22/%3E%3Cpath%20d%3D%22M48%2036l1%203%203%201-3%201-1%203-1-3-3-1%203-1z%22/%3E%3C/svg%3E') 0 0 / 60px 60px, linear-gradient(160deg, #3A2C8F, #141128 60%, #123A66)",
  doodle: "radial-gradient(circle at 30% 30%, var(--primary) 0 3px, transparent 4px) 0 0 / 14px 14px, linear-gradient(160deg, color-mix(in srgb, var(--primary) 25%, var(--bg)), var(--bg))",
  ornament: "url('data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%2296%22%20height%3D%2296%22%20viewBox%3D%220%200%2096%2096%22%20fill%3D%22none%22%20stroke%3D%22%23888%22%20stroke-width%3D%221.6%22%3E%20%3Cpath%20d%3D%22M48%2018l8.5%2021.5L78%2048l-21.5%208.5L48%2078l-8.5-21.5L18%2048l21.5-8.5z%22/%3E%20%3Cpath%20d%3D%22M48%2030l5%2013%2013%205-13%205-5%2013-5-13-13-5%2013-5z%22/%3E%20%3Crect%20x%3D%2227%22%20y%3D%2227%22%20width%3D%2242%22%20height%3D%2242%22%20transform%3D%22rotate%2845%2048%2048%29%22/%3E%20%3Cpath%20d%3D%22M0%200l12%2012M96%200L84%2012M0%2096l12-12M96%2096L84%2084%22/%3E%3Ccircle%20cx%3D%2248%22%20cy%3D%2248%22%20r%3D%223%22/%3E%20%3Ccircle%20cx%3D%220%22%20cy%3D%2248%22%20r%3D%225%22/%3E%3Ccircle%20cx%3D%2296%22%20cy%3D%2248%22%20r%3D%225%22/%3E%3Ccircle%20cx%3D%2248%22%20cy%3D%220%22%20r%3D%225%22/%3E%3Ccircle%20cx%3D%2248%22%20cy%3D%2296%22%20r%3D%225%22/%3E%3C/svg%3E') 0 0 / 36px 36px, linear-gradient(160deg, color-mix(in srgb, var(--primary) 22%, var(--bg)), var(--bg))",
  confetti: "url('data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%22120%22%20height%3D%22120%22%20viewBox%3D%220%200%20120%20120%22%20fill%3D%22%23999%22%3E%20%3Ccircle%20cx%3D%2214%22%20cy%3D%2218%22%20r%3D%223%22/%3E%3Crect%20x%3D%2250%22%20y%3D%2210%22%20width%3D%2210%22%20height%3D%224%22%20rx%3D%222%22%20transform%3D%22rotate%2830%2055%2012%29%22/%3E%3Ccircle%20cx%3D%2296%22%20cy%3D%2226%22%20r%3D%222.5%22/%3E%20%3Crect%20x%3D%2224%22%20y%3D%2258%22%20width%3D%2212%22%20height%3D%224%22%20rx%3D%222%22%20transform%3D%22rotate%28-25%2030%2060%29%22/%3E%3Ccircle%20cx%3D%2270%22%20cy%3D%2254%22%20r%3D%224%22/%3E%3Crect%20x%3D%22100%22%20y%3D%2270%22%20width%3D%2210%22%20height%3D%224%22%20rx%3D%222%22%20transform%3D%22rotate%2860%20105%2072%29%22/%3E%20%3Ccircle%20cx%3D%2240%22%20cy%3D%22100%22%20r%3D%222.5%22/%3E%3Crect%20x%3D%2274%22%20y%3D%2296%22%20width%3D%2212%22%20height%3D%224%22%20rx%3D%222%22%20transform%3D%22rotate%2815%2080%2098%29%22/%3E%3Ccircle%20cx%3D%228%22%20cy%3D%2288%22%20r%3D%222%22/%3E%3C/svg%3E') 0 0 / 44px 44px, linear-gradient(160deg, color-mix(in srgb, var(--accent) 25%, var(--bg)), var(--bg))",
};
const FREE_BGS = ["none", "aurora", "sunset"];
const bgAllowed = (k) => FREE_BGS.includes(k) || !!S.me?.user?.pro;
function applyBg() {
  let b = localStorage.getItem("bg") || "none";
  if (S.me && !bgAllowed(b)) { b = "none"; localStorage.setItem("bg", b); }
  if (b === "none") delete document.body.dataset.bg; else document.body.dataset.bg = b;
}
applyBg();
function applyAccent() {
  const a = localStorage.getItem("accent") || "violet";
  if (a === "violet") delete document.body.dataset.accent; else document.body.dataset.accent = a;
}
applyAccent();
function applyTheme() {
  applyAccent(); applyBg();
  const th = S.me?.user?.theme || "auto";
  document.body.classList.toggle("theme-dark", th === "dark");
  document.body.classList.toggle("theme-light", th === "light");
}

function pinPad(title, onDone, footer = "") {
  let code = "";
  const html = `<div class="pin-screen"><div class="avatar big">🔒</div><div class="sheet-title" id="pin-title">${title}</div>
    <div class="pin-dots">${"<i></i>".repeat(4)}</div><div class="pin-msg neg" id="pin-msg"></div>
    <div class="keypad pin-pad">${["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", "⌫"].map((k) => `<button data-k="${k}" ${k ? "" : "disabled"}>${k}</button>`).join("")}</div>
    <div class="muted" style="font-size:13px;text-align:center">${footer}</div></div>`;
  const bind = (root) => {
    const dots = root.querySelectorAll(".pin-dots i");
    const show = () => dots.forEach((d, i) => d.classList.toggle("on", i < code.length));
    root.querySelector(".pin-pad").onclick = async (e) => {
      const b = e.target.closest("[data-k]"); if (!b || !b.dataset.k) return; haptic();
      code = b.dataset.k === "⌫" ? code.slice(0, -1) : (code + b.dataset.k).slice(0, 4); show();
      if (code.length === 4) { const c = code; code = ""; setTimeout(show, 150); await onDone(c, root); }
    };
  };
  return { html, bind };
}

// ---------- Fingerprint / Face ID unlock through Telegram's BiometricManager ----------
const BIO = { ready: false, cbs: [] };
function bioInit(cb) {
  const bm = tg?.BiometricManager;
  if (!bm || !tg.isVersionAtLeast?.("7.2")) { cb?.(); return; }
  if (BIO.ready) { cb?.(); return; }
  BIO.cbs.push(cb); if (BIO.cbs.length > 1) return;
  try { bm.init(() => { BIO.ready = true; BIO.cbs.splice(0).forEach((f) => f?.()); }); } catch (e) { BIO.cbs.splice(0).forEach((f) => f?.()); }
}
function bioOk() { const bm = tg?.BiometricManager; return !!(BIO.ready && bm?.isBiometricAvailable); }
function bioName() {
  const t = tg?.BiometricManager?.biometricType, ru = S.lang === "ru";
  return t === "face" ? "Face ID" : ru ? "отпечаток пальца" : "barmoq izi";
}
function bioLabel() { return S.lang === "ru" ? `Вход по ${tg?.BiometricManager?.biometricType === "face" ? "Face ID" : "отпечатку"}` : `${tg?.BiometricManager?.biometricType === "face" ? "Face ID" : "Barmoq izi"} bilan kirish`; }
async function bioEnable() {
  const bm = tg.BiometricManager, ru = S.lang === "ru";
  const allowed = await new Promise((res) => bm.isAccessGranted ? res(true)
    : bm.requestAccess({ reason: ru ? "Чтобы открывать Pulim Hisobot без PIN-кода" : "Pulim Hisobot'ni PIN-kodsiz ochish uchun" }, (ok) => res(ok)));
  if (!allowed) { toast(ru ? "Доступ к биометрии не разрешён. Его можно включить в настройках бота в Telegram" : "Biometriyaga ruxsat berilmadi. Uni Telegram'dagi bot sozlamalarida yoqish mumkin"); return false; }
  const ok = await new Promise((res) => bm.authenticate({ reason: ru ? "Подтвердите, что это вы" : "Bu siz ekanligingizni tasdiqlang" }, (r) => res(r)));
  if (!ok) return false;
  const { secret } = await api("/api/bio/enable", { method: "POST" });
  const saved = await new Promise((res) => bm.updateBiometricToken(secret, (r) => res(r)));
  if (!saved) { await api("/api/bio", { method: "DELETE" }).catch(() => {}); return false; }
  S.me.user.bio = true; return true;
}
async function bioDisable() {
  await api("/api/bio", { method: "DELETE" });
  try { tg?.BiometricManager?.updateBiometricToken("", () => {}); } catch (e) {}
  S.me.user.bio = false;
}
function bioUnlock(onFail) {
  const bm = tg?.BiometricManager, ru = S.lang === "ru";
  bm.authenticate({ reason: ru ? "Вход в Pulim Hisobot" : "Pulim Hisobot'ga kirish" }, async (ok, secret) => {
    if (!ok || !secret) { onFail?.(); return; }
    try {
      const r = await api("/api/bio/verify", { method: "POST", json: { secret } });
      unlockOk(r);
    } catch (e) { onFail?.(); }
  });
}
function securitySub(u) {
  const ru = S.lang === "ru";
  if (!u.pin) return ru ? "PIN-код выключен" : "PIN-kod o'chirilgan";
  return (ru ? "PIN-код" : "PIN-kod") + (u.bio ? " · " + (tg?.BiometricManager?.biometricType === "face" ? "Face ID" : ru ? "отпечаток" : "barmoq izi") : "");
}
function openSecurity() {
  const u = S.me.user, ru = S.lang === "ru";
  const draw = (root) => {
    const can = bioOk();
    const bioSub = !u.pin ? (ru ? "Сначала включите PIN-код" : "Avval PIN-kodni yoqing")
      : !can ? (ru ? "На этом устройстве биометрия недоступна" : "Bu qurilmada biometriya mavjud emas")
      : (ru ? `Открывать приложение по ${bioName() === "Face ID" ? "Face ID" : "отпечатку"} вместо PIN-кода` : `Ilovani PIN-kod o'rniga ${bioName()} bilan ochish`);
    root.innerHTML = `<div class="sheet-title">🛡 ${L("security")}</div>
      <div class="muted" style="font-size:13px;margin:-4px 2px 12px">${ru ? "Защитите свои записи, если телефоном пользуется кто-то ещё." : "Telefoningizdan boshqalar ham foydalansa, yozuvlaringizni himoya qiling."}</div>
      <div class="card">
        <div class="row"><div class="ico" style="background:#6C47FF22">🔒</div><div class="grow">${L("pin")}<div class="sub">${ru ? "4 цифры при каждом открытии" : "Har ochilganda 4 ta raqam"}</div></div><div class="switch ${u.pin ? "on" : ""}" id="sec-pin"></div></div>
        ${u.pin ? `<div class="row link" id="sec-change"><div class="ico" style="background:#0EA5E922">🔑</div><div class="grow">${ru ? "Сменить PIN-код" : "PIN-kodni almashtirish"}</div><svg class="chev" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></div>` : ""}
        <div class="row${u.pin && can ? "" : " dim"}"><div class="ico" style="background:#16A34A22">${tg?.BiometricManager?.biometricType === "face" ? "🙂" : "👆"}</div><div class="grow">${bioLabel()}<div class="sub">${bioSub}</div></div><div class="switch ${u.bio ? "on" : ""}" id="sec-bio"></div></div>
      </div>
      <div class="muted" style="font-size:12px;margin:10px 4px 0;line-height:1.45">${ru ? "Отпечаток и лицо проверяет сам телефон: приложение и сервер их не видят и не хранят. Если забудете PIN-код, отправьте боту /resetpin." : "Barmoq izi va yuzni telefonning o'zi tekshiradi: ilova va server ularni ko'rmaydi va saqlamaydi. PIN-kodni unutsangiz, botga /resetpin yuboring."}</div>`;
    $("#sec-pin", root).onclick = async () => {
      if (u.pin) {
        if (!(await confirmDialog(L("pin_off_confirm")))) return;
        await api("/api/pin", { method: "PUT", json: { pin: null } }); u.pin = false; u.bio = false; sessionStorage.removeItem("ph_pin");
        try { tg?.BiometricManager?.updateBiometricToken("", () => {}); } catch (e) {}
        draw(root); renderProfile();
      } else openPinSetup(() => openSecurity());
    };
    const ch = $("#sec-change", root); if (ch) ch.onclick = () => openPinSetup(() => openSecurity());
    $("#sec-bio", root).onclick = async () => {
      haptic();
      if (!u.pin) { toast(ru ? "Сначала включите PIN-код" : "Avval PIN-kodni yoqing"); return; }
      if (!can) { toast(ru ? "Биометрия на этом устройстве недоступна" : "Bu qurilmada biometriya mavjud emas"); return; }
      try { if (u.bio) await bioDisable(); else if (await bioEnable()) toast(L("saved")); } catch (e) { toast(e.message); }
      draw(root); renderProfile();
    };
  };
  openSheet("", (root) => bioInit(() => draw(root)));
}

// Right PIN or fingerprint: a short green tick, then the app (its data came with the answer).
function unlockOk(r) {
  sessionStorage.setItem("ph_pin", r.token); S.preMe = r.me || null; S.preSumData = r.summary || null;
  tg?.HapticFeedback?.notificationOccurred?.("success");
  $("#view").innerHTML = `<div class="unlock-ok"><svg viewBox="0 0 52 52"><circle cx="26" cy="26" r="24"/><path d="M15 27l7 7 15-16"/></svg>
    <div>${S.lang === "ru" ? "Готово" : "Tayyor"}</div></div>`;
  setTimeout(() => { document.body.classList.remove("locked"); boot(); }, 520);
}
function showLock() {
  document.body.classList.add("locked");
  const v = $("#view");
  const pad = pinPad(L("pin_enter"), async (code, root) => {
    try {
      const r = await api("/api/pin/verify", { method: "POST", json: { pin: code } });
      unlockOk(r);
    } catch (e) {
      tg?.HapticFeedback?.notificationOccurred?.("error");
      $("#pin-msg", root).textContent = e.message.startsWith("429") ? "⏳ 5 min" : L("pin_wrong");
    }
  }, L("pin_forgot"));
  v.innerHTML = pad.html; pad.bind(v);
  if (S.me?.user?.bio) bioInit(() => {
    const bm = tg?.BiometricManager;
    if (!bioOk() || !bm.isAccessGranted || !bm.isBiometricTokenSaved) return;
    const b = document.createElement("button"); b.className = "bio-btn";
    b.innerHTML = `${bm.biometricType === "face" ? "🙂" : "👆"} ${bioLabel()}`;
    b.onclick = () => bioUnlock(); const msg = v.querySelector("#pin-msg"); if (msg) msg.after(b); else v.appendChild(b);
    bioUnlock();
  });
}

function openPinSetup(after) {
  let first = null;
  openSheet("", (root) => {
    const pad = pinPad(L("pin_new"), async (code) => {
      if (!first) { first = code; $("#pin-title", root).textContent = L("pin_repeat"); $("#pin-msg", root).textContent = ""; return; }
      if (code !== first) { first = null; $("#pin-title", root).textContent = L("pin_new"); $("#pin-msg", root).textContent = L("pin_mismatch"); return; }
      const r = await api("/api/pin", { method: "PUT", json: { pin: code } });
      sessionStorage.setItem("ph_pin", r.token); S.me.user.pin = true;
      tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); closeSheet(); renderProfile(); if (after) setTimeout(after, 250);
    });
    root.innerHTML = pad.html; pad.bind(root);
  });
}

function openCategories(kind = "expense") {
  const render = (root) => {
    const cats = S.me.categories.filter((c) => c.kind === kind);
    root.innerHTML = `<div class="sheet-title">${L("categories")}</div>
      <div class="seg" id="c-kind"><button data-k="expense" class="${kind === "expense" ? "on" : ""}">${L("expense")}</button><button data-k="income" class="${kind === "income" ? "on" : ""}">${L("income")}</button></div>
      <div class="muted" style="font-size:13px;margin:-4px 2px 8px">${L("tap_cat_hint")}</div>
      <div class="card">${cats.map((c) => { const n = subsOf(c.id); return `<div class="row link" data-open="${c.id}"><div class="ico" style="background:${c.color}22">${c.icon}</div><div class="grow"><div class="title">${esc(c.name)}</div>${n.length ? `<div class="sub">${esc(n.map((x) => x.name).join(", "))}</div>` : ""}</div>
        ${c.key === "other" || c.key === "other_in" ? "" : `<button data-del="${c.id}" class="neg" aria-label="delete">✕</button>`}</div>`; }).join("")}</div>
      <div class="section-title">${L("add_category")}</div>
      <div style="display:flex;gap:8px"><input class="field" id="c-emoji" placeholder="${L("emoji")}" maxlength="4" style="width:72px;text-align:center" value="📦">
        <input class="field" id="c-name" placeholder="${L("cat_name")}" maxlength="40"></div>
      <button class="btn" id="c-add">${L("save")}</button>`;
    root.querySelectorAll("[data-del]").forEach((b) => b.onclick = async (e) => {
      e.stopPropagation();
      await api(`/api/categories/${b.dataset.del}`, { method: "DELETE" }); await reloadMe(); render(root);
    });
    $("#c-kind", root).onclick = (e) => { const b = e.target.closest("[data-k]"); if (b && b.dataset.k !== kind) { kind = b.dataset.k; haptic(); render(root); } };
    root.querySelectorAll("[data-open]").forEach((el) => el.onclick = () => openSubcategories(S.cats[el.dataset.open], () => openCategories(kind)));
    $("#c-add", root).onclick = async () => {
      const name = $("#c-name", root).value.trim(); if (!name) return;
      const palette = ["#6C47FF", "#F59E0B", "#14B8A6", "#EC4899", "#3B82F6", "#84CC16", "#EF4444"];
      try {
        await api("/api/categories", { method: "POST", json: { kind, name, icon: $("#c-emoji", root).value.trim() || "📦", color: palette[Math.floor(Math.random() * palette.length)] } });
        await reloadMe(); render(root); toast(L("saved"));
      } catch (e) { toast("Error"); }
    };
  };
  openSheet("", render);
}

function openSubcategories(cat, back) {
  const render = (root) => {
    const subs = subsOf(cat.id);
    root.innerHTML = `<div class="sheet-title">${cat.icon} ${esc(cat.name)}</div>
      <div class="section-title">${L("subcats")}</div>
      <div class="card">${subs.length ? subs.map((x) => `<div class="row"><div class="grow">${esc(x.name)}</div><button data-del="${x.id}" class="neg" aria-label="delete">✕</button></div>`).join("") : `<div class="row"><div class="grow muted">${L("no_subs")}</div></div>`}</div>
      <div style="display:flex;gap:8px;margin-top:12px"><input class="field" id="s-name" placeholder="${L("sub_name")}" maxlength="40" style="margin:0">
        <button class="btn" id="s-add" style="width:auto;margin:0;padding:0 18px">${L("add_sub")}</button></div>
      <button class="btn ghost" id="s-back" style="margin-top:14px">← ${L("categories")}</button>`;
    root.querySelectorAll("[data-del]").forEach((b) => b.onclick = async () => {
      await api(`/api/subcategories/${b.dataset.del}`, { method: "DELETE" }); await reloadMe(); render(root);
    });
    const add = async () => {
      const name = $("#s-name", root).value.trim(); if (!name) return;
      try { await api("/api/subcategories", { method: "POST", json: { category_id: cat.id, name } }); await reloadMe(); render(root); toast(L("saved")); }
      catch (e) { toast("Error"); }
    };
    $("#s-add", root).onclick = add;
    $("#s-name", root).addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); add(); } });
    $("#s-back", root).onclick = back;
  };
  openSheet("", render);
}

async function openBudgets() {
  const now = new Date();
  const daysLeft = new Date(now.getFullYear(), now.getMonth() + 1, 0).getDate() - now.getDate() + 1;
  let sel = "total";
  const render = async (root) => {
    const r = await api(`/api/report?month=${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`);
    const byCat = Object.fromEntries(r.budgets.map((b) => [b.category_id ?? "total", b]));
    const cats = S.me.categories.filter((c) => c.kind === "expense");
    const total = byCat.total, catBudgets = r.budgets.filter((b) => b.category_id);
    const tone = (b) => b.spent > b.limit ? "var(--red)" : b.spent / b.limit > .8 ? "#F59E0B" : "var(--green)";
    const hero = total ? (() => {
      const pct = Math.min(100, total.spent * 100 / total.limit), left = total.limit - total.spent;
      return `<div class="budget-hero" data-b="total">
        <div class="bh-top"><span>🎯 ${L("limit_total")}</span><b>${Math.round(total.spent * 100 / total.limit)}%</b></div>
        <div class="bh-sum">${hm(fmt(total.spent))} <small>/ ${hm(fmt(total.limit))} ${L("currency")}</small></div>
        <div class="goal-bar"><i style="width:${pct}%;${left < 0 ? "background:#FFB4B4" : ""}"></i></div>
        <div class="bh-meta">${left >= 0 ? `${L("left")} ${hm(fmt(left))} · ${L("per_day_a", { a: hm(short(Math.floor(left / daysLeft))) })} · ${L("days_left", { n: daysLeft })}` : `${L("over")} ${hm(fmt(-left))}`}</div></div>`;
    })() : "";
    root.innerHTML = `<div class="sheet-title">${L("budgets")}</div>
      ${hero}
      ${catBudgets.length ? `<div class="budget-list">${catBudgets.map((b) => { const c = catOf(b.category_id); const pct = Math.min(100, b.spent * 100 / b.limit); const left = b.limit - b.spent;
        return `<div class="budget-item" data-b="${b.category_id}"><div class="ico" style="background:${c.color}22">${c.icon}</div>
          <div class="grow"><div class="bi-top"><b>${esc(c.name)}</b><span>${hm(short(b.spent))} / ${hm(short(b.limit))}</span></div>
          <div class="goal-bar thin"><i style="width:${pct}%;background:${tone(b)}"></i></div>
          <div class="sub ${left < 0 ? "neg" : ""}">${left < 0 ? L("over") + " " + hm(fmt(-left)) : L("left") + " " + hm(fmt(left))}</div></div></div>`; }).join("")}</div>` : ""}
      ${!r.budgets.length ? `<div class="empty-card" style="margin-bottom:6px"><div style="font-size:38px">📊</div><div class="muted">${L("budget_hint")}</div></div>` : ""}
      <div class="section-title" id="b-form">${byCat[sel] ? L("edit_limit") : L("set_limit")}</div>
      <div class="cat-grid" id="b-cats"><button class="cat ${sel === "total" ? "on" : ""}" data-c="total"><div class="ico" style="background:#6C47FF22">🎯</div>${L("total_short")}${byCat.total ? "<i class='dot'></i>" : ""}</button>
        ${cats.map((c) => `<button class="cat ${String(c.id) === String(sel) ? "on" : ""}" data-c="${c.id}"><div class="ico" style="background:${c.color}22">${c.icon}</div>${esc(c.name)}${byCat[c.id] ? "<i class='dot'></i>" : ""}</button>`).join("")}</div>
      <input class="field big-num" id="b-limit" inputmode="numeric" placeholder="0 ${L("currency")}" value="${byCat[sel] ? fmt(byCat[sel].limit) : ""}">
      <div class="chips presets" id="b-pre">${[500000, 1000000, 2000000, 5000000].map((x) => `<button class="chip" data-v="${x}">${short(x)}</button>`).join("")}</div>
      <button class="btn" id="b-save">${L("save")}</button>
      ${byCat[sel] ? `<button class="btn ghost" id="b-del" style="margin-top:8px">${L("remove_limit")}</button>` : ""}`;
    bindNum($("#b-limit", root));
    const pick = (c) => { sel = c; haptic(); const keep = $("#sheet").scrollTop; render(root).then(() => { $("#sheet").scrollTop = keep; }); };
    $("#b-cats", root).onclick = (e) => { const b = e.target.closest("[data-c]"); if (b) pick(b.dataset.c); };
    root.querySelectorAll("[data-b]").forEach((el) => el.onclick = () => { sel = el.dataset.b; render(root).then(() => $("#b-form", root)?.scrollIntoView({ behavior: "smooth", block: "start" })); });
    $("#b-pre", root).onclick = (e) => { const b = e.target.closest("[data-v]"); if (!b) return; haptic(); $("#b-limit", root).value = fmt(+b.dataset.v); };
    const save = async (limit) => {
      await api("/api/budgets", { method: "PUT", json: { category_id: sel === "total" ? null : +sel, limit } });
      tg?.HapticFeedback?.notificationOccurred?.("success"); toast(L("saved")); render(root); if (S.tab === "report") renderReport();
    };
    $("#b-save", root).onclick = () => { const v = numVal($("#b-limit", root)); if (!v) { toast(L("enter_amount")); return; } save(Math.round(v)); };
    if ($("#b-del", root)) $("#b-del", root).onclick = () => save(0);
  };
  openSheet(`<div class="empty"><div class="spinner"></div></div>`, render);
}

/* ---------------- Cards ---------------- */
// Banks of Uzbekistan (CBU list of commercial banks), most used first. Colours from the banks' brand palettes.
const BANKS = [
  { id: "kapital", name: "Kapitalbank", color: "#FFD50F", dark: true },
  { id: "uzum", name: "Uzum Bank", color: "#4F0EC1" },
  { id: "tbc", name: "TBC Bank", color: "#00CCD6", dark: true },
  { id: "anor", name: "Anorbank", color: "#8B143B" },
  { id: "hamkor", name: "Hamkorbank", color: "#17A755" },
  { id: "sqb", name: "SQB (Sanoatqurilishbank)", color: "#0055D8", keys: ["sqb", "kapital sqb"] },
  { id: "nbu", name: "Milliy bank (NBU)", color: "#0B3D91", keys: ["nbu", "milliy"] },
  { id: "xalq", name: "Xalq banki", color: "#095052" },
  { id: "agro", name: "Agrobank", color: "#00CD69", dark: true },
  { id: "ipoteka", name: "Ipoteka bank (OTP)", color: "#52AE30", keys: ["ipoteka", "otp"] },
  { id: "ipak", name: "Ipak Yo'li banki", color: "#173F35", keys: ["ipak"] },
  { id: "asaka", name: "Asakabank", color: "#00529B" },
  { id: "tenge", name: "Tenge Bank", color: "#068C6E" },
  { id: "davr", name: "Davr bank", color: "#1E4E8B" },
  { id: "infin", name: "InfinBank", color: "#234A98" },
  { id: "aab", name: "Asia Alliance Bank", color: "#0040E4", keys: ["asia alliance", "aab"] },
  { id: "trust", name: "Trastbank", color: "#003A74", keys: ["trast", "trust"] },
  { id: "aloqa", name: "Aloqabank", color: "#0066B3" },
  { id: "octo", name: "Octobank", color: "#5B2EFF" },
  { id: "turon", name: "Turonbank", color: "#173F73" },
  { id: "garant", name: "Garant bank", color: "#C11722" },
  { id: "avo", name: "AVO bank", color: "#FAFF00", dark: true },
  { id: "brb", name: "BRB (Biznesni rivojlantirish banki)", color: "#12355B", keys: ["brb"] },
  { id: "poytaxt", name: "Poytaxt bank", color: "#1F5FA8" },
  { id: "apex", name: "Apex Bank", color: "#E4312B" },
  { id: "ziraat", name: "Ziraat Bank", color: "#E30A17" },
  { id: "kdb", name: "KDB Bank O'zbekiston", color: "#0047BB", keys: ["kdb"] },
  { id: "smart", name: "Smart Bank", color: "#1B1F3B" },
  { id: "hayot", name: "Hayot Bank", color: "#E6007E" },
  { id: "universal", name: "Universalbank", color: "#003F7D" },
  { id: "madad", name: "Madad Invest Bank", color: "#2E7D32", keys: ["madad"] },
  { id: "saderat", name: "Saderat Bank", color: "#006747" },
  { id: "mkb", name: "Mikrokreditbank", color: "#0A7E3E" },
  { id: "ifb", name: "Invest Finance Bank", color: "#1D3E6E", keys: ["invest finance", "ifb"] },
  { id: "open", name: "Open Bank", color: "#FF5A1F" },
];
const NETWORKS = [
  { id: "humo", name: "Humo" }, { id: "uzcard", name: "Uzcard" }, { id: "visa", name: "Visa" },
  { id: "mastercard", name: "Mastercard" }, { id: "unionpay", name: "UnionPay" },
];
const bankById = (id) => BANKS.find((b) => b.id === id);
function bankOf(a) {
  if (a.bank) return bankById(a.bank);
  const n = (a.name || "").toLowerCase();  // older cards: guess the bank from the name
  return BANKS.find((b) => (b.keys || [b.name.toLowerCase().split(" ")[0]]).some((k) => n.startsWith(k)));
}
function cardColor(a) {
  if (a.color) return a.color;
  if (a.kind === "cash") return "#F59E0B";
  const b = bankOf(a);
  if (b) return b.color;
  const n = (a.name || "").toLowerCase();
  if (n.startsWith("humo")) return "#0EA5A4";
  if (n.startsWith("uzcard")) return "#2563EB";
  let h = 0; for (const ch of a.name || "") h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return ["#6C47FF", "#EC4899", "#0EA5E9", "#F97316", "#14B8A6", "#8B5CF6"][h % 6];
}
function cardIcon(a) {
  const c = cardColor(a);
  const sym = a.kind === "cash" ? "💵" : (a.currency && a.currency !== "UZS" ? "💲" : "");
  const net = NETWORKS.find((n) => n.id === a.network);
  const dark = bankOf(a)?.dark && a.kind !== "cash" && !a.color;
  return `<div class="ico cardchip${dark ? " dark" : ""}" style="background:linear-gradient(135deg, ${c}, ${c}BB)">${sym || `<span></span>`}${net ? `<em>${esc(net.name)}</em>` : ""}</div>`;
}
function nativeLabel(a, sum) {
  const n = sum.balances_native?.[a.id];
  return a.currency && a.currency !== "UZS" && n !== undefined ? `<div class="sub">≈ ${fmt(n)} ${a.currency}</div>` : "";
}

function viewHead(title, guide) {
  return `<div class="head-actions"><h1>${title}</h1>
      <div class="icons">${guide ? guideBtn(guide) : ""}<button class="icon-btn" id="c-add" aria-label="add"><svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></button></div></div>`;
}
async function renderGoalsView() {
  const v = $("#view"); v.innerHTML = viewHead(L("tab_goals"), "goals") + `<div id="acc-body"><div class="empty"><div class="spinner"></div></div></div>`;
  $("#c-add").onclick = () => openGoalSheet(null);
  await renderGoals($("#acc-body"));
}
async function renderDebtsView() {
  const v = $("#view"); v.innerHTML = viewHead(L("tab_debts"), "debts") + `<div id="acc-body"><div class="empty"><div class="spinner"></div></div></div>`;
  $("#c-add").onclick = () => openDebtSheet(null);
  await renderDebts($("#acc-body"));
}
function plastic(a, bal, sum) {
  const c = cardColor(a), bank = a.kind === "cash" ? null : bankOf(a);
  const dark = bank?.dark && !a.color && a.kind !== "cash";
  const net = NETWORKS.find((n) => n.id === a.network);
  const top = a.kind === "cash" ? `💵 ${esc(L("cash_group"))}` : esc(bank ? bank.name.replace(/ \(.*\)$/, "") : L("card"));
  const native = sum.balances_native?.[a.id];
  return `<div class="plastic${dark ? " dark" : ""}${a.kind === "cash" ? " cash" : ""}" data-acc="${a.id}" style="--pc:${c}">
    <div class="pl-top"><span class="pl-bank">${top}</span>${a.private ? `<span class="pl-main" title="private">🔒</span>` : ""}${a.is_default ? `<span class="pl-main">${L("main")}</span>` : ""}</div>
    <div class="pl-bal">${hm(fmt(bal))} <small>${L("currency")}</small></div>
    ${a.currency && a.currency !== "UZS" && native !== undefined && !hidden() ? `<div class="pl-native">≈ ${fmt(native)} ${a.currency}</div>` : ""}
    <div class="pl-bottom"><span class="pl-name">${(a.kind === "cash" ? L("cash_group") : bank ? bank.name : "").toLowerCase().startsWith((a.name || "").toLowerCase().split(" ")[0]) ? "" : esc(a.name)}</span>${net ? `<span class="pl-net">${esc(net.name)}</span>` : a.kind === "cash" ? "" : `<span class="pl-chip"></span>`}</div>
  </div>`;
}
async function renderCards() {
  const v = $("#view");
  v.innerHTML = viewHead(L("acc_title")) + `<div id="acc-body"><div class="empty"><div class="spinner"></div></div></div>`;
  $("#c-add").onclick = () => openCardSheet(null);
  const box = $("#acc-body");
  const sum = await api("/api/summary");
  const cash = sortAccounts(S.me.accounts.filter((a) => a.kind === "cash")), cards = sortAccounts(S.me.accounts.filter((a) => a.kind !== "cash"));
  const total = (list) => list.reduce((t, a) => t + (sum.balances[a.id] ?? 0), 0);
  box.innerHTML = `
    <div class="total-big"><div class="muted">${L("total_balance")}</div>
      <div class="big">${hm(fmt(sum.balance))} <small class="muted" style="font-size:18px">${L("currency")}</small></div>
      <div class="muted">${L("all_time")}: ${hidden() ? MASK : `<span class="pos">+${fmt(sum.all_income)}</span> · −${fmt(sum.all_expense)}`}</div></div>
    ${cash.length ? `<div class="section-title">${L("cash_group")} <span class="muted" style="font-weight:500;letter-spacing:0">${hm(fmt(total(cash)))}</span></div>
      <div class="plastics">${cash.map((a) => plastic(a, sum.balances[a.id] ?? 0, sum)).join("")}</div>` : ""}
    <div class="section-title">${L("cards_group")} <span class="muted" style="font-weight:500;letter-spacing:0">${hm(fmt(total(cards)))}</span></div>
    <div class="plastics">${cards.map((a) => plastic(a, sum.balances[a.id] ?? 0, sum)).join("")}
      <button class="plastic add" id="c-new"><span>＋</span>${L("new_card")}</button></div>`;
  $("#c-new").onclick = () => openCardSheet(null);
  box.querySelectorAll("[data-acc]").forEach((el) => el.onclick = () => openCardSheet(S.me.accounts.find((a) => a.id == el.dataset.acc)));
}

function cardAutoName(st) {
  const b = bankById(st.bank), n = NETWORKS.find((x) => x.id === st.network);
  return [b ? b.name.replace(/ \(.*\)$/, "") : "", n ? n.name : ""].filter(Boolean).join(" ");
}
function openCardSheet(acc, keep) {
  const st = keep || (acc ? { name: acc.name, start_balance: acc.start_balance, currency: acc.currency || "UZS", is_default: acc.is_default, private: !!acc.private, bank: acc.bank || bankOf(acc)?.id || "", network: acc.network || "", color: acc.color || "", kind: acc.kind }
    : { name: "", start_balance: 0, currency: "UZS", is_default: false, bank: "", network: "", color: "", kind: "card" });
  const chev = `<svg class="chev" viewBox="0 0 24 24" style="width:18px"><path d="M9 6l6 6-6 6"/></svg>`;
  const draw = (root) => {
    const bank = bankById(st.bank);
    const preview = { kind: st.kind, name: st.name || cardAutoName(st), bank: st.bank, network: st.network, currency: st.currency, color: st.color };
    root.innerHTML = `<div class="sheet-title" style="text-align:center">${acc ? L("edit_card") : L("add_card")}</div>
      <div class="card-preview${bank?.dark && !st.color ? " dark" : ""}" style="background:linear-gradient(135deg, ${cardColor(preview)}, ${cardColor(preview)}BB)">
        <div class="cp-bank">${esc(bank ? bank.name : L("choose_bank"))}</div>
        <div class="cp-chip"></div>
        <div class="cp-name">${esc(preview.name || "••••")}</div>
        <div class="cp-net">${esc(NETWORKS.find((n) => n.id === st.network)?.name || "")}</div>
      </div>
      <div class="card">
        <div class="row link" id="k-bank"><div class="grow">${L("bank")}</div><span class="${bank ? "" : "muted"}">${esc(bank ? bank.name : L("choose_bank"))}</span>${chev}</div>
        <div class="row"><div class="grow">${L("card_name")}</div><input id="k-name" class="inline-input" placeholder="${esc(cardAutoName(st) || L("card_name_ph"))}" value="${esc(st.name)}" maxlength="40"></div>
        <div class="row"><div class="grow">${L("initial_balance")}</div><input id="k-bal" class="inline-input" inputmode="numeric" value="${st.start_balance ? fmt(st.start_balance).replace(/\u00a0/g, " ") : ""}" placeholder="0"><span class="muted">${st.currency === "UZS" ? L("currency") : st.currency}</span></div>
        <div class="row"><div class="grow">${L("currency_l")}</div>
          <select id="k-cur" class="inline-input" style="width:auto">${["UZS", "USD", "EUR", "RUB"].map((c) => `<option ${c === st.currency ? "selected" : ""}>${c}</option>`).join("")}</select></div>
        <div class="row"><div class="grow">${L("make_main")}</div><div class="switch ${st.is_default ? "on" : ""}" id="k-main"></div></div>
        ${S.me.family && S.me.family.role !== "none" ? `<div class="row"><div class="grow">🔒 ${S.lang === "ru" ? "Только моя карта" : "Faqat mening kartam"}
          <div class="sub">${S.lang === "ru" ? "Её и её траты видите только вы" : "Uni faqat siz ko'rasiz"}</div></div>
          <div class="switch ${st.private ? "on" : ""}" id="k-priv"></div></div>` : ""}
      </div>
      <div class="section-title" style="margin-top:14px">${L("card_color")}</div>
      <div class="color-row" id="k-colors"><button data-c="" class="auto ${st.color ? "" : "on"}" style="background:linear-gradient(135deg, ${cardColor({ ...preview, color: "" })}, ${cardColor({ ...preview, color: "" })}AA)" title="auto">A</button>${CARD_COLORS.map((c) => `<button data-c="${c}" class="${st.color === c ? "on" : ""}" style="background:linear-gradient(135deg, ${c}, ${c}AA)"></button>`).join("")}</div>
      <div class="section-title" style="margin-top:4px">${L("pay_system")}</div>
      <div class="chips">${NETWORKS.map((n) => `<button class="chip ${st.network === n.id ? "on" : ""}" data-n="${n.id}">${esc(n.name)}</button>`).join("")}</div>
      <button class="btn" id="k-save">${acc ? L("save") : L("add")}</button>
      ${acc && S.me.accounts.length > 1 ? `<div style="height:8px"></div><button class="btn danger" id="k-del">${L("delete_card")}</button>` : ""}`;
    const sync = () => { st.name = $("#k-name", root).value; st.start_balance = numVal($("#k-bal", root)); };
    $("#k-cur", root).onchange = (e) => { sync(); st.currency = e.target.value; draw(root); };
    $("#k-main", root).onclick = () => { sync(); st.is_default = !st.is_default; haptic(); draw(root); };
    if ($("#k-priv", root)) $("#k-priv", root).onclick = () => { sync(); st.private = !st.private; haptic(); draw(root); };
    bindNum($("#k-bal", root));
    $("#k-name", root).oninput = () => { const v = $("#k-name", root).value; $(".cp-name", root).textContent = v || cardAutoName(st) || "••••"; };
    $("#k-bank", root).onclick = () => { sync(); openBankPicker(st, () => openCardSheet(acc, st)); };
    $("#k-colors", root).onclick = (e) => { const b = e.target.closest("[data-c]"); if (!b) return; sync(); st.color = b.dataset.c; haptic(); draw(root); };
    root.querySelectorAll("[data-n]").forEach((b) => b.onclick = () => {
      sync(); const auto = st.name === cardAutoName(st);
      st.network = st.network === b.dataset.n ? "" : b.dataset.n;
      if (auto) st.name = "";
      haptic(); draw(root);
    });
    $("#k-save", root).onclick = async () => {
      sync(); const name = (st.name.trim() || cardAutoName(st)).slice(0, 40);
      if (!name) { toast(L("choose_bank")); return; }
      const json = { name, start_balance: st.start_balance, currency: st.currency, bank: st.bank || "", network: st.network || "", color: st.color || "", private: !!st.private };
      try {
        if (acc) await api(`/api/accounts/${acc.id}`, { method: "PATCH", json: { ...json, is_default: st.is_default || undefined } });
        else await api("/api/accounts", { method: "POST", json: { ...json, kind: "card", is_default: st.is_default } });
        await reloadMe(); toast(L("saved")); closeSheet(); render();
      } catch (e) { toast("Error " + e.message); }
    };
    if ($("#k-del", root)) $("#k-del", root).onclick = async () => {
      if (!(await confirmDialog(L("delete_card_confirm")))) return;
      await api(`/api/accounts/${acc.id}`, { method: "DELETE" }); await reloadMe(); toast(L("removed")); closeSheet(); render();
    };
  };
  openSheet("", draw);
}
function openBankPicker(st, back) {
  let q = "";
  const draw = (root) => {
    const list = BANKS.filter((b) => !q || b.name.toLowerCase().includes(q) || (b.keys || []).some((k) => k.includes(q)));
    $("#bp-list", root).innerHTML = list.map((b) => `<div class="row link" data-b="${b.id}">
        <div class="ico cardchip${b.dark ? " dark" : ""}" style="background:linear-gradient(135deg, ${b.color}, ${b.color}BB)"><span></span></div>
        <div class="grow">${esc(b.name)}</div>${st.bank === b.id ? `<span style="color:var(--primary);font-weight:700">✓</span>` : ""}</div>`).join("")
      + `<div class="row link" data-b=""><div class="ico" style="background:var(--line)">🏦</div><div class="grow">${L("other_bank")}</div>${!st.bank ? `<span style="color:var(--primary);font-weight:700">✓</span>` : ""}</div>`;
    root.querySelectorAll("[data-b]").forEach((el) => el.onclick = () => {
      const auto = !st.name || st.name === cardAutoName(st);
      st.bank = el.dataset.b; if (auto) st.name = "";
      haptic(); back();
    });
  };
  openSheet(`<div class="sheet-title" style="text-align:center">${L("choose_bank")}</div>
    <div class="search"><svg viewBox="0 0 24 24" style="width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><input id="bp-q" placeholder="${L("search_bank")}"></div>
    <div class="card" id="bp-list" style="margin-top:10px"></div>
    <div style="height:8px"></div><button class="btn ghost" id="bp-back">${L("back")}</button>`, (root) => {
    draw(root);
    $("#bp-q", root).oninput = (e) => { q = e.target.value.trim().toLowerCase(); draw(root); };
    $("#bp-back", root).onclick = back;
  });
}

/* ---------------- Navigation ---------------- */
const VIEWS = { home: renderHome, history: renderHistory, report: renderReport, profile: renderProfile, cards: renderCards, goals: renderGoalsView, debts: renderDebtsView };
function go(tab) {
  exitSelect();
  S.tab = tab; S.historyDeleted = false; window.scrollTo(0, 0);
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  tab === "home" ? tg?.BackButton?.hide() : tg?.BackButton?.show();
  render();
}
let RENDER_N = 0;
async function render() {
  const n = ++RENDER_N;
  try { await VIEWS[S.tab](); }
  catch (e) { if (n !== RENDER_N) return; /* a newer screen is already drawn */ $("#view").innerHTML = `<div class="empty">⚠️ ${e.message === "401" ? "Telegram orqali oching / Откройте через Telegram" : "Error " + esc(e.message)}</div>`; }
}
async function reloadMe() {
  const pre = S.preMe; S.preMe = null;
  S.me = pre || await api("/api/me"); S.lang = S.me.user.lang;
  if (S.me.locked) return;
  S.cats = Object.fromEntries(S.me.categories.map((c) => [c.id, c]));
  S.accs = Object.fromEntries(S.me.accounts.map((a) => [a.id, a]));
  S.subs = Object.fromEntries((S.me.subcategories || []).map((x) => [x.id, x]));
}
// Start a read early, in parallel with /api/me; errors (e.g. still locked) just mean "load it normally later".
function prefetch(path) {
  const headers = { "X-Telegram-Init-Data": INIT, "X-App-Token": INIT ? "" : LINK_TOKEN, "X-Pin-Token": sessionStorage.getItem("ph_pin") || "" };
  return fetch(path, { headers }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
}
async function boot() {
  const home = (S.tab || "home") === "home" && OPEN !== "goals" && OPEN !== "debts";
  S.preSum = home ? (S.preSumData ? Promise.resolve(S.preSumData) : prefetch("/api/summary")) : null; S.preSumData = null;
  try { await reloadMe(); }
  catch (e) {
    const hint = INIT ? "Telegram orqali oching / Откройте через Telegram"
      : "Botdagi «Hisobot» tugmasi orqali oching / Откройте через кнопку «Hisobot» в боте";
    const diag = `${esc(e.message)} · sdk:${window.Telegram?.WebApp ? "ok" : "no"} · init:${INIT ? INIT.length : 0} · ${esc(tg?.platform || "?")} ${esc(tg?.version || "")}`;
    $("#view").innerHTML = `<div class="empty">⚠️ ${hint}<br><small style="opacity:.6">${diag}</small>
      <div style="margin-top:18px"><button class="btn" id="reopen" style="display:none">📊 Pulim Hisobot</button></div></div>`;
    fetch("/api/bot").then((r) => r.json()).then(({ username }) => {
      if (!username) return;
      const b = $("#reopen"); b.style.display = "block";
      b.onclick = () => { const u = `https://t.me/${username}?startapp=home`; tg?.openTelegramLink ? tg.openTelegramLink(u) : (location.href = u); };
    }).catch(() => {});
    return;
  }
  if (!boot.claimed) { boot.claimed = true; await claimWindow(); }
  document.documentElement.lang = S.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => el.textContent = L(el.dataset.i18n));
  applyTheme();
  if (S.me.locked) { showLock(); return; }
  // ?open=goals|debts from a bot button: open that screen right away (not home first: two renders race)
  if (OPEN === "goals" || OPEN === "debts") { const o = OPEN; OPEN = ""; go(o); }
  else go(S.tab);
  if (OPEN === "pro") { OPEN = ""; openPro(); }
  if (OPEN === "advisor") { OPEN = ""; openAdvisor(); }
  if (OPEN === "add") { OPEN = ""; openEntrySheet(null, "expense"); }
  if (OPEN === "recurring") { OPEN = ""; openRecurring(); }
}
document.querySelectorAll(".tab").forEach((b) => b.onclick = () => { haptic(); go(b.dataset.tab); });
$("#fab").onclick = () => { haptic("medium"); openEntrySheet(null, "expense"); };
boot();
