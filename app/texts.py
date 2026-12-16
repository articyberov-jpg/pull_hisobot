"""Bot texts in Uzbek (Latin) and Russian, plus the built-in categories."""
import re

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
             ("food.market", "Supermarket", "Супермаркет", ["korzinka", "корзинк", "makro", "макро", "havas", "carrefour", "супермаркет", "magazin", "магазин"]),
             ("food.bread", "Non va pishiriqlar", "Хлеб и выпечка", ["non", "хлеб", "булк", "батон", "лепёш", "лепеш", "лаваш", "patir", "выпечк", "pishiriq", "bulochka", "булочк"]),
             ("food.dairy", "Sut mahsulotlari", "Молочное", ["sut", "молок", "кефир", "yogurt", "йогурт", "сыр", "pishloq", "творог", "tvorog", "qatiq", "катык", "сметан", "qaymoq", "каймак", "smetana"]),
             ("food.meat", "Go'sht", "Мясо", ["go'sht", "gosht", "мясо", "курица", "tovuq"]),
             ("food.fruit", "Meva-sabzavot", "Фрукты и овощи", ["meva", "sabzavot", "фрукт", "овощ", "olma", "яблок"])],
    "cafe": [("cafe.breakfast", "Nonushta", "Завтрак", ["nonushta", "завтрак"]),
             ("cafe.lunch", "Tushlik", "Обед", ["tushlik", "обед"]),
             ("cafe.dinner", "Kechki ovqat", "Ужин", ["kechki", "ужин"]),
             ("cafe.coffee", "Kofe", "Кофе", ["kofe", "кофе", "coffee", "чай", "choy"]),
             ("cafe.delivery", "Yetkazib berish", "Доставка", ["dostavka", "доставк", "yetkazib", "wolt", "express24", "yandex eda"])],
    "transport": [("transport.taxi", "Taksi", "Такси", ["taksi", "taxi", "такси", "yandex go", "uklon", "mytaxi"]),
                  ("transport.fuel", "Yoqilg'i", "Бензин и газ", ["benzin", "бензин", "propan", "metan", "метан", "пропан", "zapravka", "заправ"]),
                  ("transport.public", "Metro va avtobus", "Метро и автобус", ["metro", "метро", "avtobus", "автобус", "проезд"]),
                  ("transport.parking", "Avtoturargoh", "Парковка", ["parkovka", "парковк", "turargoh"]),
                  ("transport.repair", "Avto ta'mir", "Ремонт авто", ["moyka", "мойк", "шиномонтаж", "avto ta'mir", "ремонт авто", "ремонт маш", "автосервис", "mashina ta'mir"])],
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
# Uzbek Cyrillic -> Latin, so "тушлик", "бозор", "қарз" match the same words as "tushlik", "bozor", "qarz"
_CYR = dict(zip("абвгдежзийклмнопрстуфхцчшъьэюяёўқғҳ",
                ["a", "b", "v", "g", "d", "e", "j", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f",
                 "x", "ts", "ch", "sh", "'", "", "e", "yu", "ya", "yo", "o'", "q", "g'", "h"]))


def uz_latin(text: str) -> str:
    low = re.sub(r"(?<![\w'])е", "ye", (text or "").lower())  # "етказиб" -> "yetkazib"
    return "".join(_CYR.get(ch, ch) for ch in low)


def with_latin(low: str) -> str:
    """The text plus its Latin spelling when it has Cyrillic letters."""
    return f"{low}\n{uz_latin(low)}" if re.search(r"[а-яёўқғҳ]", low or "", re.I) else (low or "")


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
            "Qolganini o'zim hisoblayman. Hisobot va statistika — pastdagi «Hisobot» tugmasida. Pro imkoniyatlari: /pro\n"
            "🌐 Tilni o'zgartirish: /lang"
        ),
        "ru": (
            "Здравствуйте, {name}! 👋\n\n"
            "Я <b>Pulim Hisobot</b> — ваш помощник по личным финансам.\n\n"
            "Запишите расход или доход одним сообщением:\n"
            "✍️ <i>обед 45к</i>, <i>такси 18 000</i>, <i>зарплата 6 млн</i>\n"
            "🎙 отправьте голосовое\n"
            "🧾 пришлите фото чека\n\n"
            "Остальное посчитаю сам. Отчёты и статистика — по кнопке «Hisobot» внизу. Возможности Pro: /pro\n"
            "🌐 Сменить язык: /lang"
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
            "📘 <b>Pulim Hisobot — qo'llanma (1/2): bot</b>\n\n"
            "<b>1. Xarajat</b> — botga oddiy yozing, AI summa va kategoriyani o'zi topadi:\n"
            "• <i>tushlik 45 000</i>\n"
            "• <i>non 6000, sut 14 000, taksi 18k</i> — bir xabarda bir nechta\n"
            "• <i>kecha benzin 150k</i> — sana bilan\n"
            "Summa: <i>45k</i>, <i>45 ming</i>, <i>1,5 mln</i>. Subkategoriya ham o'zi tanlanadi: <i>tushlik</i> → Ovqatlanish › Tushlik.\n\n"
            "<b>2. Daromad</b> — <i>oylik 5 mln</i>, <i>+300k freelance</i>\n\n"
            "<b>3. 🎙 Ovoz</b> — <i>«bugun bozorga 200 ming, taksiga 30 ming»</i> deb ayting.\n"
            "<b>4. 🧾 Chek</b> — chekni rasmga olib yuboring, bot mahsulotlarni o'qiydi.\n"
            "<b>5. 💱 Valyuta</b> — <i>kofe 5$</i>, <i>1000 rubl</i> → MB kursi bo'yicha so'mga.\n"
            "<b>6. 💳 Karta</b> — matnda ayting: <i>humo bilan kommunal 210 000</i> yoki yozuv ostidagi tugmalar.\n\n"
            "<b>7. 🤝 Qarzlar</b>\n"
            "• <i>qarzga berdim Alisher 200k</i> — sizga qarzdor\n"
            "• <i>qarz oldim Sanjar 1 mln</i> — siz qarzdorsiz\n"
            "• <i>Alisher qaytardi 50k</i> — qaytarilgan qism\n"
            "Muddatdan bir kun oldin bot eslatadi.\n\n"
            "<b>8. 🎯 Jamg'arma</b> — <i>iPhone uchun 100k yig'dim</i> (maqsad ilovada yaratiladi).\n\n"
            "<b>9. Buyruqlar</b>\n"
            "/today · /week · /month — hisobot\n"
            "/balance — balans · /undo — oxirgi yozuvni bekor qilish\n"
            "/quick — tez-tez xarajatlar tugmalari\n"
            "👑 Pro: /ask — AI'dan xarajatlar haqida so'rash · /advice — hafta tahlili\n"
            "/pro — Pro · /lang — til · /support — yordam xizmati\n\n"
            "💡 Xato bo'ldimi? Bot xabariga javob yozing: «55k», «taksi», «naqd», «kecha» yoki «o'chir»."
        ),
        "ru": (
            "📘 <b>Pulim Hisobot — инструкция (1/2): бот</b>\n\n"
            "<b>1. Расход</b> — просто напишите, AI сам найдёт сумму и категорию:\n"
            "• <i>обед 45 000</i>\n"
            "• <i>хлеб 6000, молоко 14 000, такси 18к</i> — несколько сразу\n"
            "• <i>вчера бензин 150к</i> — с датой\n"
            "Сумма: <i>45к</i>, <i>45 тысяч</i>, <i>1,5 млн</i>. Подкатегория тоже выберется сама: <i>обед</i> → Питание › Обед.\n\n"
            "<b>2. Доход</b> — <i>зарплата 5 млн</i>, <i>+300к фриланс</i>\n\n"
            "<b>3. 🎙 Голос</b> — скажите <i>«сегодня базар 200 тысяч, такси 30 тысяч»</i>.\n"
            "<b>4. 🧾 Чек</b> — сфотографируйте чек, бот прочитает товары и сумму.\n"
            "<b>5. 💱 Валюта</b> — <i>кофе 5$</i>, <i>1000 рублей</i> → в сумы по курсу ЦБ.\n"
            "<b>6. 💳 Карта</b> — назовите в тексте: <i>с хумо коммуналка 210 000</i> или кнопками под записью.\n\n"
            "<b>7. 🤝 Долги</b>\n"
            "• <i>дал в долг Алишеру 200к</i> — вам должны\n"
            "• <i>взял в долг у Санжара 1 млн</i> — вы должны\n"
            "• <i>Алишер вернул 50к</i>, <i>вернул долг Санжару 400к</i> — платёж\n"
            "За день до срока бот напомнит.\n\n"
            "<b>8. 🎯 Накопления</b> — <i>отложил 100к на iPhone</i> (цель создаётся в приложении).\n\n"
            "<b>9. Команды</b>\n"
            "/today · /week · /month — отчёт\n"
            "/balance — баланс · /undo — отменить последнюю запись\n"
            "/quick — кнопки частых трат\n"
            "👑 Pro: /ask — спросить ИИ о своих тратах · /advice — разбор недели\n"
            "/pro — Pro · /lang — язык · /support — поддержка\n\n"
            "💡 Ошиблись? Ответьте на сообщение бота: «55к», «такси», «наличными», «вчера» или «удали»."
        ),
    },
    "help_app": {
        "uz": (
            "📱 <b>Qo'llanma (2/2): ilova</b>\n"
            "Pastdagi ko'k <b>Hisobot</b> tugmasini bosing.\n\n"
            "<b>🏠 Asosiy</b>\n"
            "• Binafsha kartada bugungi xarajat va balans. 👁 ko'z — summalarni yashirish\n"
            "• Kartani <b>yonga suring</b> — har bir kartaning balansi ko'rinadi\n"
            "• Tugmalar: 🎯 Maqsadlar · 🤝 Qarzlar · 📊 Budjet · 💳 Hisoblar\n"
            "• 🧠 AI-maslahatchi (Pro) · 💬 yuqoridagi tugma — botga qanday yozish misollari\n"
            "• Pastda — MB valyuta kurslari\n\n"
            "<b>＋ Yangi yozuv</b> — summa, kategoriya va subkategoriya, karta, sana (📅). Izoh yozsangiz, kategoriya o'zi tanlanadi ✨\n\n"
            "<b>🕘 Tarix</b> — qidiruv, Xarajat/Daromad, kategoriya va davr filtrlari.\n"
            "Yozuvni <b>bosib turing</b> — bir nechtasini tanlab, birdan o'chirish mumkin. O'chirilganlar 🗑 bo'limidan qaytariladi. «Excel» — filtrlangan yozuvlarni yuklab olish (Pro).\n\n"
            "<b>📈 Hisobot</b> — kategoriyalar, kunlar bo'yicha grafik, prognoz, oy maslahati.\n\n"
            "<b>🎯 Maqsadlar</b> — nom, summa, valyuta, sana va rang. «To'ldirish» kartadan pul o'tkazadi, foiz va oyiga qancha kerakligi ko'rinadi.\n\n"
            "<b>🤝 Qarzlar</b> — «Men qarzdorman» va «Menga qarzdor», foiz, muddat, izoh. To'lovlarni qisman kiritish mumkin.\n\n"
            "<b>📊 Budjet</b> — umumiy va kategoriya bo'yicha oylik limit, kuniga qancha sarflash mumkinligi.\n\n"
            "<b>💳 Hisoblar</b> — kartalar plastik ko'rinishida; bank, to'lov tizimi va rangni tanlang.\n\n"
            "<b>👨‍👩‍👧 Umumiy budjet</b> (Pro) — oila bilan bitta budjet: havola orqali 5 tagacha a'zo, har bir yozuvda muallif harfi, Tarixda «Kim» filtri, Hisobotda kim qancha sarflagani. Kartani «🔒 Faqat mening kartam» qilsangiz, uni faqat siz ko'rasiz.\n\n"
            "<b>🔐 Xavfsizlik</b> — PIN-kod va barmoq izi / Face ID bilan kirish.\n\n"
            "<b>👤 Profil</b> — kategoriyalar, bildirishnomalar, til, 🎨 ko'rinish (mavzu, rang, fon), doimiy to'lovlar, do'stni taklif qilish, yordam chati.\n\n"
            "🆘 Savol bo'lsa — pastdagi «Qo'llab-quvvatlash» tugmasi."
        ),
        "ru": (
            "📱 <b>Инструкция (2/2): приложение</b>\n"
            "Нажмите синюю кнопку <b>Hisobot</b> внизу.\n\n"
            "<b>🏠 Главная</b>\n"
            "• На фиолетовой карточке — расход за сегодня и баланс. 👁 глазок прячет суммы\n"
            "• <b>Листайте карточку</b> вбок — видно баланс каждой карты\n"
            "• Кнопки: 🎯 Цели · 🤝 Долги · 📊 Бюджет · 💳 Счета\n"
            "• 🧠 ИИ-советник (Pro) · 💬 кнопка вверху — примеры, как писать боту\n"
            "• Внизу — курсы валют ЦБ\n\n"
            "<b>＋ Новая запись</b> — сумма, категория и подкатегория, карта, дата (📅). Напишите описание — категория подберётся сама ✨\n\n"
            "<b>🕘 История</b> — поиск, Расход/Доход, фильтры по категории и периоду.\n"
            "<b>Удержите</b> запись — можно выбрать несколько и удалить разом. Удалённое возвращается из раздела 🗑. «Excel» — выгрузить отфильтрованные записи (Pro).\n\n"
            "<b>📈 Отчёт</b> — категории, график по дням, прогноз и совет месяца.\n\n"
            "<b>🎯 Цели</b> — название, сумма, валюта, дата и цвет. «Пополнить» переводит деньги с карты, видно процент и сколько откладывать в месяц.\n\n"
            "<b>🤝 Долги</b> — «Я должен» и «Должны мне», проценты, срок, комментарий. Платежи можно вносить частями.\n\n"
            "<b>📊 Бюджет</b> — общий лимит и по категориям, сколько ещё можно тратить в день.\n\n"
            "<b>💳 Счета</b> — карты в виде пластиковых карт; выберите банк, платёжную систему и цвет.\n\n"
            "<b>👨‍👩‍👧 Общий бюджет</b> (Pro) — один бюджет на семью: до 5 участников по ссылке, у записей буква автора, в Истории фильтр «Кто», в Отчёте кто сколько потратил. Карту «🔒 Только моя карта» видите только вы.\n\n"
            "<b>🔐 Безопасность</b> — PIN-код и вход по отпечатку / Face ID.\n\n"
            "<b>👤 Профиль</b> — категории, уведомления, язык, 🎨 оформление (тема, цвет, фон), регулярные платежи, пригласить друга, чат поддержки.\n\n"
            "🆘 Вопрос или проблема — кнопка «Поддержка» ниже."
        ),
    },
    "btn_tutorial": {"uz": "🎬 Video-qo'llanma", "ru": "🎬 Видео-инструкция"},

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
    "reminder_btn": {"uz": "✍️ Xarajat qo'shish", "ru": "✍️ Добавить расход"},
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
    "debt_not_found": {"uz": "🤝 «{person}» bilan ochiq qarz topilmadi, shuning uchun hech narsa yozilmadi.\n\nYangi qarz bo'lsa, shunday yozing: <i>Azizga 200k qarz berdim</i> yoki <i>Sardordan 1 mln qarz oldim</i>.\nShunchaki pul tushgan bo'lsa: <i>+50k</i>",
                       "ru": "🤝 Открытый долг с «{person}» не нашёл, поэтому ничего не записал.\n\nЕсли это новый долг, напишите: <i>дал в долг Азизу 200к</i> или <i>взял в долг у Сардора 1 млн</i>.\nЕсли просто пришли деньги: <i>+50к</i>"},
    "debt_closed": {"uz": "🎉 Qarz to'liq yopildi: <b>{person}</b>", "ru": "🎉 Долг закрыт полностью: <b>{person}</b>"},
    "goal_first_hint": {
        "uz": "🎯 «{name}» maqsadi yaratildi!\n\nEndi uni shu chatdan to'ldirish mumkin — summa va maqsad nomini yozing:\n"
              "• <i>{word} uchun 100k yig'dim</i>\n• <i>{word} uchun 50 ming jamg'ardim</i>\n\n🎤 Ovozli xabar bilan ham ishlaydi.",
        "ru": "🎯 Цель «{name}» создана!\n\nТеперь её можно пополнять прямо из этого чата — напишите сумму и название цели:\n"
              "• <i>отложил 100к на {word}</i>\n• <i>коплю на {word} 50 тысяч</i>\n\n🎤 Голосовым тоже работает."},
    "goal_saved": {"uz": "🎯 «{goal}» maqsadiga qo'shildi: {amount}. Yig'ildi: {saved} / {target} ({pct}%)", "ru": "🎯 Отложено на «{goal}»: {amount}. Накоплено: {saved} из {target} ({pct}%)"},
    "goal_none": {"uz": "🎯 Hali maqsad yo'q. Pastdagi tugma orqali maqsad yarating, so'ng «100k iPhone uchun yig'dim» deb yozing.",
                  "ru": "🎯 Целей пока нет. Создайте цель кнопкой ниже, потом пишите: «отложил 100к на iPhone»."},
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
    "support_ai": {
        "uz": "💬 <b>Pulim Hisobot support:</b>\n\n{text}\n\n<i>Javob yordam bermadimi? Mutaxassisni chaqiring.</i>",
        "ru": "💬 <b>Pulim Hisobot support:</b>\n\n{text}\n\n<i>Не помогло? Позовите специалиста.</i>",
    },
    "support_human_btn": {"uz": "👤 Mutaxassis bilan bog'lanish", "ru": "👤 Связаться со специалистом"},
    "support_sent": {"uz": "✅ Xabaringiz mutaxassisga yuborildi. Jamshid javobi shu chatga keladi.", "ru": "✅ Передал специалисту. Ответ от Жамшида придёт в этот чат."},
    "support_off": {"uz": "Qo'llab-quvvatlash hozircha ulanmagan.", "ru": "Поддержка пока не подключена."},
    "support_reply": {"uz": "👨‍💼 <b>Jamshid (mutaxassis):</b>\n\n{text}", "ru": "👨‍💼 <b>Жамшид (специалист):</b>\n\n{text}"},
    "pro_btn": {"uz": "👑 Pro", "ru": "👑 Pro"},
    "adv_digest_title": {"uz": "🧠 <b>Haftalik tahlil</b>", "ru": "🧠 <b>Разбор недели</b>"},
    "adv_week_total": {"uz": "So'nggi 7 kunda: <b>{total}</b> (undan oldingi 7 kunda {prev})",
                       "ru": "За последние 7 дней: <b>{total}</b> (неделей раньше {prev})"},
    "adv_thinking": {"uz": "🧠 O'ylayapman...", "ru": "🧠 Думаю..."},
    "adv_pro": {"uz": "🧠 Moliyaviy maslahatchi — Pro imkoniyati. Unga xarajatlaringiz haqida savol bering: «noyabrda taksiga qancha ketdi?»",
                "ru": "🧠 ИИ-советник — возможность Pro. Ему можно задавать вопросы о своих тратах: «сколько ушло на такси в ноябре?»"},
    "adv_fail": {"uz": "⚠️ Hozir javob bera olmadim. Birozdan so'ng qayta urinib ko'ring.", "ru": "⚠️ Сейчас не получилось ответить. Попробуйте чуть позже."},
    "adv_empty": {"uz": "Bu hafta yozuvlar yo'q — tahlil uchun ma'lumot kam.", "ru": "За эту неделю записей нет — для разбора мало данных."},
    "adv_ask_hint": {"uz": "Savolingizni yozing, masalan: <i>/ask noyabrda kafega qancha sarfladim?</i>",
                     "ru": "Напишите вопрос, например: <i>/ask сколько я потратил на кафе в ноябре?</i>"},
    "btn_advisor": {"uz": "🧠 Maslahatchi", "ru": "🧠 ИИ-советник"},
    "rec_recorded": {"uz": "🔁 Doimiy to'lov yozildi: {what}", "ru": "🔁 Записал регулярный платёж: {what}"},
    "rec_due_today": {"uz": "🔁 Bugun doimiy to'lov kuni: {what}. To'ladingizmi?", "ru": "🔁 Сегодня регулярный платёж: {what}. Оплатили?"},
    "rec_tomorrow": {"uz": "⏰ Ertaga doimiy to'lov: {what}", "ru": "⏰ Завтра регулярный платёж: {what}"},
    "rec_btn_record": {"uz": "✅ Ha, yozib qo'yish", "ru": "✅ Да, записать"},
    "rec_done": {"uz": "✅ Yozildi", "ru": "✅ Записано"},
    "pro_extend_btn": {"uz": "👑 Pro'ni uzaytirish", "ru": "👑 Продлить Pro"},
    "trial_btn": {"uz": "🎁 {days} kun bepul sinab ko'rish", "ru": "🎁 Попробовать {days} дней бесплатно"},
    "trial_gift": {"uz": "🎁 Sizga <b>{days} kunlik Pro</b> sovg'a — {until} gacha: AI, ovozli xabarlar va cheklar cheklovsiz. Sinab ko'ring!",
                   "ru": "🎁 Вам подарок — <b>Pro на {days} дней</b>, до {until}: AI, голосовые и чеки без ограничений. Попробуйте!"},
    "trial_started": {"uz": "🎉 Pro {until} gacha yoqildi. Yoqimli foydalaning!", "ru": "🎉 Pro включён до {until}. Пользуйтесь!"},
    "trial_used": {"uz": "Bepul sinov muddati allaqachon ishlatilgan.", "ru": "Пробный период уже был использован."},
    "pro_ends_soon": {"uz": "⏳ Pro muddati ertaga tugaydi ({until}). Uzaytirishni xohlaysizmi? AI, ovoz va cheklar cheklovsiz qoladi.",
                      "ru": "⏳ Ваш Pro заканчивается завтра ({until}). Не хотите продлить? Тогда AI, голосовые и чеки останутся без ограничений."},
    "pro_ended": {"uz": "Pro muddati tugadi. Endi bepul tarif: kuniga {ai} ta AI yozuv va {media} ta ovoz/chek. Istalgan vaqtda uzaytirish mumkin 👇",
                  "ru": "Срок Pro закончился. Сейчас бесплатный тариф: {ai} AI-записей и {media} голосовых/чеков в день. Продлить можно в любой момент 👇"},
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
               "• 🤖 AI yozuvlar — cheklovsiz\n"
               "• 🎙 Ovozli xabarlar va 🧾 cheklar — cheklovsiz\n"
               "• 🧠 AI maslahatchi: haftalik tahlil va savollarga javob (/ask)\n"
               "• 🔁 Doimiy to'lovlar: ijara, internet, kredit — o'zi yoziladi, oldindan eslatadi\n"
               "• 📥 Excel'ga yuklab olish\n"
               "• 💜 Loyiha rivojiga yordam\n\n"
               "Bepul: kuniga {ai} ta AI yozuv va {media} ta ovoz/chek{limits}.\n\n"
               "💳 Tariflar:\n{prices}\n\n"
               "🎁 Do'stingizni taklif qiling: u 3 ta yozuv qilsa — sizga +7 kun Pro."),
        "ru": ("👑 <b>Pulim Hisobot Pro</b>\n\n"
               "• 🤖 AI-записи — без ограничений\n"
               "• 🎙 Голосовые и 🧾 чеки — без ограничений\n"
               "• 🧠 ИИ-советник: разбор недели и ответы на вопросы (/ask)\n"
               "• 🔁 Регулярные платежи: аренда, интернет, кредит — записываются сами, бот напоминает заранее\n"
               "• 📥 Выгрузка в Excel\n"
               "• 💜 Поддержка развития проекта\n\n"
               "Бесплатно: {ai} AI-записей и {media} голосовых/чеков в день{limits}.\n\n"
               "💳 Тарифы:\n{prices}\n\n"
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
    "pay_link_click": {
        "uz": "💳 <b>Pro — {plan}</b>\n\nSumma: <b>{amount}</b>\n\nPastdagi tugmani bosing: Click ochiladi. <b>Aynan shu summani</b> kiriting va to'lang.",
        "ru": "💳 <b>Pro — {plan}</b>\n\nСумма: <b>{amount}</b>\n\nНажмите кнопку ниже, откроется Click. Введите <b>именно эту сумму</b> и оплатите.",
    },
    "pay_ussd": {
        "uz": "\n\n📞 Internetsiz: <code>{code}</code> raqamini tering.",
        "ru": "\n\n📞 Без интернета: наберите <code>{code}</code>",
    },
    "pay_btn_click": {"uz": "🔵 Click orqali to'lash — {amount}", "ru": "🔵 Оплатить через Click — {amount}"},
    "pay_link_proof": {
        "uz": "📎 To'lovdan so'ng chek skrinshotini <b>shu xabarga javob qilib</b> yuboring — tekshirib, Pro'ni yoqamiz.",
        "ru": "📎 После оплаты отправьте скриншот чека <b>ответом на это сообщение</b> — проверим и включим Pro.",
    },
    "plan_month": {"uz": "1 oy", "ru": "1 месяц"},
    "plan_year": {"uz": "1 yil", "ru": "1 год"},
    "plan_m3": {"uz": "3 oy", "ru": "3 месяца"},
    "plan_m6": {"uz": "6 oy", "ru": "6 месяцев"},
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
