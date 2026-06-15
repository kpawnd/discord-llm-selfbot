# Discord AI Self-Bot

> **⚠️ Against Discord ToS**
> Self-bots violate [Discord's Terms of Service](https://discord.com/terms). Using this can result in your account being permanently banned. This project was built purely as a learning exercise — to explore the Discord API and local LLM integration. Use it at your own risk.

---

A Discord self-bot that runs a local LLM (via [Ollama](https://ollama.com)) on your own account, responding to messages as a configurable human persona. Built to learn how Discord's gateway, user tokens, and conversational AI fit together.

## What I learned

- How Discord's gateway works at the user-account level (vs bot accounts)
- Token storage in Chromium-based apps — DPAPI encryption and AES-256-GCM decryption
- Streaming LLM inference with Ollama's API
- Building a persistent memory system around per-user profile extraction
- Prompt engineering: guardrails, injection prevention, few-shot examples, persona consistency
- Asyncio patterns: per-channel locks, background tasks, rate limiting

## Features

- **LLM-powered responses** — streams replies from a local Ollama model in real time
- **Configurable persona** — name, age, backstory, speaking style, interests, all in `config.json`
- **Per-user profiles** — automatically extracts facts from conversations and builds a memory of each person
- **Conversation history** — maintains context per channel (last 40 messages)
- **Prompt injection guardrails** — regex-based input sanitisation + output filtering
- **Slowmode awareness** — respects channel slowmode delays
- **Auto-messaging** — randomly starts conversations in active channels on a configurable interval
- **Owner commands** — `!llm on/off`, `!llm clear`, `!llm model <name>`, `!llm profile @user`, `!llm reload`, `!llm converse`
- **Token auto-extraction** — `setup.py` pulls your token straight from Discord's local storage on Windows

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running locally
- A model pulled in Ollama — recommended: `qwen2.5:7b`

```
ollama pull qwen2.5:7b
```

## Setup

```
git clone <repo>
cd selfbot
python setup.py
```

`setup.py` installs dependencies, extracts your Discord token automatically (Windows), and writes `config.json`. If auto-extraction fails, it walks you through grabbing the token from DevTools manually.

## Configuration

Copy `config.example.json` to `config.json` and edit:

```json
{
  "token": "YOUR_DISCORD_TOKEN_HERE",
  "prefix": "!",
  "llm": {
    "model": "qwen2.5:7b",
    "enabled": true,
    "respond_in_dms": true,
    "active_channels": [123456789012345678],
    "auto_message": {
      "enabled": false,
      "min_interval": 1800,
      "max_interval": 7200
    },
    "personality": {
      "name": "Alex",
      "age": "22",
      "location": "the UK",
      "occupation": "uni student",
      "traits": "chill, dry humour, sarcastic",
      "interests": "gaming, music production, tech",
      "speaking_style": "lowercase, casual, short replies",
      "backstory": "Second year CS student. Night owl.",
      "extra": ""
    }
  }
}
```

- `active_channels` — list of channel IDs to monitor. Empty list = all channels.
- `auto_message.enabled` — whether Alex randomly starts conversations unprompted.
- `auto_message.min_interval` / `max_interval` — seconds between auto-messages (default 30min–2hr).

## Running

```
python main.py
```

## Owner Commands

All commands are hidden and self-delete. Only visible to the account running the bot.

| Command | Description |
|---|---|
| `!llm` | Show current status (model, profile count, history count) |
| `!llm on` / `!llm off` | Enable or disable responses |
| `!llm clear` | Clear conversation history for the current channel |
| `!llm model <name>` | Switch Ollama model on the fly |
| `!llm profile @user` | Print the stored profile for a user to console |
| `!llm reload` | Reload `config.json` without restarting |
| `!llm converse` | Immediately trigger an auto-message in the current channel |

## Disclaimer

This project is for educational purposes only. It is not intended for use in harassing, deceiving, or manipulating other users. The author takes no responsibility for how this software is used.
