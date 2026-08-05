# Wavecast

**Wavecast** is an open-source web application that converts text into natural-sounding AI voiceovers using Microsoft Edge Neural Voices through **edge-tts**. It provides a clean web interface for generating downloadable MP3 files without requiring paid text-to-speech API keys. The only requirement is a Python server with an internet connection.

---

## Features

* High-quality neural text-to-speech
* English, Hindi, and Urdu voice support
* Voice preview before generation
* Script preview before full synthesis
* Support for scripts up to 10,000 words
* Automatic chunking for long scripts
* Adjustable speech rate and pitch
* MP3 audio generation and download
* Audio waveform visualization
* Responsive web interface
* Open-source and free to use

---

## Architecture

Wavecast is a server-side web application.

| Component        | Purpose                                                                 |
| ---------------- | ----------------------------------------------------------------------- |
| GitHub           | Stores the project source code                                          |
| Python Server    | Processes requests and generates speech using edge-tts                  |
| Hosting Provider | Runs the application (Render, Railway, Fly.io, VPS, or your own server) |

GitHub Pages cannot host this application because it does not support Python or server-side execution.

---

## Requirements

* Python 3.10 or later
* pip
* Internet connection
* FFmpeg (recommended for long scripts)

FFmpeg is optional for short voiceovers but required for merging audio generated from multiple chunks.

---

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/wavecast.git
cd wavecast
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Linux/macOS**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

---

## Installing FFmpeg

### Windows

```powershell
winget install Gyan.FFmpeg
```

Verify installation:

```bash
ffmpeg -version
```

---

## Deployment

Wavecast can be deployed on any platform capable of running Python applications.

Supported platforms include:

* Render
* Railway
* Fly.io
* PythonAnywhere
* VPS
* Self-hosted servers

Example Render configuration:

**Build Command**

```bash
pip install -r requirements.txt
```

**Start Command**

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

For long-script support, ensure FFmpeg is installed on the deployment environment.

---

## Publishing to GitHub

Initialize and push the repository:

```bash
git init
git add .
git commit -m "Initial Wavecast release"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/wavecast.git
git push -u origin main
```

Ensure that `.venv` is excluded in `.gitignore`.

---

## API

| Method | Endpoint               | Description                    |
| ------ | ---------------------- | ------------------------------ |
| GET    | `/api/limits`          | Returns application limits     |
| GET    | `/api/voices`          | Returns curated voice list     |
| GET    | `/api/voices?all=true` | Returns complete voice catalog |
| POST   | `/api/preview`         | Generates a preview MP3        |
| POST   | `/api/generate`        | Generates the final MP3        |

Example preview request:

```json
{
  "voice": "...",
  "rate": 0,
  "pitch": 0,
  "text": "Hello world"
}
```

Example generation request:

```json
{
  "voice": "...",
  "rate": 0,
  "pitch": 0,
  "text": "Your script..."
}
```

The generation endpoint returns an MP3 file and includes the `X-Chunk-Count` response header indicating the number of processed chunks.

---

## Project Structure

```text
wavecast/
├── static/
├── templates/
├── main.py
├── requirements.txt
├── render.yaml
├── README.md
└── .gitignore
```

---

## License

This project is licensed under the MIT License.

Please ensure your usage complies with the Microsoft Edge Neural Voices and edge-tts terms of service.
