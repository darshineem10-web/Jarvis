# JARVIS – AI Voice Agent

A live, voice-controlled AI assistant built with [LiveKit Agents](https://docs.livekit.io/agents/) and Google Gemini (OpenAI optional). Talk to it, show it things through your camera, and let it check the weather, search the web, send a test email, remember you, and control Spotify.

## Features
| Feature | Needs |
|---|---|
| Natural voice conversation, interruptions, camera vision | LiveKit + Gemini key |
| Weather (Open-Meteo, no key) | – |
| Live web search (DuckDuckGo) | – |
| Send test email | Gmail app password |
| Long-term memory | Mem0 key |
| Spotify control (via n8n MCP) | OpenAI key + n8n MCP URL |

## Quick start
```bash
git clone https://github.com/<your-username>/JARVIS.git
cd JARVIS
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then fill in your keys
python agent.py download-files     # run once
python agent.py console            # local test in the terminal
python agent.py dev                # accept live connections (Playground / app)
```
Then open the LiveKit Playground, pick your project, and click **Connect**.

## Configuration
Everything is controlled from `.env` (see `.env.example`). Features switch on automatically when their key is present:
- `LLM_PROVIDER=openai` – use an OpenAI realtime model (more reliable tool calling; recommended for Spotify).
- `MEM0_API_KEY` – enables long-term memory (loaded once at start, saved once at end).
- `N8N_MCP_SERVER_URL` – connects the n8n MCP server (Spotify queue / skip / search).
- `GMAIL_USER` + `GMAIL_APP_PASSWORD` – enables the email tool.

## Project layout
```
agent.py        entrypoint: session, LLM choice, memory + MCP wiring
tools.py        weather, web search, email tools
prompts.py      system prompts
memory.py       optional Mem0 memory
docs/           full instruction manual (setup, UI, cloud deployment, troubleshooting)
```

## Deploy to LiveKit Cloud
```bash
lk cloud auth
lk agent create
```
See section 7 of the manual in `docs/`.

## Security
Never commit `.env`. It is git-ignored. If a key leaks, rotate it immediately.
