"""Greetings, "how are you", thanks and off-topic chat in the bot: a short polite answer instead of
"no amount found" or an advisor report. Russian, Uzbek Latin and Uzbek Cyrillic."""
import re

from .texts import uz_latin

_SAME = str.maketrans({"ё": "е", "ʻ": "'", "’": "'", "`": "'", "ʼ": "'", "‘": "'"})


def _norm(text: str) -> str:
    low = (text or "").lower().translate(_SAME)
    if re.search(r"[ўқғҳ]", low) or re.search(r"\b(салом|ассалом|алайкум|рахмат|раҳмат|хайр|қалай|яхши|нима)", low):
        low = uz_latin(low)  # Uzbek Cyrillic -> Latin, so one list covers both
    low = re.sub(r"[^\w' ]+", " ", low)
    return re.sub(r"\s+", " ", low).strip()


# (kind, language, phrases). A short message made only of such phrases gets the answer of its kind.
_PHRASES = {
    "greet": {
        "ru": ["привет", "приветик", "приветствую", "здравствуй", "здравствуйте", "здрасте", "здрасьте", "добрый день",
               "доброе утро", "добрый вечер", "доброй ночи", "доброго дня", "хай", "хелло", "хеллоу", "салют", "салам",
               "салам алейкум", "ассаламу алейкум", "ку", "йо", "hi", "hello", "hey"],
        "uz": ["salom", "assalomu alaykum", "assalomu aleykum", "assalom", "assalomu", "salom alaykum", "salomaleykum",
               "va alaykum assalom", "assalamu alaykum", "assalamu aleykum", "vaalaykum assalom", "xayrli tong", "xayrli kun", "xayrli kech", "hayrli tong",
               "hayrli kun", "hayrli kech", "salomlar", "assalomu alaykum hurmatli"],
    },
    "howare": {
        "ru": ["как дела", "как ты", "как вы", "как жизнь", "как поживаешь", "как поживаете", "как настроение", "как сам",
               "как у тебя дела", "как у вас дела", "что делаешь", "чем занят", "чем занимаешься", "как оно", "как жизнь молодая"],
        "uz": ["qalaysiz", "qalaysan", "qalesiz", "qalesan", "ishlar qalay", "ishlaring qalay", "ishlaringiz qalay",
               "yaxshimisiz", "yaxshimisan", "nima gap", "nima gaplar", "qanday ahvol", "ahvollar qalay", "ahvol qalay",
               "tinchmisiz", "tinchmisan", "charchamayapsizmi", "nima qilyapsan", "nima qilyapsiz"],
    },
    "thanks": {
        "ru": ["спасибо", "спасибо большое", "большое спасибо", "спс", "благодарю", "мерси", "пасиба", "спасибочки", "thanks",
               "thank you", "сенкс"],
        "uz": ["rahmat", "raxmat", "katta rahmat", "rahmat sizga", "tashakkur", "minnatdorman", "rahmat kattakon", "raxmat aka"],
    },
    "bye": {
        "ru": ["пока", "до свидания", "до встречи", "до завтра", "спокойной ночи", "бай", "всего доброго", "удачи", "bye"],
        "uz": ["xayr", "hayr", "ko'rishguncha", "korishguncha", "xayrli tun", "hayrli tun", "salomat bo'ling", "omad"],
    },
    "ok": {
        "ru": ["ок", "окей", "оки", "хорошо", "понятно", "ясно", "ладно", "супер", "класс", "отлично", "круто", "норм",
               "понял", "поняла", "ага", "угу", "ok", "okay"],
        "uz": ["ok", "xo'p", "xop", "tushunarli", "tushundim", "yaxshi", "zo'r", "zor", "ajoyib", "mayli",
               "boldi", "bo'ldi", "kelishdik"],
    },
    "who": {
        "ru": ["кто ты", "ты кто", "вы кто", "кто вы", "ты бот", "ты человек", "ты робот", "как тебя зовут", "как вас зовут",
               "что ты умеешь", "что ты можешь", "что умеешь", "что вы умеете", "ты живой", "ты ии", "ты нейросеть"],
        "uz": ["sen kimsan", "siz kimsiz", "kimsan", "kimsiz", "isming nima", "ismingiz nima", "nima qila olasan",
               "nima qila olasiz", "nimalar qila olasiz", "sen botmisan", "siz botmisiz", "odammisan", "odammisiz"],
    },
}

# Topics a finance bot does not talk about: any of these words in a message without an amount.
_OFFTOPIC = {
    "ru": ["погод", "анекдот", "шутк", "пошути", "стих", "песн", "фильм", "сериал", "футбол", "новост", "политик", "рецепт",
           "переведи", "перевод", "домашк", "домашнее задание", "гороскоп", "люблю тебя", "любишь", "скучно", "поболтаем",
           "давай поговорим", "расскажи сказку", "сказк", "игра", "поиграем", "кто выиграл", "президент", "напиши сочинение",
           "реши задачу", "как приготовить", "ты красивый", "женись", "выйди за меня"],
    "uz": ["ob-havo", "ob havo", "obhavo", "latifa", "hazil", "she'r", "sher ayt", "qo'shiq", "qoshiq", "kino", "serial",
           "futbol", "yangilik", "siyosat", "retsept", "tarjima", "uy vazifa", "goroskop", "seni sevaman", "zerikdim",
           "gaplashaylik", "ertak", "o'yin", "oyin", "prezident", "insho yoz", "masala yech", "qanday pishiriladi"],
}

# A finance word keeps a message for the parser / advisor even when it also says "привет".
_FINANCE = re.compile(r"(сум|so'm|som|долл|\$|расход|доход|трат|потрат|баланс|карт|бюджет|цел[ьи]|долг|кредит|зарплат|"
                      r"xarajat|daromad|balans|karta|byudjet|maqsad|qarz|kredit|maosh|oylik|pul|деньг|копил|jamg'arma)")

REPLIES = {
    "greet": {
        "ru": "👋 Привет! Я <b>Pulim Hisobot</b> — помощник по личным финансам.\n\nНапишите трату или доход, например: "
              "<i>обед 45к</i>, <i>зарплата 8 млн</i>. Можно голосовым или фото чека.",
        "uz": "👋 Salom! Men <b>Pulim Hisobot</b> — shaxsiy moliya yordamchingizman.\n\nXarajat yoki daromadni yozing, "
              "masalan: <i>tushlik 45k</i>, <i>oylik 8 mln</i>. Ovozli xabar yoki chek rasmi ham bo'ladi.",
    },
    "howare": {
        "ru": "😊 Спасибо, у меня всё отлично — слежу за вашими финансами!\n\nЗаписать что-нибудь? Например: <i>такси 25к</i>",
        "uz": "😊 Rahmat, yaxshi — moliyangizni kuzatib turibman!\n\nBiror narsa yozamizmi? Masalan: <i>taksi 25k</i>",
    },
    "thanks": {
        "ru": "🙏 Пожалуйста! Обращайтесь в любое время.",
        "uz": "🙏 Arzimaydi! Istalgan vaqtda murojaat qiling.",
    },
    "bye": {
        "ru": "👋 До встречи! Не забывайте записывать траты — так легче копить.",
        "uz": "👋 Ko'rishguncha! Xarajatlarni yozib borishni unutmang — shunda jamg'arish osonroq.",
    },
    "ok": {
        "ru": "👌 Хорошо! Если что — просто напишите трату, например <i>кофе 20к</i>.",
        "uz": "👌 Yaxshi! Kerak bo'lsa, xarajatni yozing, masalan <i>kofe 20k</i>.",
    },
    "who": {
        "ru": "🤖 Я <b>Pulim Hisobot</b> — бот для учёта личных финансов.\n\nУмею: записывать расходы и доходы текстом, "
              "голосом и по фото чека, вести карты, цели и долги, показывать отчёты и отвечать на вопросы о ваших тратах. "
              "Подсказки — /help.",
        "uz": "🤖 Men <b>Pulim Hisobot</b> — shaxsiy moliya hisobi uchun botman.\n\nXarajat va daromadlarni matn, ovoz va "
              "chek rasmi orqali yozaman, kartalar, maqsadlar va qarzlarni yuritaman, hisobotlar ko'rsataman. Yordam — /help.",
    },
    "offtopic": {
        "ru": "🙂 Извините, я финансовый помощник и могу помочь только с учётом денег: расходы, доходы, цели, долги и отчёты.\n\n"
              "Например: <i>обед 45к</i> или <i>сколько я потратил на такси?</i>",
        "uz": "🙂 Kechirasiz, men moliyaviy yordamchiman va faqat pul hisobi bo'yicha yordam bera olaman: xarajatlar, "
              "daromadlar, maqsadlar, qarzlar va hisobotlar.\n\nMasalan: <i>tushlik 45k</i> yoki <i>taksiga qancha sarfladim?</i>",
    },
}


def classify(text: str) -> tuple[str, str] | None:
    """(kind, language of the phrase) for small talk, or None when the message may be about money."""
    low = _norm(text)
    if not low or re.search(r"\d", low) or _FINANCE.search(low) or len(low.split()) > 9:
        return None
    rest, found = f" {low} ", []
    for kind in ("who", "howare", "greet", "thanks", "bye", "ok"):  # longer, more specific phrases first
        for lang in ("uz", "ru"):
            for p in sorted(_PHRASES[kind][lang], key=len, reverse=True):
                if f" {p} " in rest:
                    rest = rest.replace(f" {p} ", " ")
                    found.append((kind, lang))
    leftover = [w for w in rest.split() if w not in ("бот", "bot", "дружище", "друг", "aka", "opa", "uka", "brat", "брат",
                                                    "а", "и", "ну", "же", "у", "тебя", "вас", "sizda", "senda", "va", "ham")]
    if found and len(leftover) <= 1:
        order = ["who", "howare", "thanks", "bye", "greet", "ok"]  # "привет, как дела" -> answer "how are you"
        kind, lang = min(found, key=lambda f: order.index(f[0]))
        return kind, lang
    for lang, words in _OFFTOPIC.items():
        if any(w in low for w in words):
            return "offtopic", lang
    return None


def reply(text: str, user_lang: str) -> str | None:
    hit = classify(text)
    if not hit:
        return None
    kind, lang = hit
    # a Russian-speaking user who writes "salom" still gets Russian; the phrase decides only for neutral words
    lang = user_lang if kind in ("ok", "offtopic") or lang not in ("ru", "uz") else lang
    return REPLIES[kind][lang]
