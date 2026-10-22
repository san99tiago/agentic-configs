"""Narration script: single source of truth for voice timing and scene sync.

Each scene is a list of "beats". Every beat is synthesized separately so the
animation can lock onto its exact start time (see kit.Base.at).
Budget: ~130 words per final minute with Kokoro (~170 with Polly generative voices).
Spell acronyms the voice mangles with spaces ("C O P W") and map them back to the
written form in DISPLAY (used by subtitles.py and the Whisper check in validate.py).
"""

LEAD = 0.3  # silence before first beat of each scene (s); use ~1.0 for long videos
GAP = 0.45  # silence after each beat (s)
TAIL = 0.5  # silence after last beat of each scene (s)
TAIL_OVERRIDE = {"S2Toolkit": 2.0}  # let the music breathe at the end

DISPLAY = {"three D": "3D"}  # spoken form -> written form, e.g. {"C O P W": "COPW", "p ninety-nine": "p99"}

# first scene of each act -> music preset index (0..5 in audio.ACT_MUSIC); one act if empty
ACT_START = {"S1Hello": 0, "S2Toolkit": 1}

# chapter titles for the YouTube chapters file (chapters.py); scenes without an entry use their name
CHAPTERS = {"S1Hello": "Built from code", "S2Toolkit": "The toolkit"}

SCENES = {
    "S1Hello": [
        "This video was generated entirely from code: a three D world, a voice, music and sound effects.",
        "Every visual waits for its sentence, so the picture and the voice stay in sync.",
        "Numbers count up live while the camera keeps drifting through space.",
    ],
    "S2Toolkit": [
        "The kit ships code cards with syntax colors, typed line by line.",
        "Terminals, browser windows and chat bubbles explain real workflows.",
        "Icons and packets flow between services, so every mechanism becomes visible.",
    ],
}
ORDER = list(SCENES.keys())
