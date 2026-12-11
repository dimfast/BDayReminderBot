"""All user-facing texts. Handlers never hardcode strings: use t(lang, key, **kwargs)."""

LANGUAGES = {"en": "English", "ru": "Русский"}
DEFAULT_LANGUAGE = "en"

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "start": (
            "Hi! I keep your friends' birthdays and remind you about them.\n\n"
            "Add the first one: <code>/add John 15.03.1995</code>\n"
            "Set your timezone and reminder days in /settings.\n"
            "All commands: /help"
        ),
        "help": (
            "<b>Commands</b>\n"
            "/add — add a birthday\n"
            "   <code>/add John 15.03.1995 likes whisky</code>\n"
            "   or just /add for step-by-step input\n"
            "/list — all birthdays, nearest first\n"
            "/upcoming — birthdays in the next 30 days\n"
            "/edit — edit an entry\n"
            "/delete — delete an entry\n"
            "/settings — reminder days, time, timezone, language\n"
            "/cancel — cancel the current action\n\n"
            "Date format: <code>DD.MM.YYYY</code> or <code>DD.MM</code> (year is optional)."
        ),
        "cancelled": "Cancelled.",
        "nothing_to_cancel": "Nothing to cancel.",
        "add_ask_name": "Whose birthday is it? Send the name.\n/cancel — cancel",
        "add_ask_date": "Send the date as <code>DD.MM.YYYY</code> or <code>DD.MM</code>.",
        "add_ask_note": "Add a note (e.g. gift ideas) or press «Skip».",
        "add_bad_name": "The name must be 1–100 characters. Try again.",
        "add_bad_date": "Can't read this date. Use <code>DD.MM.YYYY</code> or <code>DD.MM</code>, e.g. <code>15.03.1995</code>.",
        "add_bad_note": "The note must be at most 500 characters. Try again.",
        "add_bad_format": (
            "Can't parse that. Format: <code>/add Name DD.MM[.YYYY] [note]</code>\n"
            "Example: <code>/add John 15.03.1995 likes whisky</code>"
        ),
        "added": "Saved: <b>{name}</b> — {date}.",
        "list_empty": "No birthdays yet. Add one with /add.",
        "list_header": "<b>Birthdays ({count})</b>",
        "upcoming_empty": "No birthdays in the next {days} days.",
        "upcoming_header": "<b>Next {days} days</b>",
        "pick_edit": "Which entry do you want to edit?",
        "pick_delete": "Which entry do you want to delete?",
        "not_found": "Entry not found.",
        "edit_choose_field": "{card}\n\nWhat do you want to change?",
        "edit_ask_name": "Send the new name.",
        "edit_ask_date": "Send the new date as <code>DD.MM.YYYY</code> or <code>DD.MM</code>.",
        "edit_ask_note": "Send the new note, or <code>-</code> to remove it.",
        "updated": "Updated:\n\n{card}",
        "delete_confirm": "Delete <b>{name}</b>?",
        "deleted": "Deleted: <b>{name}</b>.",
        "settings": (
            "<b>Settings</b>\n\n"
            "Remind: {offsets}\n"
            "Time: {time}\n"
            "Timezone: {tz}\n"
            "Language: {language}"
        ),
        "ask_offsets": (
            "How many days before the birthday should I remind you? "
            "Send numbers separated by commas, <code>0</code> means on the day itself.\n"
            "Example: <code>7, 3, 0</code>"
        ),
        "bad_offsets": "Send up to 10 numbers from 0 to 365 separated by commas, e.g. <code>7, 3, 0</code>.",
        "ask_time": "At what time should I send reminders? Example: <code>09:00</code>",
        "bad_time": "Use the <code>HH:MM</code> format, e.g. <code>09:00</code>.",
        "ask_tz": (
            "Type your city or timezone (e.g. <code>Berlin</code>, <code>New York</code>, <code>UTC+3</code>), "
            "or press the button to search with autocomplete."
        ),
        "tz_not_found": "Nothing found. Try another city or an offset like <code>UTC+3</code>.",
        "tz_choose": "Choose your timezone:",
        "lang_choose": "Choose a language:",
        "saved": "Saved.",
        "offset_day": "on the day",
        "offset_n": "{n} d. before",
        "when_today": "today",
        "when_tomorrow": "tomorrow",
        "when_in_days": "in {n} days",
        "turns": "turns {age}",
        "reminder_today": "🎉 <b>{name}</b> — birthday today!{age}",
        "reminder_before": "🔔 <b>{name}</b> — birthday {when}, {date}.{age}",
        "reminder_age_today": " Turns {age}.",
        "reminder_age_before": " Turns {age}.",
        "btn_skip": "Skip",
        "btn_name": "Name",
        "btn_date": "Date",
        "btn_note": "Note",
        "btn_yes": "Yes, delete",
        "btn_no": "No",
        "btn_offsets": "Reminder days",
        "btn_time": "Time",
        "btn_tz": "Timezone",
        "btn_lang": "Language",
        "btn_tz_search": "🔍 Search timezone",
        "cmd_add": "Add a birthday",
        "cmd_list": "All birthdays",
        "cmd_upcoming": "Next 30 days",
        "cmd_edit": "Edit an entry",
        "cmd_delete": "Delete an entry",
        "cmd_settings": "Settings",
        "cmd_help": "Help",
        "cmd_cancel": "Cancel current action",
    },
    "ru": {
        "start": (
            "Привет! Я храню дни рождения и напоминаю о них.\n\n"
            "Добавь первый: <code>/add Вася 15.03.1995</code>\n"
            "Часовой пояс и дни напоминаний — в /settings.\n"
            "Все команды: /help"
        ),
        "help": (
            "<b>Команды</b>\n"
            "/add — добавить день рождения\n"
            "   <code>/add Вася 15.03.1995 любит виски</code>\n"
            "   или просто /add — пошаговый ввод\n"
            "/list — все дни рождения, ближайшие сверху\n"
            "/upcoming — дни рождения в ближайшие 30 дней\n"
            "/edit — изменить запись\n"
            "/delete — удалить запись\n"
            "/settings — дни напоминаний, время, часовой пояс, язык\n"
            "/cancel — отменить текущее действие\n\n"
            "Формат даты: <code>ДД.ММ.ГГГГ</code> или <code>ДД.ММ</code> (год необязателен)."
        ),
        "cancelled": "Отменено.",
        "nothing_to_cancel": "Нечего отменять.",
        "add_ask_name": "Чей день рождения? Отправь имя.\n/cancel — отмена",
        "add_ask_date": "Отправь дату в формате <code>ДД.ММ.ГГГГ</code> или <code>ДД.ММ</code>.",
        "add_ask_note": "Добавь заметку (например, идеи подарков) или нажми «Пропустить».",
        "add_bad_name": "Имя должно быть от 1 до 100 символов. Попробуй ещё раз.",
        "add_bad_date": "Не понял дату. Формат <code>ДД.ММ.ГГГГ</code> или <code>ДД.ММ</code>, например <code>15.03.1995</code>.",
        "add_bad_note": "Заметка — не больше 500 символов. Попробуй ещё раз.",
        "add_bad_format": (
            "Не удалось разобрать. Формат: <code>/add Имя ДД.ММ[.ГГГГ] [заметка]</code>\n"
            "Пример: <code>/add Вася 15.03.1995 любит виски</code>"
        ),
        "added": "Сохранено: <b>{name}</b> — {date}.",
        "list_empty": "Пока пусто. Добавь день рождения через /add.",
        "list_header": "<b>Дни рождения ({count})</b>",
        "upcoming_empty": "В ближайшие {days} дней дней рождения нет.",
        "upcoming_header": "<b>Ближайшие {days} дней</b>",
        "pick_edit": "Какую запись изменить?",
        "pick_delete": "Какую запись удалить?",
        "not_found": "Запись не найдена.",
        "edit_choose_field": "{card}\n\nЧто изменить?",
        "edit_ask_name": "Отправь новое имя.",
        "edit_ask_date": "Отправь новую дату в формате <code>ДД.ММ.ГГГГ</code> или <code>ДД.ММ</code>.",
        "edit_ask_note": "Отправь новую заметку или <code>-</code>, чтобы удалить её.",
        "updated": "Обновлено:\n\n{card}",
        "delete_confirm": "Удалить <b>{name}</b>?",
        "deleted": "Удалено: <b>{name}</b>.",
        "settings": (
            "<b>Настройки</b>\n\n"
            "Напоминать: {offsets}\n"
            "Время: {time}\n"
            "Часовой пояс: {tz}\n"
            "Язык: {language}"
        ),
        "ask_offsets": (
            "За сколько дней до дня рождения напоминать? "
            "Отправь числа через запятую, <code>0</code> — в сам день.\n"
            "Пример: <code>7, 3, 0</code>"
        ),
        "bad_offsets": "Отправь до 10 чисел от 0 до 365 через запятую, например <code>7, 3, 0</code>.",
        "ask_time": "Во сколько присылать напоминания? Пример: <code>09:00</code>",
        "bad_time": "Формат <code>ЧЧ:ММ</code>, например <code>09:00</code>.",
        "ask_tz": (
            "Напиши свой город или часовой пояс (например, <code>Москва</code>, <code>Berlin</code>, "
            "<code>UTC+3</code>) или нажми кнопку для поиска с автодополнением."
        ),
        "tz_not_found": "Ничего не нашёл. Попробуй другой город или смещение вида <code>UTC+3</code>.",
        "tz_choose": "Выбери часовой пояс:",
        "lang_choose": "Выбери язык:",
        "saved": "Сохранено.",
        "offset_day": "в день ДР",
        "offset_n": "за {n} дн.",
        "when_today": "сегодня",
        "when_tomorrow": "завтра",
        "when_in_days": "через {n} {days_word}",
        "turns": "исполнится {age}",
        "reminder_today": "🎉 <b>{name}</b> — сегодня день рождения!{age}",
        "reminder_before": "🔔 <b>{name}</b> — день рождения {when}, {date}.{age}",
        "reminder_age_today": " Исполняется {age}.",
        "reminder_age_before": " Исполнится {age}.",
        "btn_skip": "Пропустить",
        "btn_name": "Имя",
        "btn_date": "Дата",
        "btn_note": "Заметка",
        "btn_yes": "Да, удалить",
        "btn_no": "Нет",
        "btn_offsets": "Дни напоминаний",
        "btn_time": "Время",
        "btn_tz": "Часовой пояс",
        "btn_lang": "Язык",
        "btn_tz_search": "🔍 Найти часовой пояс",
        "cmd_add": "Добавить день рождения",
        "cmd_list": "Все дни рождения",
        "cmd_upcoming": "Ближайшие 30 дней",
        "cmd_edit": "Изменить запись",
        "cmd_delete": "Удалить запись",
        "cmd_settings": "Настройки",
        "cmd_help": "Справка",
        "cmd_cancel": "Отменить действие",
    },
}


def t(lang: str, key: str, **kwargs) -> str:
    texts = TEXTS.get(lang, TEXTS[DEFAULT_LANGUAGE])
    return texts[key].format(**kwargs)


def lang_from_telegram(language_code: str | None) -> str:
    return "ru" if (language_code or "").lower().startswith("ru") else DEFAULT_LANGUAGE


def plural_ru(n: int, one: str, few: str, many: str) -> str:
    n = abs(n) % 100
    if 11 <= n <= 14:
        return many
    n %= 10
    if n == 1:
        return one
    if 2 <= n <= 4:
        return few
    return many


def when_phrase(lang: str, days: int) -> str:
    if days == 0:
        return t(lang, "when_today")
    if days == 1:
        return t(lang, "when_tomorrow")
    days_word = plural_ru(days, "день", "дня", "дней")
    return t(lang, "when_in_days", n=days, days_word=days_word)


def offsets_phrase(lang: str, offsets: list[int]) -> str:
    parts = [t(lang, "offset_day") if n == 0 else t(lang, "offset_n", n=n) for n in offsets]
    return ", ".join(parts)
