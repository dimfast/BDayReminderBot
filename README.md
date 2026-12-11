# BDayReminderBot

A Telegram bot that stores birthdays and reminds you about them in advance. Works in private chats only; the interface is available in English and Russian.

## Features

### Adding birthdays — `/add`

In one line:

```
/add John Smith 15.03.1995 likes whisky
```

Everything before the date is the name (can be several words), everything after it is an optional note. The date format is `DD.MM.YYYY` or `DD.MM`: the year is optional, but if it's given, the bot shows how old the person is turning.

Or step by step: send `/add` without arguments and the bot will ask for the name, the date and a note in turn (the note can be skipped with a button or `/skip`).

### Viewing

- `/list` — all birthdays, nearest first, with notes and ages.
- `/upcoming` — birthdays in the next 30 days.

### Editing and deleting

- `/edit` — pick an entry with a button, then a field: name, date or note (`-` removes the note).
- `/delete` — pick an entry and confirm.

### Reminders

The bot sends a message the configured number of days before a birthday, for example:

> 🔔 **John Smith** — birthday in 3 days, 15.03. Turns 32.

Several reminders due on the same day arrive as one message. A reminder is never sent twice; if the bot was down at the scheduled time, the reminder is sent later the same day. For people born on February 29, the birthday falls on February 28 in non-leap years.

### Settings — `/settings`

| Setting | Default | How to change |
|---|---|---|
| Days before the birthday | 7 days, 3 days and on the day | comma-separated numbers, `0` = on the day: `7, 3, 0` |
| Send time | 09:00 | `HH:MM` |
| Timezone | UTC | autocomplete search, or type a city / offset (`Berlin`, `New York`, `UTC+3`) |
| Language | from the Telegram app language | English or Russian |

### Other

- `/help` — list of commands.
- `/cancel` — cancel the current action (e.g. step-by-step adding).

## Tech stack

Python 3.10+, [aiogram 3](https://docs.aiogram.dev/), SQLite.

## Setup and deployment

Installation, running locally, deploying to a server with systemd, updating, logs and backups — see [DEPLOYMENT.md](DEPLOYMENT.md).

## License

See [LICENSE](LICENSE).
