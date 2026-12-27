# Chatbot Demo Video

**Write the chat. Get the video.** A Claude skill (and a plain Python script) that turns a chatbot conversation into a vertical demo reel.

<p>
  <img src="docs/clinic-en.gif" width="32%" alt="A dental clinic bot answers a voice note at 11:48 PM and books a visit">
  <img src="docs/real-estate-ar.gif" width="32%" alt="An Arabic real estate bot books a property viewing, laid out right to left">
  <img src="docs/shop-en.gif" width="32%" alt="A shop bot finds an order and moves the delivery to tomorrow">
</p>

You built a bot. Now a client asks what it looks like, and a screen recording of your phone doesn't sell it. This makes the video from a short JSON file: typing, voice notes, buttons, booking cards, message sounds and a closing screen. 1080×1920 MP4, ready for Reels, TikTok, Shorts or a WhatsApp message to a client.

- **Arabic and Urdu are first-class.** Set `"lang": "ar"` and the whole layout turns right to left.
- **Runs on your computer.** No API key, no account, no watermark service.
- **Same script, same video.** Change one line and render again.

## Use it with Claude

```bash
git clone https://github.com/nuvxor-nouman/chatbot-demo-video ~/.claude/skills/chatbot-demo-video
pip install playwright && playwright install chromium
```

You also need [ffmpeg](https://ffmpeg.org/download.html). Then ask Claude:

> Make a demo video of a dental clinic bot that books a patient at midnight.

## Use it without Claude

```bash
python scripts/render.py examples/clinic-en.json -o clinic.mp4
python scripts/render.py examples/clinic-en.json --still 8     # check one frame first
```

A script looks like this:

```json
{
  "lang": "en",
  "theme": "harbor",
  "hook": "It's 11:48 PM. A patient has a toothache.",
  "bot": {"name": "Cedar Dental"},
  "messages": [
    {"from": "user", "text": "is anyone free tomorrow?"},
    {"from": "bot", "text": "These times are open:", "buttons": ["9:00 AM", "4:15 PM"]},
    {"from": "user", "tap": 0},
    {"from": "bot", "card": {"title": "You're booked", "rows": [["When", "Tomorrow, 9:00 AM"]]}}
  ],
  "cta": {"line": "Booked before midnight.", "button": "Try the demo"}
}
```

Every field is explained in [SKILL.md](SKILL.md). There are three themes (`harbor`, `night`, `citrus`), and `accent` sets your brand colour.

## What it is not for

Every chat carries a "Demo chat" label, and the design doesn't copy any real messaging app. Please use it to show what a bot does, not to fake a conversation with a real person.

## Limits

- Voice notes are shown with a waveform and transcript. There is no spoken audio.
- Emoji use your computer's emoji font, so they look a little different on Mac, Windows and Linux.
- Vertical video only for now.

## Contributing

New themes, languages and example scripts are welcome. Run `python -m unittest discover tests` before opening a pull request, and add a still of your change.

## Licence

Code: [MIT](LICENSE). Fonts: IBM Plex Sans Arabic and Bricolage Grotesque, under the SIL Open Font License (see `assets/fonts`).

Made by [Muhammad Nouman Haider](https://nuvxor.com), who builds WhatsApp AI agents at Nuvxor.
