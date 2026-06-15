# Discord AI Self-Bot

> **⚠️ This violates Discord's ToS.**
> Running a self-bot can get your account permanently banned. I built this as a personal project to learn — not something I'd recommend running on an account you care about.

---

I wanted to see if I could make a Discord account that responds like a real person using a local LLM. No cloud APIs, no subscriptions — just Ollama running on my machine. The bot holds conversations, remembers things people tell it, and (mostly) doesn't blow its cover.

It's janky in places. The persona bleeds through sometimes. But it was a genuinely fun thing to build and I learned a lot about how Discord actually works under the hood, how to wrangle LLM outputs into something believable, and how fragile "prompt injection guardrails" really are when someone's determined to break them.

## What I picked up along the way

- How Discord's gateway works at the user-account level and why it's different from bot accounts
- How Discord stores tokens on Windows — Chromium's DPAPI + AES-256-GCM encryption stack
- Streaming LLM responses token by token via Ollama's API
- Building a lightweight memory system that extracts facts from conversations and builds per-user profiles over time
- Prompt engineering: guardrails, injection prevention, few-shot examples, keeping a persona consistent across a long conversation
- Asyncio patterns that actually matter in practice — per-channel locks, background tasks, cooldowns, rate limiting

## What it does

- Responds to messages in configured channels as a custom persona you define in `config.json`
- Streams replies from a local Ollama model — no data leaves your machine
- Builds a profile on each person it talks to: what they study, their vibe, topics that came up
- Maintains conversation context per channel (last 40 messages)
- Catches prompt injection attempts before they reach the model
- Respects slowmode, handles rate limits, won't talk over itself
- Randomly starts conversations unprompted if you want it to feel more alive
- Owner-only commands to toggle it on/off, swap models, clear history, inspect profiles

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) running locally
- A model — I used `qwen2.5:7b`, it hallucinates a lot less than the smaller ones

```
ollama pull qwen2.5:7b
```

## Getting started

```
git clone <repo>
cd selfbot
python setup.py
```

`setup.py` handles everything — installs dependencies, pulls your Discord token straight from local storage on Windows (DPAPI-decrypted), and writes `config.json`. If that fails it walks you through the manual DevTools method.

Then just:

```
python main.py
```

## Config

Copy `config.example.json` → `config.json` and fill it in:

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

`active_channels` is a list of channel IDs to monitor. Leave it empty to respond everywhere. `auto_message` controls whether the bot randomly drops messages unprompted — off by default.

## Commands

Hidden, self-deleting, only work from the account running the bot.

| Command | What it does |
|---|---|
| `!llm` | Print status to console |
| `!llm on` / `!llm off` | Toggle responses |
| `!llm clear` | Wipe conversation history for this channel |
| `!llm model <name>` | Hot-swap the Ollama model |
| `!llm profile @user` | Dump what the bot knows about someone |
| `!llm reload` | Reload config without restarting |
| `!llm converse` | Fire an unprompted message right now |

## Disclaimer

Built to learn, not to harass anyone. Don't be weird with it.
