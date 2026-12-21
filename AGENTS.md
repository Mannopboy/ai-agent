# Instructions for AI agents installing this repo

Goal: the owner talks to a Telegram agent and Hermes answers from this Windows PC. There are two modes, chosen by the owner at setup
(`.\ORNATISH.cmd kirish` asks first; it is saved as `TG_USER_MODE`):
- **bot** — a BotFather bot: owner chat + computer control + posting to groups/channels the bot admins. No calls, no writing to arbitrary
  contacts, no reading chat history. Needs a bot token (and still api_id/api_hash); no separate SIM.
- **user** — a full userbot (a separate Telegram account): calls, writing to contacts, reading groups/channels. Needs a separate SIM.

`README.md` holds the full human steps (Uzbek); `ORNAT.md` is the single 0→100% guide with the mode choice. Follow the stage order 1-7;
this file adds the rules and the machine-checkable path. Talk to the owner in their own language.

## Rules

1. Steps marked **[ODAM]** belong to the human: creating the Telegram account, my.telegram.org, the AI provider sign-in (`hermes model`),
   `ORNATISH.cmd kirish`, the UAC prompt, the final test messages. Stop, say exactly what to do, wait.
2. Never ask for, read, type, print or log: `api_hash`, the BotFather `bot token`, login codes, 2FA passwords, API keys,
   `%LOCALAPPDATA%\hermes\.env`, `auth.json`, `telegram-user\account.session`. To know whether they exist, use `ORNATISH.cmd holat`; it prints no values.
   The owner picks the mode (bot or user) and types the token/phone-code themselves in `ORNATISH.cmd kirish`.
3. Never open `account.session` from a second process and never run two gateways at once: Telegram may revoke the login.
4. Only numeric ids the owner states themselves go into the owner list. Each listed person fully controls the PC; say so before adding a second one.
5. Do not weaken Hermes' approvals (`approvals.mode`), do not use `--yolo`, do not run the gateway as administrator.
6. Start or restart Hermes only with `.\ORNATISH.cmd ishga`, never with `hermes gateway restart` from your own shell: as a child of your app it is killed when that app updates.
7. Optional parts (`KIRISHDAN-OLDIN.cmd`, which creates scheduled tasks and changes the lid setting) only when the owner asks.

## Procedure

Run from the repo root in PowerShell. Every step is safe to repeat. Exit code 0 = done, 1 = failed, with the reason on the last lines.

| # | Who | Command | Done when |
|---|---|---|---|
| 1 | human | README stage 1 | the owner confirms they have api_id, api_hash, own numeric id, userbot phone |
| 2 | agent or human | Hermes installer, README stage 2 | `hermes --version` works in a new shell |
| 3 | human | `hermes model` | `hermes -z "Faqat 'tayyor' deb javob ber"` answers |
| 4 | agent | `.\ORNATISH.cmd nusxa` | exit 0 |
| 5 | agent | `.\ORNATISH.cmd model` | exit 0; ~780 MB, resumes, run in the background |
| 6 | agent | `.\ORNATISH.cmd sozla` | exit 0; can take 10-20 min the first time, run in the background |
| 7 | human | `.\ORNATISH.cmd kirish` | asks the mode (1 user / 2 bot) first, then the secrets; prints `TAYYOR`; refuses to run without a real console |
| 8 | agent | `.\ORNATISH.cmd ishga` | exit 0 means Telegram reports `connected` |
| 9 | agent | `.\ORNATISH.cmd holat` | exit 0 |
| 10 | human | test messages from README stage 7 | the owner confirms each one |

`.\ORNATISH.cmd holat` changes nothing, lists each part as `OK` or `YOQ` and names the next step: use it to resume a half-finished install.
Do not report success before step 10; until then say which checks were not done.

## When something fails

- Log: `%LOCALAPPDATA%\hermes\logs\gateway.log` (`[phone]` and `[stt]` lines for calls). Mask ids and phone numbers when quoting it.
- `hermes doctor` checks Hermes itself. No answer to messages but `holat` is all OK: test the AI account with step 3's check first.
- The official install address may return 403 on some networks; README stage 2 gives the GitHub copy of the same script.

## Changing the code

- Edit `telegram-user/` here, then `nusxa` and `ishga`. Hermes loads the copy in `%LOCALAPPDATA%\hermes\plugins\telegram-user`.
- The owner check in `adapter.py` (`human.accepts`) and the confirmation gate in `contacts.py` (`Gate`) and the no-deletion check in `guard.py` are the security boundary. Never set `TG_USER_ALLOW_DELETE` yourself. Keep them in code, not in prompts.
- Quick tests: `python -m pytest -q telegram-user/tests`.
- `tests/run_*.py` need Hermes' own Python: run from `%LOCALAPPDATA%\hermes\hermes-agent` with `PYTHONPATH` set to that folder and the `python.exe` of the
  `installs\*\environments\*\venv` that contains `pytgcalls`. They contact no Telegram server. `run_adapter.py` uses a temporary Hermes home.
