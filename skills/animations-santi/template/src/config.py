"""Video settings: format, fps, voice, output and validation targets.

Every value can be overridden with an environment variable, so the same
project can render a YouTube cut, a vertical Short, a square post or a quick draft:
    VIDEO_FORMAT=vertical OUT=output/my_short.mp4 ./build.sh
    VIDEO_FORMAT=draft ./build.sh            # 960x540 end-to-end check in a few minutes
"""
import os

TITLE = "animation_video"  # used for the default output file name

FORMATS = {
    "landscape": (1920, 1080),  # 16:9  YouTube, decks, LinkedIn video
    "vertical": (1080, 1920),   # 9:16  Shorts, Reels, TikTok
    "square": (1080, 1080),     # 1:1   LinkedIn / X feed
    "4k": (3840, 2160),         # 16:9  UHD (about 4x render time)
    "draft": (960, 540),        # 16:9  fast full-pipeline check (same layout as landscape)
}
FORMAT = os.environ.get("VIDEO_FORMAT", "landscape")
WIDTH, HEIGHT = FORMATS[FORMAT]
FPS = int(os.environ.get("VIDEO_FPS", "30"))
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(os.path.expanduser(os.environ.get("OUT", os.path.join(_ROOT, "output", f"{TITLE}.mp4"))))

# narration: kokoro (local, free, default) or polly (Amazon Polly, needs valid AWS credentials)
TTS_ENGINE = os.environ.get("TTS_ENGINE", "kokoro")
# Kokoro voice ids start with the language code: a = American English, b = British English, e = Spanish,
# f = French, h = Hindi, i = Italian, j = Japanese, p = Brazilian Portuguese, z = Mandarin (see references/voices.md)
VOICE = os.environ.get("VOICE", "af_heart" if TTS_ENGINE == "kokoro" else "Matthew")
SPEED = float(os.environ.get("TTS_SPEED", "1.02"))
LANG = os.environ.get("VIDEO_LANG", {"a": "en", "b": "en", "e": "es", "f": "fr", "h": "hi", "i": "it", "j": "ja",
                                     "p": "pt", "z": "zh"}.get(VOICE[:1], "en") if TTS_ENGINE == "kokoro" else "en")

# validation targets (seconds, LUFS, Whisper word-match ratio); set MIN_DUR/MAX_DUR per video
DURATION_RANGE = (float(os.environ.get("MIN_DUR", "12")), float(os.environ.get("MAX_DUR", "45")))  # demo video
TARGET_LUFS = -16.0
WHISPER_MIN = 0.85
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "base.en" if LANG == "en" else "base")
