"""Bot texts in Uzbek (Latin) and Russian, plus the built-in categories."""

EXPENSE_CATEGORIES = [
    # key, icon, color, uz, ru
    ("food", "🛒", "#F59E0B", "Oziq-ovqat", "Продукты"),
    ("cafe", "🍽", "#EA580C", "Ovqatlanish", "Питание"),
    ("transport", "🚕", "#3B82F6", "Transport", "Транспорт"),
    ("utilities", "💡", "#EAB308", "Kommunal", "Коммуналка"),
    ("home", "🏠", "#14B8A6", "Uy-ro'zg'or", "Дом и быт"),
    ("clothing", "👕", "#EC4899", "Kiyim", "Одежда"),
    ("health", "💊", "#EF4444", "Salomatlik", "Здоровье"),
    ("education", "🎓", "#6366F1", "Ta'lim", "Образование"),
    ("entertainment", "🎬", "#A855F7", "Ko'ngilochar", "Развлечения"),
    ("mobile", "📱", "#0EA5E9", "Aloqa va internet", "Связь и интернет"),
    ("gifts", "🎁", "#F43F5E", "Sovg'alar", "Подарки"),
    ("other", "📦", "#64748B", "Boshqa", "Другое"),
]

INCOME_CATEGORIES = [
    ("salary", "💼", "#22C55E", "Oylik", "Зарплата"),
    ("business", "🏪", "#10B981", "Biznes", "Бизнес"),
    ("freelance", "💻", "#06B6D4", "Qo'shimcha ish", "Подработка"),
    ("gift_in", "🎁", "#F472B6", "Sovg'a", "Подарок"),
    ("debt_back", "🤝", "#84CC16", "Qarz qaytdi", "Возврат долга"),
    ("other_in", "💰", "#64748B", "Boshqa daromad", "Другой доход"),
]

BUILTIN = {k: {"uz": uz, "ru": ru} for k, _i, _c, uz, ru in EXPENSE_CATEGORIES + INCOME_CATEGORIES}

# Default subcategories: parent key -> [(key, uz, ru, words that point to it)]
SUBCATEGORIES = {
    "food": [("food.bazaar", "Bozor", "Базар", ["bozor", "базар", "rynok", "рынок"]),
             ("food.market", "Supermarket", "Супермаркет", ["korzinka", "makro", "havas", "carrefour", "супермаркет", "magazin", "магазин"]),
             ("food.bread", "Non va sut", "Хлеб и молоко", ["non", "sut", "хлеб", "молок", "кефир", "yogurt", "йогурт"]),
             ("food.meat", "Go'sht", "Мясо", ["go'sht", "gosht", "мясо", "курица", "tovuq"]),
             ("food.fruit", "Meva-sabzavot", "Фрукты и овощи", ["meva", "sabzavot", "фрукт", "овощ", "olma", "яблок"])],
    "cafe": [("cafe.breakfast", "Nonushta", "Завтрак", ["nonushta", "завтрак"]),
             ("cafe.lunch", "Tushlik", "Обед", ["tushlik", "обед"]),
             ("cafe.dinner", "Kechki ovqat", "Ужин", ["kechki", "ужин"]),
             ("cafe.coffee", "Kofe", "Кофе", ["kofe", "кофе", "coffee", "чай", "choy"]),
             ("cafe.delivery", "Yetkazib berish", "Доставка", ["dostavka", "доставк", "yetkazib", "wolt", "express24", "yandex eda"])],
    "transport": [("transport.taxi", "Taksi", "Такси", ["taksi", "taxi", "такси", "yandex go", "uklon", "mytaxi"]),
                  ("transport.fuel", "Yoqilg'i", "Бензин и газ", ["benzin", "бензин", "propan", "metan", "метан", "пропан", "zapravka", "заправк"]),
                  ("transport.public", "Metro va avtobus", "Метро и автобус", ["metro", "метро", "avtobus", "автобус", "проезд"]),
                  ("transport.parking", "Avtoturargoh", "Парковка", ["parkovka", "парковк", "turargoh"]),
                  ("transport.repair", "Avto ta'mir", "Ремонт авто", ["moyka", "мойк", "шиномонтаж", "avto ta'mir", "ремонт авто", "автосервис"])],
    "utilities": [("utilities.power", "Elektr", "Свет", ["svet", "свет", "elektr", "электр"]),
                  ("utilities.gas", "Gaz", "Газ", ["gaz", "газ"]),
                  ("utilities.water", "Suv", "Вода", ["suv", "вода", "voda"]),
                  ("utilities.trash", "Chiqindi", "Вывоз мусора", ["chiqindi", "мусор"])],
    "home": [("home.rent", "Ijara", "Аренда", ["ijara", "аренд", "kvartira", "квартир"]),
             ("home.repair", "Ta'mir", "Ремонт", ["remont", "ремонт", "ta'mir"]),
             ("home.furniture", "Mebel va texnika", "Мебель и техника", ["mebel", "мебел", "техник", "texnika"]),
             ("home.goods", "Xo'jalik mollari", "Хозтовары", ["хозтовар", "бытов", "xo'jalik", "порошок", "посуд"])],
    "clothing": [("clothing.clothes", "Kiyim", "Одежда", ["kiyim", "одежд", "куртк", "платье", "джинс", "футболк", "shim"]),
                 ("clothing.shoes", "Poyabzal", "Обувь", ["poyabzal", "обув", "кроссов", "krossovka", "туфл"]),
                 ("clothing.acc", "Aksessuarlar", "Аксессуары", ["aksessuar", "аксессуар", "сумк", "sumka", "часы"])],
    "health": [("health.pharmacy", "Dorixona", "Аптека", ["dori", "apteka", "аптек", "лекар", "dorixona"]),
               ("health.doctor", "Shifokor", "Врач", ["shifokor", "врач", "doktor", "клиник", "klinika", "анализ"]),
               ("health.dentist", "Stomatolog", "Стоматолог", ["stomatolog", "стомат", "зуб"]),
               ("health.sport", "Sport", "Спорт", ["sport", "спорт", "fitnes", "фитнес", "зал"])],
    "education": [("education.courses", "Kurslar", "Курсы", ["kurs", "курс", "репетитор"]),
                  ("education.books", "Kitoblar", "Книги", ["kitob", "книг"]),
                  ("education.contract", "Kontrakt", "Контракт", ["kontrakt", "контракт", "universitet", "университет"]),
                  ("education.school", "Maktab va bog'cha", "Школа и сад", ["maktab", "школ", "bog'cha", "садик", "детсад"])],
    "entertainment": [("entertainment.cinema", "Kino", "Кино", ["kino", "кино"]),
                      ("entertainment.subs", "Obunalar", "Подписки", ["obuna", "подписк", "netflix", "spotify", "youtube", "telegram premium"]),
                      ("entertainment.travel", "Sayohat", "Путешествия", ["sayohat", "путешеств", "отель", "mehmonxona", "билет"]),
                      ("entertainment.rest", "Dam olish", "Отдых", ["dam olish", "отдых", "парк", "боулинг", "театр"])],
    "mobile": [("mobile.phone", "Mobil aloqa", "Мобильная связь", ["telefon", "телефон", "beeline", "ucell", "uzmobile", "mobiuz", "paynet"]),
               ("mobile.internet", "Internet", "Интернет", ["internet", "интернет", "wifi"])],
    "gifts": [("gifts.gifts", "Sovg'alar", "Подарки", ["sovg'a", "подар"]),
              ("gifts.charity", "Xayriya", "Благотворительность", ["xayriya", "благотвор", "sadaqa", "садака"]),
              ("gifts.events", "To'ylar", "Свадьбы и торжества", ["to'y", "свадьб", "tug'ilgan", "день рожд"])],
    "salary": [("salary.main", "Oylik", "Оклад", ["oylik", "оклад", "зарплат", "maosh"]),
               ("salary.advance", "Avans", "Аванс", ["avans", "аванс"]),
               ("salary.bonus", "Mukofot", "Премия", ["bonus", "бонус", "премия", "mukofot"])],
    "business": [("business.sales", "Savdo", "Продажи", ["savdo", "продаж", "выручк"]),
                 ("business.services", "Xizmatlar", "Услуги", ["xizmat", "услуг"])],
    "freelance": [("freelance.projects", "Loyihalar", "Проекты", ["loyiha", "проект", "заказ", "buyurtma"])],
}
SUB_BUILTIN = {k: {"uz": uz, "ru": ru} for subs in SUBCATEGORIES.values() for k, uz, ru, _w in subs}
SUB_WORDS = {k: w for subs in SUBCATEGORIES.values() for k, _uz, _ru, w in subs}


def subcategory_name(sub, lang: str) -> str:
    if sub is None:
        return ""
    if sub.key and sub.key in SUB_BUILTIN:
        return SUB_BUILTIN[sub.key][lang]
    return sub.name


def category_name(cat, lang: str) -> str:
    if cat is None:
        return BUILTIN["other"][lang]
    if cat.key and cat.key in BUILTIN:
        return BUILTIN[cat.key][lang]
    return cat.name


MONTHS = {
    "uz": ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
    "ru": ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"],
}

T = {
    "welcome": {
        "uz": (
            "Assalomu alaykum, {name}! 👋\n\n"
            "Men <b>Pulim Hisobot</b> — shaxsiy moliya yordamchingizman.\n\n"
            "Xarajat yoki daromadni bitta xabar bilan yozing:\n"
            "✍️ <i>tushlik 45k</i>, <i>taksi 18 000</i>, <i>oylik 6 mln</i>\n"
            "🎙 ovozli xabar yuboring\n"
            "🧾 chek rasmini yuboring\n\n"
            "Qolganini o'zim hisoblayman. Hisobot va statistika — pastdagi «Hisobot» tugmasida. Pro imkoniyatlari: /pro"
        ),
        "ru": (
            "Здравствуйте, {name}! 👋\n\n"
            "Я <b>Pulim Hisobot</b> — ваш помощник по личным финансам.\n\n"
            "Запишите расход или доход одним сообщением:\n"
            "✍️ <i>обед 45к</i>, <i>такси 18 000</i>, <i>зарплата 6 млн</i>\n"
            "🎙 отправьте голосовое\n"
            "🧾 пришлите фото чека\n\n"
            "Остальное посчитаю сам. Отчёты и статистика — по кнопке «Hisobot» внизу. Возможности Pro: /pro"
        ),
    },
    "choose_lang": {"uz": "Tilni tanlang / Выберите язык", "ru": "Tilni tanlang / Выберите язык"},
    "lang_set": {"uz": "✅ Til: O'zbekcha", "ru": "✅ Язык: русский"},
    "open_app": {"uz": "📊 Ochish", "ru": "📊 Открыть"},
    "btn_today": {"uz": "📅 Bugun", "ru": "📅 Сегодня"},
    "btn_month": {"uz": "📊 Oy hisoboti", "ru": "📊 Отчёт за месяц"},
    "btn_balance": {"uz": "💳 Balans", "ru": "💳 Баланс"},
    "btn_help": {"uz": "❓ Yordam", "ru": "❓ Помощь"},
    "help": {
        "uz": (
            "📘 <b>Pulim Hisobot — qo'llanma</b>\n\n"
            "<b>1. Xarajat yozish</b>\n"
            "Botga oddiy xabar yozing, AI summani va kategoriyani o'zi aniqlaydi:\n"
            "• <i>tushlik 45 000</i>\n"
            "• <i>non 6000, sut 14 000, taksi 18k</i> — bir xabarda bir nechta xarajat\n"
            "• <i>kecha benzin 150k</i> — sana bilan\n"
            "Summani <i>45k</i>, <i>45 ming</i>, <i>1,5 mln</i> ko'rinishida ham yozish mumkin.\n\n"
            "<b>2. Daromad</b>\n"
            "• <i>oylik 5 mln</i>, <i>+300k freelance</i>\n\n"
            "<b>3. 🎙 Ovozli xabar</b>\n"
            "Shunchaki gapiring: <i>«bugun bozorga 200 ming, taksiga 30 ming»</i>. Bot nimani eshitganini ham ko'rsatadi.\n\n"
            "<b>4. 🧾 Chek rasmi</b>\n"
            "Chekni rasmga olib yuboring — bot mahsulotlarni va jami summani o'qib, yozib qo'yadi.\n\n"
            "<b>5. 💱 Valyuta</b>\n"
            "<i>kofe 5$</i>, <i>20 dollar</i>, <i>1000 rubl</i> — summa MB kursi bo'yicha so'mga o'tkaziladi.\n\n"
            "<b>6. 💵 Naqd yoki 💳 karta</b>\n"
            "Har bir yozuv ostidagi tugmalar bilan to'lov turini tanlang. Kartani matnda ham aytish mumkin: <i>humo bilan kommunal 210 000</i>.\n"
            "Yozuv ostida yana: 🗂 Kategoriya — o'zgartirish, 🗑 O'chirish.\n\n"
            "<b>7. 📱 Ilova (Hisobot tugmasi)</b>\n"
            "Pastdagi ko'k <b>Hisobot</b> tugmasini bosing:\n"
            "• <b>Asosiy</b> — balans, bugungi va oylik xarajatlar, grafik\n"
            "• <b>Tarix</b> — barcha yozuvlar; tepadagi filtr: kategoriya va davr bo'yicha\n"
            "• <b>＋</b> — yozuvni qo'lda qo'shish\n"
            "• <b>Hisobot</b> — kategoriyalar bo'yicha tahlil\n"
            "• <b>Profil</b> — kategoriyalar, kartalar, byudjetlar, sozlamalar\n\n"
            "<b>8. ⚙️ Profilda</b>\n"
            "• Kartalar: Humo, Uzcard, Uzum, SQB Kapital, dollar karta\n"
            "• Byudjet — kategoriya uchun oylik limit\n"
            "• Kunlik hisobot vaqti, haftalik hisobot, eslatmalar\n"
            "• Til, mavzu (yorug'/qorong'i), asosiy valyuta\n"
            "• 🔒 PIN-kod — ilovaga kirishda so'raladi\n"
            "• Excel'ga yuklab olish, do'stlarga ulashish\n\n"
            "<b>9. Buyruqlar</b>\n"
            "/today — bugun · /week — hafta · /month — oy\n"
            "/balance — balans · /undo — oxirgi yozuvni bekor qilish\n"
            "/lang — til · /resetpin — PIN-kodni o'chirish\n\n"
            "💡 Xato yozildimi? Yozuv ostidagi 🗑 tugmasini bosing yoki /undo yuboring.\n\n"
            "🆘 Savol yoki muammo bo'lsa — pastdagi «Qo'llab-quvvatlash» tugmasini bosing."
        ),
        "ru": (
            "📘 <b>Pulim Hisobot — инструкция</b>\n\n"
            "<b>1. Запись расхода</b>\n"
            "Просто напишите боту, AI сам найдёт сумму и категорию:\n"
            "• <i>обед 45 000</i>\n"
            "• <i>хлеб 6000, молоко 14 000, такси 18к</i> — несколько расходов в одном сообщении\n"
            "• <i>вчера бензин 150к</i> — с датой\n"
            "Сумму можно писать как <i>45к</i>, <i>45 тысяч</i>, <i>1,5 млн</i>.\n\n"
            "<b>2. Доход</b>\n"
            "• <i>зарплата 5 млн</i>, <i>+300к фриланс</i>\n\n"
            "<b>3. 🎙 Голосовое сообщение</b>\n"
            "Просто скажите: <i>«сегодня базар 200 тысяч, такси 30 тысяч»</i>. Бот покажет, что он услышал.\n\n"
            "<b>4. 🧾 Фото чека</b>\n"
            "Сфотографируйте чек и отправьте — бот прочитает товары и итоговую сумму.\n\n"
            "<b>5. 💱 Валюта</b>\n"
            "<i>кофе 5$</i>, <i>20 долларов</i>, <i>1000 рублей</i> — сумма пересчитается в сумы по курсу ЦБ.\n\n"
            "<b>6. 💵 Наличные или 💳 карта</b>\n"
            "Выберите способ оплаты кнопками под записью. Карту можно назвать и в тексте: <i>с хумо коммуналка 210 000</i>.\n"
            "Ещё под записью: 🗂 Категория — изменить, 🗑 Удалить.\n\n"
            "<b>7. 📱 Приложение (кнопка Hisobot)</b>\n"
            "Нажмите синюю кнопку <b>Hisobot</b> внизу слева:\n"
            "• <b>Главная</b> — баланс, расходы за сегодня и месяц, график\n"
            "• <b>История</b> — все записи; фильтр сверху: по категории и периоду\n"
            "• <b>＋</b> — добавить запись вручную\n"
            "• <b>Отчёт</b> — разбор по категориям\n"
            "• <b>Профиль</b> — категории, карты, бюджеты, настройки\n\n"
            "<b>8. ⚙️ В профиле</b>\n"
            "• Карты: Humo, Uzcard, Uzum, SQB Kapital, долларовая карта\n"
            "• Бюджет — месячный лимит на категорию\n"
            "• Время ежедневного отчёта, недельный отчёт, напоминания\n"
            "• Язык, тема (светлая/тёмная), валюта по умолчанию\n"
            "• 🔒 PIN-код — спрашивается при входе в приложение\n"
            "• Выгрузка в Excel, поделиться ботом с друзьями\n\n"
            "<b>9. Команды</b>\n"
            "/today — сегодня · /week — неделя · /month — месяц\n"
            "/balance — баланс · /undo — отменить последнюю запись\n"
            "/lang — язык · /resetpin — сбросить PIN-код\n\n"
            "💡 Записалось не то? Нажмите 🗑 под записью или отправьте /undo.\n\n"
            "🆘 Есть вопрос или проблема? Нажмите кнопку «Поддержка» ниже."
        ),
    },
    "thinking": {"uz": "⏳ Hisoblayapman...", "ru": "⏳ Считаю..."},
    "not_understood": {
        "uz": "🤔 Summani topa olmadim. Masalan: <i>tushlik 45 000</i> yoki <i>taksi 18k</i>",
        "ru": "🤔 Не нашёл сумму. Например: <i>обед 45 000</i> или <i>такси 18к</i>",
    },
    "ai_error": {
        "uz": "⚠️ Hozir AI javob bermadi. Birozdan keyin qayta urinib ko'ring yoki summani matn bilan yozing.\n<i>Sabab: {reason}</i>",
        "ru": "⚠️ AI сейчас не ответил. Попробуйте чуть позже или напишите сумму текстом.\n<i>Причина: {reason}</i>",
    },
    "saved_one": {"uz": "✅ Yozildi", "ru": "✅ Записано"},
    "saved_many": {"uz": "✅ Yozildi: {n} ta", "ru": "✅ Записано: {n}"},
    "total": {"uz": "Jami", "ru": "Итого"},
    "today_spent": {"uz": "Bugun sarflandi", "ru": "Сегодня потрачено"},
    "btn_category": {"uz": "🗂 Kategoriya", "ru": "🗂 Категория"},
    "btn_delete": {"uz": "🗑 O'chirish", "ru": "🗑 Удалить"},
    "btn_account": {"uz": "💳 Hisob", "ru": "💳 Счёт"},
    "deleted": {"uz": "🗑 O'chirildi", "ru": "🗑 Удалено"},
    "nothing_to_undo": {"uz": "Bekor qilinadigan yozuv yo'q", "ru": "Нечего отменять"},
    "choose_category": {"uz": "Kategoriyani tanlang:", "ru": "Выберите категорию:"},
    "choose_account": {"uz": "Hisobni tanlang:", "ru": "Выберите счёт:"},
    "category_changed": {"uz": "✅ Kategoriya o'zgartirildi", "ru": "✅ Категория изменена"},
    "expense": {"uz": "Xarajat", "ru": "Расход"},
    "income": {"uz": "Daromad", "ru": "Доход"},
    "report_title_day": {"uz": "📅 <b>Bugun, {date}</b>", "ru": "📅 <b>Сегодня, {date}</b>"},
    "report_title_week": {"uz": "🗓 <b>So'nggi 7 kun</b>", "ru": "🗓 <b>Последние 7 дней</b>"},
    "report_title_month": {"uz": "📊 <b>{month} oyi</b>", "ru": "📊 <b>{month}</b>"},
    "report_empty": {"uz": "Bu davrda yozuvlar yo'q.", "ru": "За этот период записей нет."},
    "report_spent": {"uz": "Xarajat", "ru": "Расходы"},
    "report_income": {"uz": "Daromad", "ru": "Доходы"},
    "report_top": {"uz": "Kategoriyalar bo'yicha", "ru": "По категориям"},
    "report_forecast": {"uz": "Shu sur'atda oy oxirigacha ~{amount} sarflanadi", "ru": "При таком темпе к концу месяца уйдёт ~{amount}"},
    "balance": {"uz": "💳 <b>Hamyon va kartalarda: {amount}</b>", "ru": "💳 <b>В кошельке и на картах: {amount}</b>"},
    "daily_reminder": {
        "uz": "📝 Bugun hech narsa yozmadingiz. Xarajatlar bo'lgan bo'lsa, bitta xabar bilan yozib qo'ying!",
        "ru": "📝 Сегодня вы ничего не записали. Если были расходы, запишите их одним сообщением!",
    },
    "debt_due_owe_tomorrow": {"uz": "⏰ Ertaga qarzni qaytarish muddati: <b>{person}</b> — {amount}", "ru": "⏰ Завтра срок вернуть долг: <b>{person}</b> — {amount}"},
    "debt_due_owe_today": {"uz": "⏰ Bugun qarzni qaytarish kuni: <b>{person}</b> — {amount}", "ru": "⏰ Сегодня срок вернуть долг: <b>{person}</b> — {amount}"},
    "debt_due_owe_overdue": {"uz": "⚠️ Qarz muddati o'tib ketdi: <b>{person}</b> — {amount}", "ru": "⚠️ Срок долга прошёл: <b>{person}</b> — {amount}"},
    "debt_due_lent_tomorrow": {"uz": "⏰ Ertaga <b>{person}</b> qarzni qaytarishi kerak: {amount}", "ru": "⏰ Завтра <b>{person}</b> должен вернуть долг: {amount}"},
    "debt_due_lent_today": {"uz": "⏰ Bugun <b>{person}</b> qarzni qaytarishi kerak: {amount}", "ru": "⏰ Сегодня <b>{person}</b> должен вернуть долг: {amount}"},
    "debt_due_lent_overdue": {"uz": "⚠️ <b>{person}</b> qarzni o'z vaqtida qaytarmadi: {amount}", "ru": "⚠️ <b>{person}</b> не вернул долг в срок: {amount}"},
    "debt_saved_lent": {"uz": "🤝 Qarzga berildi: <b>{person}</b> — {amount}", "ru": "🤝 Дали в долг: <b>{person}</b> — {amount}"},
    "debt_saved_owe": {"uz": "🤝 Qarz olindi: <b>{person}</b> — {amount}", "ru": "🤝 Взяли в долг: <b>{person}</b> — {amount}"},
    "debt_paid": {"uz": "✅ Qarz bo'yicha to'lov: <b>{person}</b> — {amount}. Qoldi: {left}", "ru": "✅ Платёж по долгу: <b>{person}</b> — {amount}. Осталось: {left}"},
    "debt_closed": {"uz": "🎉 Qarz to'liq yopildi: <b>{person}</b>", "ru": "🎉 Долг закрыт полностью: <b>{person}</b>"},
    "goal_saved": {"uz": "🎯 «{goal}» maqsadiga qo'shildi: {amount}. Yig'ildi: {saved} / {target} ({pct}%)", "ru": "🎯 Отложено на «{goal}»: {amount}. Накоплено: {saved} из {target} ({pct}%)"},
    "goal_none": {"uz": "🎯 Hali maqsad yo'q. Ilovada «Hisoblar → Maqsadlar» bo'limida yarating.", "ru": "🎯 Целей пока нет. Создайте цель в приложении: «Счета → Цели»."},
    "goal_which": {"uz": "🎯 Qaysi maqsadga? Nomini yozing, masalan: «100k iPhone uchun»", "ru": "🎯 На какую цель? Напишите её название, например: «отложил 100к на iPhone»"},
    "btn_open_goals": {"uz": "🎯 Maqsadlar", "ru": "🎯 Цели"},
    "btn_open_debts": {"uz": "🤝 Qarzlar", "ru": "🤝 Долги"},
    "currency": {"uz": "so'm", "ru": "сум"},
    "cash": {"uz": "Naqd", "ru": "Наличные"},
    "card": {"uz": "Karta", "ru": "Карта"},
    "pin_reset": {
        "uz": "🔓 PIN-kod o'chirildi. Ilovani endi kodsiz ochishingiz mumkin.",
        "ru": "🔓 PIN-код сброшен. Приложение теперь открывается без кода.",
    },
    "rate_error": {
        "uz": "⚠️ Markaziy bank kursini olib bo'lmadi. Birozdan keyin qayta urinib ko'ring yoki summani so'mda yozing.",
        "ru": "⚠️ Не удалось получить курс ЦБ. Попробуйте чуть позже или напишите сумму в сумах.",
    },
    "photo_too_big": {"uz": "Rasm juda katta", "ru": "Фото слишком большое"},
}


T.update({
    "support_btn": {"uz": "🆘 Qo'llab-quvvatlash", "ru": "🆘 Поддержка"},
    "support_ask": {
        "uz": "🆘 Muammo yoki savolingizni bitta xabarda yozing (skrinshot ham yuborishingiz mumkin). Biz tez orada javob beramiz.",
        "ru": "🆘 Опишите проблему или вопрос одним сообщением (можно приложить скриншот). Мы скоро ответим.",
    },
    "support_sent": {"uz": "✅ Xabaringiz yuborildi. Javob shu chatga keladi.", "ru": "✅ Сообщение отправлено. Ответ придёт в этот чат."},
    "support_off": {"uz": "Qo'llab-quvvatlash hozircha ulanmagan.", "ru": "Поддержка пока не подключена."},
    "support_reply": {"uz": "💬 <b>Qo'llab-quvvatlash javobi:</b>\n\n{text}", "ru": "💬 <b>Ответ поддержки:</b>\n\n{text}"},
    "pro_btn": {"uz": "👑 Pro", "ru": "👑 Pro"},
    "limit_media": {
        "uz": "🔒 Bugungi ovozli xabar va chek limiti tugadi ({used}/{limit}).\n\n👑 <b>Pro</b> bilan — cheklovsiz. Yoki ertaga davom eting, summani matn bilan ham yozishingiz mumkin.",
        "ru": "🔒 Лимит голосовых и чеков на сегодня закончился ({used}/{limit}).\n\n👑 С <b>Pro</b> — без ограничений. Или продолжите завтра, а пока можно писать сумму текстом.",
    },
    "limit_ai": {
        "uz": "\n\n<i>Bugungi AI limiti tugadi ({limit}/{limit}) — oddiy rejimda yozildi. 👑 Pro bilan AI cheklovsiz.</i>",
        "ru": "\n\n<i>AI-лимит на сегодня закончился ({limit}/{limit}) — записал в простом режиме. 👑 С Pro AI без ограничений.</i>",
    },
    "pro_info": {
        "uz": ("👑 <b>Pulim Hisobot Pro</b>\n\n"
               "• 🎙 Ovozli xabarlar va 🧾 cheklar — cheklovsiz\n"
               "• 🤖 AI tahlil — cheklovsiz\n"
               "• 📊 Excel'ga yuklab olish\n\n"
               "Bepul: kuniga {ai} ta AI yozuv va {media} ta ovoz/chek.\n\n"
               "💳 {month} so'm / oy yoki {year} so'm / yil\n\n"
               "🎁 Do'stingizni taklif qiling: u 3 ta yozuv qilsa — sizga +7 kun Pro."),
        "ru": ("👑 <b>Pulim Hisobot Pro</b>\n\n"
               "• 🎙 Голосовые и 🧾 чеки — без ограничений\n"
               "• 🤖 AI-разбор — без ограничений\n"
               "• 📊 Выгрузка в Excel\n\n"
               "Бесплатно: {ai} AI-записей и {media} голосовых/чеков в день.\n\n"
               "💳 {month} сум / месяц или {year} сум / год\n\n"
               "🎁 Пригласите друга: когда он сделает 3 записи — вам +7 дней Pro."),
    },
    "pro_owner": {"uz": "👑 Pro faol — asoschi sifatida, muddatsiz.", "ru": "👑 Pro активен навсегда — вы основатель."},
    "pro_active": {"uz": "👑 Pro faol — {until} gacha.", "ru": "👑 Pro активен до {until}."},
    "pay_card": {
        "uz": ("💳 <b>Pro — {plan}</b>\n\nSumma: <b>{amount}</b>\nKarta: <code>{card}</code>{holder}\n\n"
               "1. Shu kartaga summani o'tkazing.\n2. To'lov chekining skrinshotini <b>shu xabarga javob qilib</b> yuboring.\n\n"
               "Tekshiruvdan so'ng Pro yoqiladi (odatda bir necha daqiqa)."),
        "ru": ("💳 <b>Pro — {plan}</b>\n\nСумма: <b>{amount}</b>\nКарта: <code>{card}</code>{holder}\n\n"
               "1. Переведите сумму на эту карту.\n2. Отправьте скриншот чека <b>ответом на это сообщение</b>.\n\n"
               "После проверки Pro включится (обычно в течение нескольких минут)."),
    },
    "pay_link": {
        "uz": "💳 <b>Pro — {plan}</b>\n\nSumma: <b>{amount}</b>\n\nPastdagi tugma orqali to'lang (Click, Payme, istalgan karta).",
        "ru": "💳 <b>Pro — {plan}</b>\n\nСумма: <b>{amount}</b>\n\nОплатите по кнопке ниже (Click, Payme, любая карта).",
    },
    "pay_btn": {"uz": "💳 To'lash — {amount}", "ru": "💳 Оплатить — {amount}"},
    "pay_link_proof": {
        "uz": "📎 To'lovdan so'ng chek skrinshotini <b>shu xabarga javob qilib</b> yuboring — tekshirib, Pro'ni yoqamiz.",
        "ru": "📎 После оплаты отправьте скриншот чека <b>ответом на это сообщение</b> — проверим и включим Pro.",
    },
    "plan_month": {"uz": "1 oy", "ru": "1 месяц"},
    "plan_year": {"uz": "1 yil", "ru": "1 год"},
    "pay_proof_got": {"uz": "✅ Chek qabul qilindi. Tekshirib, Pro'ni yoqamiz.", "ru": "✅ Чек получен. Проверим и включим Pro."},
    "pay_ok": {"uz": "🎉 Pro yoqildi — {until} gacha. Rahmat!", "ru": "🎉 Pro включён до {until}. Спасибо!"},
    "pay_rejected": {"uz": "❌ To'lov tasdiqlanmadi. Savol bo'lsa, chekni qayta yuboring.",
                     "ru": "❌ Оплата не подтверждена. Если это ошибка, отправьте чек ещё раз."},
    "pay_card_off": {"uz": "Karta orqali to'lov hozircha yoqilmagan.", "ru": "Оплата переводом пока не подключена."},
})

def t(key: str, lang: str, **kw) -> str:
    s = T[key].get(lang) or T[key]["uz"]
    return s.format(**kw) if kw else s


def money(amount: int, lang: str = "uz") -> str:
    return f"{amount:,}".replace(",", " ") + " " + t("currency", lang)
