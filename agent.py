"""JARVIS - a LiveKit voice agent (Gemini by default, OpenAI optional)."""
import logging
import os

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentSession, RoomInputOptions

import memory
from prompts import (
    AGENT_INSTRUCTION,
    MEMORY_INSTRUCTION,
    SESSION_INSTRUCTION,
    SPOTIFY_INSTRUCTION,
)
from tools import get_weather, search_web, send_email

load_dotenv()
log = logging.getLogger("jarvis")


def build_llm():
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider == "openai":
        from livekit.plugins import openai
        return openai.realtime.RealtimeModel(voice=os.getenv("OPENAI_VOICE", "sage"))

    from livekit.plugins import google
    kwargs = {"voice": os.getenv("GEMINI_VOICE", "Charon"), "temperature": 0.8}
    if os.getenv("GEMINI_MODEL"):
        kwargs["model"] = os.getenv("GEMINI_MODEL")
    return google.beta.realtime.RealtimeModel(**kwargs)


def build_input_options() -> RoomInputOptions:
    opts = {"video_enabled": True}
    if os.getenv("ENABLE_NOISE_CANCELLATION", "true").lower() == "true":
        try:
            from livekit.plugins import noise_cancellation
            opts["noise_cancellation"] = noise_cancellation.BVC()
        except ImportError:
            log.warning("noise cancellation plugin not installed; continuing without it")
    return RoomInputOptions(**opts)


class Assistant(Agent):
    def __init__(self, instructions: str, mcp_servers=None) -> None:
        super().__init__(
            instructions=instructions,
            tools=[get_weather, search_web, send_email],
            mcp_servers=mcp_servers or None,
        )


async def entrypoint(ctx: agents.JobContext):
    user_id = os.getenv("MEM0_USER_ID", "default-user")
    instructions = AGENT_INSTRUCTION

    # Optional: Spotify (and other tools) through an n8n MCP server
    mcp_servers = []
    if os.getenv("N8N_MCP_SERVER_URL"):
        from livekit.agents import mcp  # needs: pip install "livekit-agents[mcp]"
        mcp_servers.append(mcp.MCPServerHTTP(url=os.getenv("N8N_MCP_SERVER_URL")))
        instructions += SPOTIFY_INSTRUCTION

    # Optional: long-term memory, loaded ONCE at the start of the conversation
    loaded_memory_text = ""
    if memory.enabled():
        loaded_memory_text = await memory.load_memories(user_id)
        if loaded_memory_text:
            instructions += MEMORY_INSTRUCTION + "\n" + loaded_memory_text

    session = AgentSession(llm=build_llm())

    # Optional: save the conversation ONCE when the session ends
    if memory.enabled():
        async def save_memories():
            msgs = []
            for item in session.history.items:
                if getattr(item, "type", None) != "message" or item.role not in ("user", "assistant"):
                    continue
                text = (item.text_content or "").strip()
                if text and text != loaded_memory_text:  # don't re-save injected memories
                    msgs.append({"role": item.role, "content": text})
            await memory.save_conversation(user_id, msgs)

        ctx.add_shutdown_callback(save_memories)

    await session.start(
        room=ctx.room,
        agent=Assistant(instructions, mcp_servers),
        room_input_options=build_input_options(),
    )
    await session.generate_reply(instructions=SESSION_INSTRUCTION)


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
