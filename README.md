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

## Installation and running

Requires Python 3.10+ (3.12 recommended).

1. Create a bot with [@BotFather](https://t.me/BotFather) and get its token.
2. Enable inline mode for the bot: `/setinline` in @BotFather, with a placeholder like `city or timezone`. It powers the timezone autocomplete; without it the timezone can still be set by typing a city name.
3. Install dependencies and create the config file:

   **Linux / macOS**
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   cp .env.example .env
   ```

   **Windows**
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   copy .env.example .env
   ```

4. Put the token into `.env`:

   ```
   BOT_TOKEN=123456:ABC-DEF...
   DB_PATH=bot.db
   ```

5. Start the bot:

   ```bash
   .venv/bin/python -m bot          # Linux / macOS
   .venv\Scripts\python -m bot      # Windows
   ```

The SQLite database is created automatically on first start at `DB_PATH`.

## Deployment (Linux, systemd)

The bot uses long polling, so it needs no domain, HTTPS or open ports — any server with Python and internet access will do.

1. Copy the project to the server (e.g. to `/opt/bdayreminderbot`) and follow steps 3–4 above.
2. Create `/etc/systemd/system/bdayreminderbot.service`:

   ```ini
   [Unit]
   Description=BDayReminderBot
   After=network-online.target
   Wants=network-online.target

   [Service]
   WorkingDirectory=/opt/bdayreminderbot
   ExecStart=/opt/bdayreminderbot/.venv/bin/python -m bot
   Restart=always
   RestartSec=5
   User=bdaybot

   [Install]
   WantedBy=multi-user.target
   ```

   `User` is an unprivileged user that owns the project folder (create it with `sudo useradd -r -s /usr/sbin/nologin bdaybot && sudo chown -R bdaybot /opt/bdayreminderbot`).

3. Enable and start the service:

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now bdayreminderbot
   ```

Useful commands:

```bash
sudo systemctl status bdayreminderbot     # status
sudo journalctl -u bdayreminderbot -f     # logs
sudo systemctl restart bdayreminderbot    # restart after a code update
```

Updating: `git pull`, then `.venv/bin/pip install -r requirements.txt` if dependencies changed, then `restart`.

**Important:** only one instance of the bot may run with a given token — otherwise Telegram returns a polling conflict error. Stop any local instance before deploying. To back up the data, copy the `bot.db` file.

## Development

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Architecture details and design decisions are in [CLAUDE.md](CLAUDE.md).

## License

See [LICENSE](LICENSE).
