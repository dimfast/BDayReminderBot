# Setup and deployment

- [Creating the bot in Telegram](#1-creating-the-bot-in-telegram)
- [Running locally](#2-running-locally)
- [Deploying to a server (Linux, systemd)](#3-deploying-to-a-server-linux-systemd)
- [Day-to-day operations](#4-day-to-day-operations)
- [Development](#5-development)

## 1. Creating the bot in Telegram

1. Create a bot with [@BotFather](https://t.me/BotFather) (`/newbot`) and save its token.
2. Enable inline mode: `/setinline` → choose the bot → enter a placeholder, e.g. `city or timezone`.
   It powers the timezone autocomplete in `/settings`. Without it the timezone can still be set by typing a city name.

Each bot needs its own token. Only **one** running instance per token is allowed — a second one gets a polling conflict error from Telegram. Stop the local instance before starting the bot on a server.

## 2. Running locally

Requires Python 3.10+ (3.12 recommended).

**Linux / macOS**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # put BOT_TOKEN into .env
.venv/bin/python -m bot
```

**Windows**

```
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python -m bot
```

### Configuration (`.env`)

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | yes | Token from @BotFather |
| `DB_PATH` | no | Path to the SQLite file, default `bot.db` (relative to the working directory) |

The database and its tables are created automatically on first start.

## 3. Deploying to a server (Linux, systemd)

The bot uses long polling: no domain, HTTPS or open ports are needed. systemd starts it at boot (after the network is up), restarts it if it crashes and keeps its logs. It can run alongside other bots on the same server.

The commands below are for Ubuntu/Debian. The bot runs as a dedicated unprivileged user `bdaybot`; the code lives in `/opt/bdayreminderbot/app`.

### 3.1. System packages

```bash
python3 --version                                # must be 3.10+
sudo apt update && sudo apt install -y python3-venv git
```

### 3.2. Service user

```bash
sudo useradd -r -m -d /opt/bdayreminderbot -s /usr/sbin/nologin bdaybot
```

### 3.3. Getting the code

**Public repository:**

```bash
sudo -u bdaybot git clone https://github.com/dimfast/BDayReminderBot.git /opt/bdayreminderbot/app
```

**Private repository** — create a read-only deploy key for the server:

```bash
sudo -u bdaybot mkdir -p /opt/bdayreminderbot/.ssh
sudo -u bdaybot ssh-keygen -t ed25519 -N "" -f /opt/bdayreminderbot/.ssh/id_ed25519
sudo cat /opt/bdayreminderbot/.ssh/id_ed25519.pub
```

Add the printed key on GitHub: repository → Settings → Deploy keys → Add deploy key (leave "Allow write access" off). Then:

```bash
sudo -u bdaybot git clone git@github.com:dimfast/BDayReminderBot.git /opt/bdayreminderbot/app
```

### 3.4. Dependencies

```bash
cd /opt/bdayreminderbot/app
sudo -u bdaybot python3 -m venv .venv
sudo -u bdaybot .venv/bin/pip install -r requirements.txt
```

### 3.5. Token

```bash
sudo -u bdaybot cp .env.example .env
sudo -u bdaybot nano .env          # set BOT_TOKEN
sudo chmod 600 .env
```

### 3.6. Manual test run

```bash
sudo -u bdaybot .venv/bin/python -m bot
```

Send `/start` to the bot in Telegram. If it replies, stop it with `Ctrl+C`.

### 3.7. systemd service

Create `/etc/systemd/system/bdayreminderbot.service`:

```bash
sudo nano /etc/systemd/system/bdayreminderbot.service
```

```ini
[Unit]
Description=BDayReminderBot
After=network-online.target
Wants=network-online.target

[Service]
User=bdaybot
WorkingDirectory=/opt/bdayreminderbot/app
ExecStart=/opt/bdayreminderbot/app/.venv/bin/python -m bot
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now bdayreminderbot
sudo systemctl status bdayreminderbot           # should show "active (running)"
```

## 4. Day-to-day operations

### Status and control

```bash
sudo systemctl status bdayreminderbot      # is it running, since when, last log lines
sudo systemctl restart bdayreminderbot     # restart
sudo systemctl stop bdayreminderbot        # stop
sudo systemctl start bdayreminderbot       # start
sudo systemctl disable bdayreminderbot     # don't start at boot
```

### Logs

```bash
sudo journalctl -u bdayreminderbot -f                 # live log (Ctrl+C to exit)
sudo journalctl -u bdayreminderbot -n 100             # last 100 lines
sudo journalctl -u bdayreminderbot --since today      # today's log
sudo journalctl -u bdayreminderbot --since "1 hour ago"
sudo journalctl -u bdayreminderbot -p err             # errors only
sudo journalctl -u bdayreminderbot -b                 # since the last server boot
```

What to look for:

- `Start polling` / `Run polling for bot @...` — the bot has started and is connected to Telegram.
- `TelegramConflictError` — another instance with the same token is running somewhere.
- `Failed to send reminders to ...` — a Telegram API error while sending; the bot retries in a minute.
- `User ... blocked the bot` — the user blocked the bot, their reminders are skipped.

### Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `status` shows `activating (auto-restart)` with `status=203/EXEC` | systemd can't find the executable in `ExecStart` | Check the paths in the `.service` file: `ExecStart` and `WorkingDirectory` must point to `/opt/bdayreminderbot/app/...`. Then `daemon-reload` and `restart` |
| `inactive (dead)` | The service was never started | `sudo systemctl enable --now bdayreminderbot` |
| `TelegramConflictError` in logs | Another instance with the same token is running (tmux, a terminal, your local machine) | Find it with `ps aux \| grep "python -m bot"` and stop it |
| `BOT_TOKEN is not set` in logs | `.env` is missing or not in `WorkingDirectory` | Create `/opt/bdayreminderbot/app/.env` (step 3.5) |

After any change to the `.service` file run `sudo systemctl daemon-reload` before restarting.

### Updating

```bash
cd /opt/bdayreminderbot/app
sudo -u bdaybot git pull
sudo -u bdaybot .venv/bin/pip install -r requirements.txt   # if dependencies changed
sudo systemctl restart bdayreminderbot
sudo journalctl -u bdayreminderbot -n 20                     # check it started fine
```

### Backups

All data is in one file: `/opt/bdayreminderbot/app/bot.db`. A consistent copy can be taken while the bot is running:

```bash
sudo -u bdaybot sqlite3 /opt/bdayreminderbot/app/bot.db ".backup '/opt/bdayreminderbot/bot-$(date +%F).db'"
```

(`sudo apt install sqlite3` if the command is missing.) To restore: stop the service, replace `bot.db` with the backup, start the service.

### Looking into the database

```bash
sudo -u bdaybot sqlite3 /opt/bdayreminderbot/app/bot.db
```

```sql
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM birthdays;
SELECT * FROM users;
.quit
```

## 5. Development

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

Architecture details and design decisions are in [CLAUDE.md](CLAUDE.md).
