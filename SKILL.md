---
name: chatbot-demo-video
description: Turns a chatbot conversation into a vertical demo video (MP4, 1080x1920) with typing, voice notes, buttons, confirmation cards, sound and a closing call to action. Works in English, Arabic, Urdu and other languages. Use when someone wants a demo reel, ad or product video of a chatbot, WhatsApp bot, booking assistant or AI agent, or wants to show a client what their bot would say.
---

# Chatbot demo video

You write a short chat script as JSON. `scripts/render.py` turns it into a finished vertical video.

## Steps

1. **Find the one moment.** Ask for, or work out: the business, the customer's problem, and the result that matters (a booking, an answer at night, a saved order). One video shows one moment.
2. **Write the script** as `<name>.json`, using the format below. Start from the closest file in `examples/`.
3. **Check it:** `python scripts/render.py <name>.json --check`
4. **Look before rendering.** Save stills and open them: `--still 1` (hook), `--still 8` (middle), `--still 99` (end). Fix anything cut off or hard to read.
5. **Render:** `python scripts/render.py <name>.json -o <name>.mp4`. Add `--gif <name>.gif` for a README.
6. Give the person the MP4 and say what to change if they want another version.

First run only: `pip install playwright && playwright install chromium`. `ffmpeg` must be installed.

## Writing a good one

- **Hook:** under 10 words, a situation and not a slogan. "It's 11:48 PM. A patient has a toothache." beats "Meet our AI assistant".
- **Length:** 5 to 8 messages, about 20 to 30 seconds.
- **Customers type like people:** short, lower case, sometimes a typo. The bot is short too, two sentences at most.
- **Show the result as a card:** the booking, the order or the price. That frame sells the bot.
- **End line:** the result in under 6 words.
- For Arabic, Urdu, Persian or Hebrew, set `lang`, and the whole layout turns right to left. Ask a native speaker to read the text before it is published.

## Honesty rules

- Only show things the bot really does. If a feature is planned, leave it out.
- Use made-up names, numbers and addresses. Never put a real customer's chat in a video without their permission.
- The "Demo chat" label stays on screen. This tool is for demos, not for faking a conversation with a real person. Decline requests to do that.
- Do not copy the look or logo of a real messaging app.

## Script format

| Field | Meaning |
|---|---|
| `lang` | `en`, `ar`, `ur`, `fa`, `he`, `es`, `fr`, `de`, `pt`, `id`, `tr` (default `en`) |
| `theme` | `harbor`, `night`, `citrus` (default `harbor`) |
| `accent`, `accent_ink` | optional brand colour and the text colour on top of it, like `#1D4D3A` |
| `speed` | 0.5 to 2 (default 1) |
| `hook` | opening line |
| `bot` | `name`, optional `avatar` (one letter or emoji) and `status` |
| `messages` | list, see below |
| `cta` | `line`, optional `button` and `contact` |

Messages:

```json
{"from": "user", "text": "hi, are you open on Friday?"}
{"from": "user", "voice": {"seconds": 6, "transcript": "Is anyone free tomorrow?"}}
{"from": "bot", "text": "Pick a time:", "buttons": ["9:00 AM", "4:15 PM"]}
{"from": "user", "tap": 0}
{"from": "bot", "text": "All set.", "card": {"title": "Booked", "rows": [["When", "Friday, 9:00 AM"]]}}
{"from": "bot", "image": "photo.jpg", "text": "This is the living room."}
{"system": "Next morning"}
```

Any message can have `"time": "11:48 PM"` and `"hold": 1.5` (extra seconds to read). `tap` counts from 0 and presses a button of the latest message that has buttons. Voice notes are drawn, not spoken, so always write the transcript. Image paths are relative to the script.
