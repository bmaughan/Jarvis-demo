# Jarvis CRE — Demo Setup

## What's in this folder

| File | Purpose |
|------|---------|
| `jarvis-lake-county-cre.html` | The full Jarvis demo app |
| `launch_jarvis.py` | The launcher — stores your key safely, opens the app |
| `.jarvis_key` | Created automatically — holds your API key (never share this file) |

---

## First-time setup (30 seconds)

**Requirements:** Python 3.7 or later — already installed on Mac and most Windows machines.

1. Put both files in the same folder on your laptop (e.g. `Desktop/jarvis-demo/`)
2. Open Terminal (Mac) or Command Prompt (Windows)
3. Navigate to the folder:
   ```
   cd ~/Desktop/jarvis-demo
   ```
4. Run the launcher:
   ```
   python3 launch_jarvis.py
   ```
5. Paste your Anthropic API key when prompted — it saves automatically

Jarvis opens in your browser. Done.

---

## Every demo after that

Just double-click `launch_jarvis.py` or run:
```
python3 launch_jarvis.py
```

Your key is remembered. Jarvis opens in 2 seconds, no prompts.

---

## Going fullscreen for a TV/monitor

Once Jarvis is open in the browser:
- **Mac:** `Control + Command + F`
- **Windows:** `F11`
- **Zoom in** if needed: `Command +` (Mac) or `Ctrl +` (Windows)

---

## Resetting your API key

Delete the `.jarvis_key` file in the demo folder and run the launcher again.

---

## Security notes

- Your API key is stored in `.jarvis_key` with owner-only file permissions (chmod 600)
- It is never written into the HTML file
- It is only sent to `api.anthropic.com` — nowhere else
- Do not share `.jarvis_key` or commit it to any repository

---

## Troubleshooting

**"python3 not found"** — Try `python launch_jarvis.py` instead (Windows)

**"Port already in use"** — Another server is running on port 8742. Close it or restart your computer.

**App opens but AI doesn't respond** — Check your API key is valid at console.anthropic.com

**Fonts don't load** — You need an internet connection for Google Fonts and the Anthropic API
