"""Synthesize every narration beat and write build/timings.json.

Engines: kokoro (local Kokoro-82M, default; the voice prefix picks the language) or polly
(Amazon Polly, needs AWS credentials: set AWS_PROFILE / AWS_REGION, and POLLY_ENGINE=generative|neural).
Clips are cached by (engine, voice, text) in build/voice_cache, so editing one
beat only re-synthesizes that beat. Polly beats run in parallel threads.
Usage: python src/tts.py [SceneName ...]   (no args = every scene)
"""
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from config import SPEED, TTS_ENGINE, VOICE  # noqa: E402
from script import GAP, LEAD, ORDER, SCENES, TAIL, TAIL_OVERRIDE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "voice"
CACHE = ROOT / "build" / "voice_cache"


def kokoro_engine():
    from kokoro import KPipeline
    # the first letter of a Kokoro voice id is its language: af_heart -> "a" (American English), ef_dora -> "e"
    pipe = KPipeline(lang_code=VOICE[0], repo_id="hexgrad/Kokoro-82M")

    def synth(text):
        return np.concatenate([a.numpy() if hasattr(a, "numpy") else a
                               for _, _, a in pipe(text, voice=VOICE, speed=SPEED)]), 24000
    return synth


def polly_engine():
    import boto3
    polly = boto3.Session(profile_name=os.environ.get("AWS_PROFILE")).client(
        "polly", region_name=os.environ.get("AWS_REGION", "us-east-1"))

    def synth(text):
        r = polly.synthesize_speech(Text=text, VoiceId=VOICE, OutputFormat="pcm", SampleRate="16000",
                                    Engine=os.environ.get("POLLY_ENGINE", "generative"))
        return np.frombuffer(r["AudioStream"].read(), dtype=np.int16).astype(np.float32) / 32768, 16000
    return synth


def trim(audio, sr, pad=0.06, th=0.01):
    """Cut the engine's leading/trailing silence so beats start and end exactly on speech."""
    idx = np.flatnonzero(np.abs(audio) > th * np.abs(audio).max())
    if not len(idx):
        return audio
    p = int(pad * sr)
    return audio[max(0, idx[0] - p):idx[-1] + p]


def key(text):
    tag = f"{TTS_ENGINE}|{VOICE}|{SPEED}|{os.environ.get('POLLY_ENGINE', '')}|{text}"
    return hashlib.sha1(tag.encode()).hexdigest()[:16]


def main(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [(s, i, t) for s in ORDER for i, t in enumerate(SCENES[s])]
    todo = [t for _, _, t in jobs if not (CACHE / f"{key(t)}.wav").exists()]
    if todo:
        synth = {"kokoro": kokoro_engine, "polly": polly_engine}[TTS_ENGINE]()

        def work(text):
            audio, sr = synth(text)
            sf.write(CACHE / f"{key(text)}.wav", trim(audio, sr), sr)
        workers = 6 if TTS_ENGINE == "polly" else 1
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(work, sorted(set(todo))))
        print(f"synthesized {len(set(todo))} new beats ({TTS_ENGINE}/{VOICE})")
    old = json.loads((ROOT / "build" / "timings.json").read_text()) if (ROOT / "build" / "timings.json").exists() else {}
    timings = {}
    for scene in ORDER:
        if only and scene not in only and scene in old:
            timings[scene] = old[scene]
            continue
        t = LEAD
        beats = []
        for i, text in enumerate(SCENES[scene]):
            audio, sr = sf.read(CACHE / f"{key(text)}.wav")
            path = OUT / f"{scene}_{i:02d}.wav"
            sf.write(path, audio, sr)
            d = len(audio) / sr
            beats.append({"start": round(t, 3), "dur": round(d, 3), "file": str(path), "text": text})
            t += d + GAP
        total = t - GAP + TAIL_OVERRIDE.get(scene, TAIL)
        timings[scene] = {"beats": beats, "total": round(total, 3)}
        print(f"{scene}: {total:6.2f}s")
    grand = sum(v["total"] for v in timings.values())
    print(f"TOTAL: {grand:.2f}s ({grand/60:.2f} min)  engine={TTS_ENGINE} voice={VOICE}")
    (ROOT / "build" / "timings.json").write_text(json.dumps(timings, indent=2))


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
