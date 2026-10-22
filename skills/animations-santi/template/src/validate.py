"""Validate the final MP4: format, duration, audio, loudness, black gaps, narration (Whisper).

Usage: python src/validate.py <video.mp4>
Targets come from config.py, so vertical/square/4k renders are checked correctly.
"""
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import DURATION_RANGE, FPS, HEIGHT, LANG, TARGET_LUFS, WHISPER_MIN, WHISPER_MODEL, WIDTH  # noqa: E402
from script import DISPLAY, ORDER, SCENES  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


NUMWORDS = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen
sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million
billion point first second third fourth fifth sixth seventh twelfth""".split())
# Spanish number words (Whisper writes digits, the script spells numbers for the voice)
NUMWORDS |= set("""cero uno una dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince
dieciseis dieciséis diecisiete dieciocho diecinueve veinte veinti veintiuno veintidos veintidós veintitres veintitrés
veinticuatro veinticinco veintiseis veintiséis veintisiete veintiocho veintinueve treinta cuarenta cincuenta sesenta
setenta ochenta noventa cien ciento cientos doscientos trescientos cuatrocientos quinientos seiscientos setecientos
ochocientos novecientos mil millon millón millones punto coma primero segundo tercero""".split())


def norm(s, display=None):
    """Words for Whisper-vs-script matching. Spoken spellings are mapped to their written form,
    number tokens (digits or words, on both sides) are dropped because Whisper writes digits while the
    script spells numbers, runs of single letters are joined ("c o p w" -> "copw"), plural s dropped."""
    for spoken, shown in sorted((display or {}).items(), key=lambda kv: -len(kv[0])):
        s = s.replace(spoken, shown)
    s = re.sub(r"(\d)[,.](\d)", r"\1\2", s.lower())
    toks = re.sub(r"[^\w ]+", " ", s.replace("-", " ")).replace("_", " ").split()
    out = []
    for x in toks:
        if x.isdigit() or x in NUMWORDS or re.fullmatch(r"\d+(st|nd|rd|th|s|d|ms|k)?", x):
            continue
        if len(x) == 1 and out and len(out[-1]) >= 1 and out[-1].isalpha() and getattr(norm, "_single", False):
            out[-1] += x
            continue
        norm._single = len(x) == 1
        out.append(x[:-1] if len(x) > 3 and x.endswith("s") and not x.endswith("ss") else x)
    norm._single = False
    return out


def main(path):
    checks = []
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
                                       "-show_format", path], capture_output=True, text=True).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    dur = float(probe["format"]["duration"])
    lo, hi = DURATION_RANGE
    checks.append(("container mp4 + h264", v["codec_name"] == "h264", v["codec_name"]))
    checks.append((f"resolution {WIDTH}x{HEIGHT}", (v["width"], v["height"]) == (WIDTH, HEIGHT),
                   f'{v["width"]}x{v["height"]}'))
    checks.append((f"{FPS} fps", v["r_frame_rate"] == f"{FPS}/1", v["r_frame_rate"]))
    checks.append((f"duration {lo:g}-{hi:g} s", lo <= dur <= hi, f"{dur:.2f}s"))
    checks.append(("audio track present (aac)", bool(a) and a[0]["codec_name"] == "aac",
                   a[0]["codec_name"] if a else "none"))

    loud = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                           "-f", "null", "-"], capture_output=True, text=True).stderr
    i_lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1])
    checks.append((f"loudness {TARGET_LUFS:g} LUFS ±1.5", abs(i_lufs - TARGET_LUFS) <= 1.5, f"{i_lufs} LUFS"))

    bd = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=1.5:pic_th=0.995",
                         "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
    blacks = [(s, e) for s, e in found if float(s) > 0.0]
    cold = [(s, e) for s, e in found if float(s) == 0.0]
    checks.append(("no empty/black gaps > 1.5 s after the cold open", not blacks,
                   blacks or f"none (cold open {cold or 'none'})"))

    # narration check with Whisper: transcript vs script
    import whisper
    model = whisper.load_model(WHISPER_MODEL)  # base.en for English, multilingual base otherwise
    res = model.transcribe(path, language=LANG, fp16=False)
    hyp = norm(res["text"])
    ref = norm(" ".join(" ".join(SCENES[s]) for s in ORDER), DISPLAY)
    sim = SequenceMatcher(None, ref, hyp, autojunk=False).ratio()
    checks.append((f"narration intelligible (Whisper word match >= {WHISPER_MIN})", sim >= WHISPER_MIN, f"{sim:.3f}"))
    (ROOT / "build" / "transcript.txt").write_text(res["text"].strip() + "\n")

    # contact sheet for a final visual check (open it and LOOK at it)
    sheet = ROOT / "build" / "final_contact_sheet.png"
    tiles, grid = (48, "8x6") if dur > 600 else ((16, "4x4") if dur > 20 else (9, "3x3"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                    f"fps={tiles}/{dur},scale=360:-1,tile={grid}", "-frames:v", "1", str(sheet)])

    ok = all(c[1] for c in checks)
    for name, passed, detail in checks:
        print(f"[{'PASS' if passed else 'FAIL'}] {name}: {detail}")
    print(f"transcript: {res['text'].strip()[:160]}")
    print(f"contact sheet: {sheet}")
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1])
