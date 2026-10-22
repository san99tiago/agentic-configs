"""Narration script: single source of truth for voice timing and scene sync.

Each scene is a list of "beats". Every beat is synthesized separately so the
animation can lock onto its exact start time (see scenes.Base.at).
Star counts read from the GitHub API on 2026-10-18 (see research/RESEARCH.md).
"""

LEAD = 1.2  # silence before first beat of each scene (s)
GAP = 0.45  # silence after each beat (s)
TAIL = 1.3  # silence after last beat of each scene (s)

SCENES = {
    "S1Intro": [
        "Every era of computing has a few open source projects that quietly change everything.",
        "In the AI era, those projects live on GitHub, and their stars tell the story. Just look at OpenClaw: from zero to more than three hundred ninety thousand stars, in under eleven months.",
        "Every star is a developer saying: this matters. Together, they form a galaxy.",
        "So let's fly through that galaxy in three dimensions,",
        "and map the GitHub repositories that are truly mandatory in the AI era.",
    ],
    "S2Skyline": [
        "First, the skyline. These are the giants, measured in stars, as of October twenty twenty-six.",
        "OpenClaw leads, then Hermes Agent, then opencode. Right behind are the workflow builders, n8n and Dify, and the local AI engines, Ollama and Open WebUI.",
        "Now notice the dates. Six of these ten were born in twenty twenty-four or later, and two of them are less than a year old.",
        "To make sense of it all, let's sort them into four layers: personal agents, coding agents, local models, and finally, voice and video.",
    ],
    "S3Agents": [
        "Layer one: personal agents. Not chatbots that talk, but agents that act.",
        "OpenClaw is a self-hosted assistant you drive from the chat apps you already use. You send a message, and it really does things: it runs commands, browses the web, and manages files, on your own machine.",
        "It started life as Clawdbot, became Moltbot, and finally, OpenClaw. Three names, and one of the fastest star curves GitHub has ever seen.",
        "Hermes Agent, from Nous Research, adds something deeper: memory. It is the agent that grows with you. After a task, it can write itself a reusable skill, so next time, it already knows how.",
    ],
    "S4Coding": [
        "Layer two: coding agents, living right inside your terminal.",
        "Claude Code defined the category. Then came OpenAI's Codex, Google's Gemini CLI, and opencode, an open, model agnostic agent with more than two hundred thousand stars.",
        "But the real revolution is the plumbing between them. Without a standard, every agent needs a custom bridge to every tool. The Model Context Protocol, MCP, works like a USB C port for AI. Build a server once, and every agent can use it.",
        "And Agent Skills, simple markdown files full of know-how, became a shared standard too. Anthropic's skills repository alone has more than one hundred eighty thousand stars.",
    ],
    "S5Local": [
        "Layer three: running models on your own hardware.",
        "Here is the math that makes it possible. A seventy billion parameter model, stored at sixteen bits per weight, needs about one hundred forty gigabytes.",
        "Quantize each weight down to four bits, and the same model shrinks to roughly thirty five gigabytes. Suddenly, it fits on a single workstation.",
        "llama.cpp is the engine that made this real. Ollama wraps local models in one simple command. Open WebUI gives you a private, ChatGPT style interface. And vLLM serves models at production scale.",
    ],
    "S6VoiceVideo": [
        "Layer four: voice and video, where open source is racing toward the frontier.",
        "Whisper turns speech into text, in dozens of languages. In the other direction, Kokoro, Chatterbox, and Microsoft's VibeVoice turn text back into speech that sounds remarkably human.",
        "For images and video, ComfyUI is the node based operating system. Models like Wan two point two and LTX Video start from pure noise, and step by step, denoise it into moving pictures.",
        "Their GitHub star counts look small, because the model weights live on Hugging Face. Don't let that fool you.",
    ],
    "S7Stack": [
        "So, here is the map.",
        "Personal agents: OpenClaw and Hermes.",
        "Coding agents: Claude Code, Codex, Gemini CLI, and opencode, all connected by MCP and Skills.",
        "Local models: llama.cpp, Ollama, Open WebUI, and vLLM.",
        "Voice and video: Whisper, Kokoro, VibeVoice, and ComfyUI.",
        "Four layers. All open. All on GitHub. And together, they are rewriting how software gets built.",
    ],
    "S8Outro": [
        "Fun fact: this entire video was built with repos from this same galaxy. Manim, the animation engine behind Three Blue One Brown, and Kokoro, the open voice you are hearing right now.",
        "Pick one layer this week. Star it, clone it, and build something. And never stop learning.",
    ],
}

ORDER = list(SCENES.keys())
TAIL_OVERRIDE = {"S8Outro": 3.0}  # let the music breathe at the end
