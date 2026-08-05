"""

Wavecast — free text-to-voiceover API (edge-tts + FastAPI).

"""



from __future__ import annotations



import asyncio

import io

import re

import shutil

import subprocess

import tempfile

from pathlib import Path

from typing import Annotated



import edge_tts

from fastapi import FastAPI, HTTPException, Query

from fastapi.middleware.cors import CORSMiddleware

from fastapi.responses import FileResponse, Response

from pydantic import BaseModel, Field, field_validator



APP_DIR = Path(__file__).resolve().parent

STATIC_DIR = APP_DIR / "static"



MAX_WORDS = 10_000

PREVIEW_MAX_CHARS = 600

CHUNK_TARGET = 1_800



CURATED_VOICES: list[dict[str, str]] = [

    {"id": "en-US-JennyNeural", "label": "Jenny — US English (Female)", "group": "English"},

    {"id": "en-US-GuyNeural", "label": "Guy — US English (Male)", "group": "English"},

    {"id": "en-US-AriaNeural", "label": "Aria — US English (Female)", "group": "English"},

    {"id": "en-US-AndrewNeural", "label": "Andrew — US English (Male)", "group": "English"},

    {"id": "en-GB-SoniaNeural", "label": "Sonia — UK English (Female)", "group": "English"},

    {"id": "en-GB-RyanNeural", "label": "Ryan — UK English (Male)", "group": "English"},

    {"id": "en-AU-NatashaNeural", "label": "Natasha — Australian (Female)", "group": "English"},

    {"id": "en-AU-WilliamNeural", "label": "William — Australian (Male)", "group": "English"},

    {"id": "en-IN-NeerjaNeural", "label": "Neerja — Indian English (Female)", "group": "English"},

    {"id": "en-IN-PrabhatNeural", "label": "Prabhat — Indian English (Male)", "group": "English"},

    {"id": "hi-IN-SwaraNeural", "label": "Swara — Hindi (Female)", "group": "Hindi"},

    {"id": "hi-IN-MadhurNeural", "label": "Madhur — Hindi (Male)", "group": "Hindi"},

    {"id": "ur-PK-UzmaNeural", "label": "Uzma — Urdu Pakistan (Female)", "group": "Urdu"},

    {"id": "ur-PK-AsadNeural", "label": "Asad — Urdu Pakistan (Male)", "group": "Urdu"},

    {"id": "ur-IN-GulNeural", "label": "Gul — Urdu India (Female)", "group": "Urdu"},

    {"id": "ur-IN-SalmanNeural", "label": "Salman — Urdu India (Male)", "group": "Urdu"},

]



VOICE_SAMPLES: dict[str, str] = {

    "en": "This is a preview of your selected Wavecast voice. Adjust speed and pitch, then generate your full script.",

    "hi": "यह आपकी चुनी हुई वेवकास्ट आवाज़ का पूर्वावलोकन है।",

    "ur": "یہ آپ کی منتخب Wavecast آواز کا پیش نظارہ ہے۔",

}



SENTENCE_END = re.compile(r"(?<=[.!?؟।])\s+")

WORD_PATTERN = re.compile(r"\S+")





class GenerateRequest(BaseModel):

    text: str = Field(..., min_length=1)

    voice: str = Field(..., min_length=1)

    rate: Annotated[int, Field(ge=-50, le=50)] = 0

    pitch: Annotated[int, Field(ge=-50, le=50)] = 0



    @field_validator("text")

    @classmethod

    def validate_text(cls, value: str) -> str:

        cleaned = value.strip()

        if not cleaned:

            raise ValueError("Text cannot be empty.")

        words = count_words(cleaned)

        if words > MAX_WORDS:

            raise ValueError(f"Text exceeds the {MAX_WORDS:,} word limit ({words:,} words).")

        return cleaned





class PreviewRequest(BaseModel):

    voice: str = Field(..., min_length=1)

    rate: Annotated[int, Field(ge=-50, le=50)] = 0

    pitch: Annotated[int, Field(ge=-50, le=50)] = 0

    text: str | None = None





app = FastAPI(title="Wavecast", version="1.1.0")



app.add_middleware(

    CORSMiddleware,

    allow_origins=["*"],

    allow_methods=["*"],

    allow_headers=["*"],

)





def count_words(text: str) -> int:

    return len(WORD_PATTERN.findall(text))





def format_rate(percent: int) -> str:

    return f"{percent:+d}%"





def format_pitch(hz: int) -> str:

    return f"{hz:+d}Hz"





def voice_locale_key(voice_id: str) -> str:

    lower = voice_id.lower()

    if lower.startswith("hi-"):

        return "hi"

    if lower.startswith("ur-"):

        return "ur"

    return "en"





def default_sample(voice_id: str) -> str:

    return VOICE_SAMPLES[voice_locale_key(voice_id)]





def preview_text_from_input(raw: str | None, voice_id: str) -> str:

    if raw and raw.strip():

        text = raw.strip()

        if len(text) > PREVIEW_MAX_CHARS:

            window = text[:PREVIEW_MAX_CHARS]

            split_at = max(window.rfind(". "), window.rfind("! "), window.rfind("? "))

            if split_at > 80:

                text = window[: split_at + 1].strip()

            else:

                text = window.rstrip() + "…"

        return text

    return default_sample(voice_id)





def split_on_sentences(text: str, max_len: int = CHUNK_TARGET) -> list[str]:

    text = text.strip()

    if len(text) <= max_len:

        return [text]



    chunks: list[str] = []

    remaining = text



    while remaining:

        if len(remaining) <= max_len:

            chunks.append(remaining)

            break



        window = remaining[:max_len]

        split_at = -1



        for match in reversed(list(SENTENCE_END.finditer(window))):

            split_at = match.end()

            if split_at > 0:

                break



        if split_at <= 0:

            split_at = window.rfind(" ")

            if split_at <= 0:

                split_at = max_len



        piece = remaining[:split_at].strip()

        if piece:

            chunks.append(piece)

        remaining = remaining[split_at:].strip()



    return chunks





async def synthesize_to_bytes(text: str, voice: str, rate: str, pitch: str) -> bytes:

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:

        dest = Path(tmp.name)

    try:

        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)

        await communicate.save(str(dest))

        return dest.read_bytes()

    finally:

        dest.unlink(missing_ok=True)





def stitch_mp3_files(paths: list[Path]) -> bytes:

    if len(paths) == 1:

        return paths[0].read_bytes()



    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:

        raise RuntimeError("ffmpeg not found on PATH")



    with tempfile.TemporaryDirectory(prefix="wavecast_stitch_") as work:

        work_path = Path(work)

        list_file = work_path / "concat.txt"

        out_file = work_path / "output.mp3"



        lines = []

        for path in paths:

            posix = path.resolve().as_posix().replace("'", "'\\''")

            lines.append(f"file '{posix}'")

        list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")



        result = subprocess.run(

            [

                ffmpeg,

                "-y",

                "-f",

                "concat",

                "-safe",

                "0",

                "-i",

                str(list_file),

                "-c",

                "copy",

                str(out_file),

            ],

            capture_output=True,

            text=True,

        )

        if result.returncode != 0:

            raise RuntimeError(result.stderr.strip() or "ffmpeg concat failed")



        return out_file.read_bytes()





@app.get("/")

async def serve_index() -> FileResponse:

    index_path = STATIC_DIR / "index.html"

    if not index_path.is_file():

        raise HTTPException(status_code=404, detail="Frontend not found.")

    return FileResponse(index_path)





@app.get("/api/limits")

async def limits() -> dict[str, int]:

    return {"max_words": MAX_WORDS, "chunk_target_chars": CHUNK_TARGET}





@app.get("/api/voices/grouped")

async def list_voices_grouped(

    all_catalog: bool = Query(default=False, alias="all"),

) -> dict[str, list[dict[str, str]]]:

    voices = await list_voices(all_catalog=all_catalog)

    grouped: dict[str, list[dict[str, str]]] = {

        "English": [],

        "Hindi": [],

        "Urdu": [],

    }

    for voice in voices:

        bucket = voice.get("group", "English")

        if bucket not in grouped:

            grouped[bucket] = []

        grouped[bucket].append(voice)

    return grouped



@app.get("/api/voices")

async def list_voices(

    all_catalog: bool = Query(default=False, alias="all"),

) -> list[dict[str, str]]:

    if not all_catalog:

        return CURATED_VOICES



    try:

        voices = await edge_tts.list_voices()

    except Exception as exc:

        raise HTTPException(

            status_code=502,

            detail=f"Could not fetch voice catalog: {exc}",

        ) from exc



    filtered = [

        v

        for v in voices

        if v.get("Locale", "").lower().startswith(("en", "hi", "ur"))

    ]

    filtered.sort(key=lambda v: (v.get("Locale", ""), v.get("ShortName", "")))



    def group_for(locale: str) -> str:

        loc = locale.lower()

        if loc.startswith("hi"):

            return "Hindi"

        if loc.startswith("ur"):

            return "Urdu"

        return "English"



    return [

        {

            "id": v["ShortName"],

            "label": f'{v.get("FriendlyName", v["ShortName"])} ({v.get("Locale", "")})',

            "group": group_for(v.get("Locale", "")),

        }

        for v in filtered

    ]





@app.post("/api/preview")

async def preview_speech(body: PreviewRequest) -> Response:

    text = preview_text_from_input(body.text, body.voice)

    rate = format_rate(body.rate)

    pitch = format_pitch(body.pitch)



    try:

        mp3_bytes = await synthesize_to_bytes(text, body.voice, rate, pitch)

    except Exception as exc:

        raise HTTPException(status_code=502, detail=f"Preview failed: {exc}") from exc



    return Response(content=mp3_bytes, media_type="audio/mpeg")





@app.post("/api/generate")

async def generate_speech(body: GenerateRequest) -> Response:

    rate = format_rate(body.rate)

    pitch = format_pitch(body.pitch)

    chunks = split_on_sentences(body.text)



    if not chunks:

        raise HTTPException(status_code=400, detail="No speakable text after processing.")



    temp_dir = Path(tempfile.mkdtemp(prefix="wavecast_"))

    chunk_files: list[Path] = []



    try:

        for index, chunk in enumerate(chunks):

            out_path = temp_dir / f"chunk_{index:03d}.mp3"

            try:

                data = await synthesize_to_bytes(chunk, body.voice, rate, pitch)

                out_path.write_bytes(data)

            except Exception as exc:

                raise HTTPException(

                    status_code=502,

                    detail=f"TTS engine failed on chunk {index + 1}: {exc}",

                ) from exc

            chunk_files.append(out_path)



        try:

            mp3_bytes = await asyncio.to_thread(stitch_mp3_files, chunk_files)

        except Exception as exc:

            raise HTTPException(

                status_code=502,

                detail=(

                    "Failed to stitch audio. Install ffmpeg on the server for long scripts. "

                    f"Details: {exc}"

                ),

            ) from exc



    finally:

        for path in chunk_files:

            path.unlink(missing_ok=True)

        try:

            temp_dir.rmdir()

        except OSError:

            pass



    return Response(

        content=mp3_bytes,

        media_type="audio/mpeg",

        headers={

            "X-Chunk-Count": str(len(chunks)),

            "Content-Disposition": 'attachment; filename="wavecast.mp3"',

        },

    )


