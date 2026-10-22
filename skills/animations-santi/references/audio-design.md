# Audio design: music, SFX, voice, mix

Everything is synthesized in `src/audio.py` (NumPy/SciPy, 48 kHz stereo, float32), so there are no licensing issues and the soundtrack always matches the exact video length.

## Music: one preset per act

`script.ACT_START` maps the first scene of each act to a preset of `audio.ACT_MUSIC`; sections cross-fade over 3 s at act boundaries (with a soft `sweep`). An empty `ACT_START` uses preset 0 for the whole video.

| Preset | Progression | BPM | Groove layer | Mood |
|---|---|---|---|---|
| 0 | Dm Bb F C | 84 | none (pads, sub bass, arpeggio) | cinematic opening, cold opens, outros |
| 1 | Fmaj7 C Dm7 Bb | 92 | felt kick, swung hats, pumping 0.22, plucked bass | lo-fi groove, explanations |
| 2 | Am F C G | 96 | kick, hats, claps on 2 and 4, pumping 0.28, plucked bass | uplifting, building things |
| 3 | Dm9 Gm7 Bbmaj9 A | 90 | kick, hats, pumping 0.25, plucked bass | techy, under the hood |
| 4 | Em7 C G D | 100 | kick, hats, claps, pumping 0.32, plucked bass | drive, end to end flows |
| 5 | D A Bm G | 88 | kick, hats, pumping 0.2 | resolution, recap |

Layers:

- **Pads**: 3 detuned voices (-7/0/+6 cents) x 6 harmonics (1/k^1.6), slow attack and release, auto-pan.
- **Sub bass** on the root (softer when the plucked bass plays), **arpeggio plucks** on chord tones (8th notes, alternate L/R).
- **Groove** (sections longer than 30 s, with 8 s of air at both ends): felt kick on every beat, swung closed hats (off-beats accented), soft claps, sidechain-style pumping of the tonal bus, plucked bass on 8th notes.
- **Reverb**: FFT convolution with a filtered-noise impulse on the tonal bus; drums stay mostly dry.

Want another mood? Edit `prog` (MIDI voicings, first note = bass root), `bpm`, `arp`, or switch groove flags off for a meditative feel.

## SFX vocabulary (`self.sfx(kind, delay=0, gain=1)`)

| Cue | Sound | Use it for |
|---|---|---|
| `whoosh` | filtered noise swell, L to R | camera moves (also auto between scenes) |
| `riser` | noise + rising tone, 2 s | tension before a reveal, cold open |
| `shimmer` | staggered bell partials | something appears, "magic" |
| `chime` | inharmonic bell | titles, conclusions |
| `pop` | short pitch-drop blip | an item lands or snaps in place |
| `tick` | 30 ms click | counters, rows appearing |
| `boom` | low drop + noise burst | the big simplification or reveal |
| `scribble` | modulated band noise | drawing, writing |
| `rewind` | falling sweep | going back in time, renames |
| `alarm` | soft two-tone pulses | a risk or failure appears |
| `lock` | latch click + ping | a guard closes, a condition holds |
| `type` | 9 soft key clicks | code being typed |
| `success` | two rising bell notes | a check passes, a build goes green |
| `glitch` | digital stutter | chaos, data, scanning |
| `sweep` | rising filtered noise | transition into a new idea (auto at act boundaries) |
| `click` | UI click | a button in an app mockup |
| `error` | low double buzz | denied, drift, broken |
| `sync` | three quick rising notes | reconciled, deployed, in sync |

About one cue every 3 to 8 seconds. More than that feels like a game.

## Mix

| Bus | Level |
|---|---|
| Voice | 0.9 (mono to stereo) |
| SFX | gain x 0.55 |
| Music | 0.85 x duck, duck = 1 - 0.55 x voice envelope (30 ms attack, 450 ms release) |
| Master | peak normalized to 0.97, then ffmpeg `loudnorm I=-16:TP=-1.5:LRA=11` |

- -16 LUFS integrated is the safe target for YouTube, LinkedIn and podcasts (-14 is fine for Shorts and Reels).
- Check that every layer is audible in the final MP4: `ffmpeg -ss T -t 1 -i out.mp4 -af volumedetect -f null -` at a music-only moment (about -30 to -20 dB mean), a voice moment (about -18) and a loud SFX (about -12).
- Long videos: the envelope runs at 100 Hz and music renders per act in float32, so a 30 minute mix fits in memory.
