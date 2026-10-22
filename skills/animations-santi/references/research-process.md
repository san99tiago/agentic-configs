# Deep research process (before any animation)

The video is only as good as its facts. Every number on screen must come from a source checked during this session, stamped with the date.

## 1. Frame the question

Write these down before searching:
- **Question**: one sentence the video answers ("Which open-source GitHub repos are mandatory in the AI era, and why?").
- **Audience**: who watches, what they already know (developers? execs? students?).
- **Promise**: what the viewer can do after watching ("pick one layer this week and build with it").
- **Length and format**: 5 min landscape → ~650-700 words, 4-6 chapters. 60 s vertical → ~130 words, 1-2 ideas.

## 2. Collect broadly (parallel)

- Send several WebSearch calls **in the same turn** (one per angle: "most starred AI repos 2026", "fastest growing GitHub repos", "open source voice TTS models", "open video generation models"...). Use `mode: standard`; switch to `extended` for very recent events, niche facts, or thin results.
- For a big topic, launch a research subagent (`general-purpose`) with a brief: the question, the angles, the required fields per item, and "write research/RESEARCH.md with a source URL for every number". You keep the conclusion, not the file dumps.
- Read the primary sources: the repo README, the official docs, the model card, the release blog post. Use WebFetch for those pages.
- Examples the user mentions are **seeds, not the full list**: expand to the whole landscape around them (the user said "hermes, openclaw, voice/video" → the final list had 25+ repos in 4 layers).

## 3. Verify the numbers at the source

| Fact | How to verify |
|---|---|
| GitHub stars, forks, creation date, license, language | `gh api repos/OWNER/REPO --jq '{stars:.stargazers_count, created:.created_at, license:.license.spdx_id}'` |
| Star history / growth | created_at + current stars; say "in under N months" from those two |
| Many repos at once | `for r in a/b c/d; do gh api repos/$r --jq '[.full_name,.stargazers_count,.created_at]\|@tsv'; done` |
| Model size, params, license | Hugging Face model card (`https://huggingface.co/api/models/ORG/MODEL`) |
| Prices, quotas, regions | the vendor's pricing / docs page (for AWS: AWS Knowledge MCP `search_documentation`) |
| Math claims (e.g. 70B × 16 bit = 140 GB) | compute it yourself in Python and show the formula on screen |

Rules:
- Round for the screen (392,366 → "392K ★") but keep the exact value in RESEARCH.md.
- Write the date once in the narration ("as of October twenty twenty-six").
- If two sources disagree, use the primary one and note the conflict.
- Mark anything unverified as such, and keep it off screen.
- Renames and lineage are great story hooks (Clawdbot → Moltbot → OpenClaw), but verify each name.

## 4. Write research/RESEARCH.md

```markdown
# <Topic>: research (as of YYYY-MM-DD)

## Question and audience
...

## Part A. <Chapter 1 name>
| Repo / item | Metric | Created | Why it matters (one line) | Source |
|---|---|---|---|---|
| openclaw/openclaw | 392,366 ★ | 2025-11 | self-hosted agent driven from chat apps | https://github.com/openclaw/openclaw |

## Part B. <Chapter 2 name>
...

## Story hooks
- Six of the top ten were created in 2024 or later.
- N×M custom integrations collapse to N+M with MCP.
- 70B params: 140 GB at 16-bit, ~35 GB at 4-bit, fits one GPU.

## Visual mechanism per chapter
| Chapter | Mechanism | 3D metaphor |
|---|---|---|
| Coding agents | N×M → N+M | 16 tangled bridges collapse into one hub |

## Sources
1. ...
```

## 5. From research to storyline

1. Rank items by impact (stars, adoption, uniqueness), not by order found.
2. Group them into 3-5 **layers/chapters** that form a mental model (the reference video: personal agents → coding agents → local models → voice & video).
3. For each chapter, choose **one mechanism** worth animating and **one number** worth counting.
4. Open with the most striking number (cold-open hook), close with the map and a one-line call to action.
5. Write the beats (see SKILL.md Step 2 word budget), read them aloud once, cut 10%.
