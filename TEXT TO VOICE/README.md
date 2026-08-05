# Wavecast

Free, web-based **text-to-voiceover** studio. Converts scripts into natural neural speech using [edge-tts](https://github.com/rany2/edge-tts) — no paid API keys, only an internet connection on the server.

## Do I need a server?

**Yes.** Wavecast is a full web app, not a static page:

| What | Role |
|------|------|
| **GitHub** | Stores your **source code** (public repo is fine). |
| **A host** (Render, Railway, Fly.io, VPS, your PC) | Runs the **Python server** that talks to edge-tts and returns MP3s. |

GitHub Pages alone **cannot** run this app (no Python, no TTS). Clone the repo anywhere Python runs, or deploy to a free/cheap host.

## Features

- English, **Hindi**, and **Urdu** neural voices
- **Preview voice** and **preview script opening** before full generation
- Up to **10,000 words** per script (split into chunks for long audio)
- Speed / pitch controls, waveform, MP3 download

## Local setup

**Requirements:** Python 3.10+, **ffmpeg** on PATH for long multi-chunk scripts (optional for short text).

```powershell
cd "$env:USERPROFILE\Documents\TEXT TO VOICE"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

Windows ffmpeg: `winget install Gyan.FFmpeg`

## Publish on GitHub

1. Create a **public** repository on GitHub.
2. From the project folder (with `.venv` **not** committed — see `.gitignore`):

```powershell
git init
git add .
git commit -m "Initial Wavecast release"
git branch -M main
git remote add origin https://github.com/YOUR_USER/wavecast.git
git push -u origin main
```

## Deploy so others can use it (free tier)

**Render** (example): connect your GitHub repo, use the included `render.yaml`, or set:

- **Build:** `pip install -r requirements.txt` (+ install ffmpeg on the image)
- **Start:** `uvicorn main:app --host 0.0.0.0 --port $PORT`

Similar options: Railway, Fly.io, PythonAnywhere, or a small VPS.

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/limits` | `{ max_words, chunk_target_chars }` |
| `GET` | `/api/voices` | Curated voices (`group`: English / Hindi / Urdu) |
| `GET` | `/api/voices?all=true` | Full en / hi / ur catalog |
| `POST` | `/api/preview` | `{ voice, rate, pitch, text? }` → sample MP3 |
| `POST` | `/api/generate` | Full script → MP3 + `X-Chunk-Count` |

## License

MIT — free to use and share. Respect Microsoft edge-tts / Edge voice terms of use for production traffic.
