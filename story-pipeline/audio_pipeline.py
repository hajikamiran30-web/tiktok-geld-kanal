#!/usr/bin/env python3
"""Phase 2: Audio & Timing-Pipeline.

Liest story.json, generiert pro Szene ein Voiceover (TTS), misst die exakte
Audiolänge via ffprobe und passt duration_sec automatisch an, damit kein Satz
abgeschnitten wird. Erzeugt außerdem wortgenaue Timestamps (subtitles.json).

TTS-Schnittstelle (automatische Auswahl):
  1. OpenAI Audio API   – wenn OPENAI_API_KEY gesetzt
  2. ElevenLabs         – wenn ELEVENLABS_API_KEY gesetzt
  3. espeak-ng / espeak – lokaler Fallback (immer in GitHub Actions verfügbar)

Aufruf:
    python audio_pipeline.py [--story story.json] [--out build]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_STORY = HERE / "story.json"

# Sicherheits-Puffer pro Szene, damit Nachhall/SFX nicht abgeschnitten werden.
TAIL_PAD_SEC = 0.45


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def probe_duration(path: Path) -> float:
    """Exakte Audiodauer in Sekunden via ffprobe."""
    out = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def normalize(text: str) -> str:
    """Ersetzt TTS-feindliche Zeichen und normalisiert Leerraum."""
    return re.sub(r"\s+", " ", text.replace("’", "'")).strip()


def wav_from_mp3(mp3_path: Path, wav_path: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3_path),
         "-ar", "44100", "-ac", "2", str(wav_path)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


# ---------------------------------------------------------------------------
# TTS-Provider (gemeinsame Schnittstelle)
# ---------------------------------------------------------------------------

class TTSProvider:
    name = "base"

    def generate(self, text: str, lang: str, out_path: Path) -> None:
        raise NotImplementedError


class OpenAITTS(TTSProvider):
    name = "openai"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def generate(self, text: str, lang: str, out_path: Path) -> None:
        payload = json.dumps({
            "model": "gpt-4o-mini-tts",
            "voice": "onyx",
            "input": text,
        }).encode("utf-8")
        request = urllib.request.Request(
            "https://api.openai.com/v1/audio/speech",
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        tmp = out_path.with_suffix(".tmp.mp3")
        with urllib.request.urlopen(request, timeout=120) as resp:  # nosec B310
            tmp.write_bytes(resp.read())
        wav_from_mp3(tmp, out_path)
        tmp.unlink(missing_ok=True)


class ElevenLabsTTS(TTSProvider):
    name = "elevenlabs"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.voice_id = os.environ.get("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

    def generate(self, text: str, lang: str, out_path: Path) -> None:
        payload = json.dumps({
            "text": text,
            "model_id": "eleven_multilingual_v2",
        }).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
            data=payload,
            headers={"xi-api-key": self.api_key,
                     "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=120) as resp:  # nosec B310
            tmp = out_path.with_suffix(".tmp.mp3")
            tmp.write_bytes(resp.read())
        wav_from_mp3(tmp, out_path)
        tmp.unlink(missing_ok=True)


class EspeakNG(TTSProvider):
    name = "espeak-ng"

    def generate(self, text: str, lang: str, out_path: Path) -> None:
        binary = shutil.which("espeak-ng") or shutil.which("espeak")
        if not binary:
            raise RuntimeError("Weder espeak-ng noch espeak installiert")
        subprocess.run(
            [binary, "-v", lang, "-s", "155", "-w", str(out_path), text],
            check=True,
        )


def resolve_provider() -> TTSProvider:
    if os.environ.get("OPENAI_API_KEY"):
        return OpenAITTS(os.environ["OPENAI_API_KEY"])
    if os.environ.get("ELEVENLABS_API_KEY"):
        return ElevenLabsTTS(os.environ["ELEVENLABS_API_KEY"])
    return EspeakNG()


# ---------------------------------------------------------------------------
# Wortgenaue Untertitel-Timestamps
# ---------------------------------------------------------------------------

def build_word_timestamps(text: str, audio_sec: float) -> list[dict]:
    """Verteilt wortgenaue Timestamps proportional zur Wortlänge.

    Robuster Fallback ohne ASR: längere Wörter erhalten proportional mehr
    Zeit. Mit OPENAI_API_KEY kann optional Whisper die Feinjustierung
    übernehmen (siehe README, Abschnitt "Qualitätsoptionen").
    """
    words = normalize(text).split(" ")
    if not words:
        return []
    weights = [max(1, len(w.strip(".,!?;:"))) for w in words]
    total_weight = float(sum(weights))
    entries = []
    cursor = 0.0
    for word, weight in zip(words, weights):
        dur = audio_sec * (weight / total_weight)
        entries.append({
            "word": word,
            "start": round(cursor, 3),
            "end": round(cursor + dur, 3),
        })
        cursor += dur
    return entries


# ---------------------------------------------------------------------------
# Pipeline-Ausführung
# ---------------------------------------------------------------------------

def run(story_path: Path, out_dir: Path) -> dict:
    story = json.loads(story_path.read_text(encoding="utf-8"))
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    provider = resolve_provider()
    print(f"[audio] TTS-Provider: {provider.name}")

    subtitles = {}
    timed_scenes = []
    total = 0.0
    for scene in story["scenes"]:
        scene = dict(scene)
        text = normalize(scene["narration_text"])
        sid = scene["scene_id"]
        wav = audio_dir / f"{sid}.wav"

        provider.generate(text, story["meta"]["language"], wav)
        audio_sec = probe_duration(wav)

        scene["duration_sec"] = round(audio_sec + TAIL_PAD_SEC, 3)
        scene["audio_duration_sec"] = round(audio_sec, 3)
        scene["audio_file"] = f"audio/{sid}.wav"
        timed_scenes.append(scene)

        subtitles[sid] = {
            "text": text,
            "duration_sec": round(audio_sec, 3),
            "words": build_word_timestamps(text, audio_sec),
        }
        total += audio_sec
        print(f"[audio] {sid}: {audio_sec:.2f}s -> duration_sec="
              f"{scene['duration_sec']}s")

    timed_story = dict(story)
    timed_story["scenes"] = timed_scenes

    (out_dir / "story_timed.json").write_text(
        json.dumps(timed_story, ensure_ascii=False, indent=2),
        encoding="utf-8")
    (out_dir / "subtitles.json").write_text(
        json.dumps(subtitles, ensure_ascii=False, indent=2),
        encoding="utf-8")

    summary = {
        "provider": provider.name,
        "scenes": len(timed_scenes),
        "total_voice_sec": round(total, 2),
        "story_timed": str(out_dir / "story_timed.json"),
        "subtitles": str(out_dir / "subtitles.json"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Audio & Timing-Pipeline")
    parser.add_argument("--story", type=Path, default=DEFAULT_STORY,
                        help="Pfad zur story.json")
    parser.add_argument("--out", type=Path, default=HERE / "build",
                        help="Build-Ausgabeverzeichnis")
    args = parser.parse_args()
    run(args.story, args.out)


if __name__ == "__main__":
    main()
