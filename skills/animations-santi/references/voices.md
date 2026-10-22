# Voices: Kokoro first, Polly optional

## Kokoro-82M (default: local, free, offline after the first download)

The first letter of a voice id is its language (`config.LANG` is derived from it, and `tts.py` passes it to `KPipeline(lang_code=...)`). Grades come from the Kokoro model card (A is best).

| Language (code) | Voices (grade) | Recommendation |
|---|---|---|
| American English (`a`) | `af_heart` (A), `af_bella` (A-), `af_nicole` (B-), `af_aoede` (C+), `af_kore` (C+), `af_sarah` (C+), `am_fenrir` (C+), `am_michael` (C+), `am_puck` (C+), others C to F | `af_heart` default; `am_michael` or `am_fenrir` for a male narrator closer to the classic explainer feel |
| British English (`b`) | `bf_emma` (B-), `bf_isabella` (C), `bm_fable` (C), `bm_george` (C), others D | `bf_emma` |
| Spanish (`e`) | `ef_dora`, `em_alex`, `em_santa` (not graded) | `ef_dora` or `em_alex`; preview before committing |
| French (`f`) | `ff_siwis` (B-) | |
| Italian (`i`) | `if_sara`, `im_nicola` (C) | |
| Brazilian Portuguese (`p`) | `pf_dora`, `pm_alex`, `pm_santa` (not graded) | |
| Hindi (`h`), Japanese (`j`), Mandarin (`z`) | see the model card | |

Settings:

- `VOICE=am_michael TTS_SPEED=1.0 .venv/bin/python src/tts.py` (speed 0.95 to 1.05 sounds natural for explainers).
- Non English videos: Whisper validation switches to the multilingual `base` model (downloaded on first use, about 140 MB) and `language=<LANG>`. `validate.py` ignores number words in English and Spanish; for other languages expect a slightly lower word match and review `build/transcript.txt`.
- First run downloads the voice weights from Hugging Face and the spaCy `en_core_web_sm` model into the venv. Later runs are offline.

## Writing for TTS

- Spell numbers the way they should be spoken ("three hundred ninety thousand", "twenty twenty-six"); show digits on screen ("392K").
- Spell acronyms and code with spaces or words ("C L I", "V S Code", "backend dot add", "fetch colon template") and map them back in `script.DISPLAY` so subtitles and the Whisper check use the written form.
- Avoid parentheses, slashes and symbols in narration; keep sentences short (one beat = 1 to 3 sentences, 3 to 12 s).
- After the first synthesis, listen to product names (or run Whisper `small.en` on the beat WAVs) and respell anything mangled. Real cases: "VS Code" read as "versus code" (fix: "V S Code"), "Lunr" read wrong (fix: "Lunar").

## Word budget

| Voice | Words per final minute | 5 min video | 30 min video |
|---|---|---|---|
| Kokoro (`af_heart`, speed 1.02, LEAD 1.2 / GAP 0.45 / TAIL 1.3) | ~130 | 640 to 700 words | ~3,900 words |
| Polly generative (`Matthew`) | ~170 | ~850 words | ~5,100 words |

Run `tts.py` and adjust words until the TOTAL hits the target within 5 percent before animating: the timings drive everything.

## Amazon Polly (optional)

```bash
poetry install --no-root --with validate,polly
TTS_ENGINE=polly VOICE=Matthew POLLY_ENGINE=generative AWS_PROFILE=<your-aws-profile> AWS_REGION=us-east-1 .venv/bin/python src/tts.py
```

- Generative voices (`Matthew`, `Ruth`, `Stephen`) sound closest to a professional narrator; `neural` is the cheaper fallback.
- Check credentials first (`aws sts get-caller-identity --profile <your-aws-profile>`). If they are expired, fall back to Kokoro and say so in the report.
- Beats are cached per (engine, voice, speed, text) in `build/voice_cache`: switching engines never mixes clips.
