"""Optional long-term memory using Mem0 (cloud). Disabled unless MEM0_API_KEY is set."""
import logging
import os

log = logging.getLogger("jarvis.memory")


def enabled() -> bool:
    return bool(os.getenv("MEM0_API_KEY"))


def _client():
    from mem0 import AsyncMemoryClient
    return AsyncMemoryClient(api_key=os.getenv("MEM0_API_KEY"))


async def load_memories(user_id: str) -> str:
    """Fetch all stored memories once, at the start of a conversation."""
    try:
        res = await _client().get_all(filters={"user_id": user_id})
        items = res.get("results", res) if isinstance(res, dict) else res
        lines = [
            f"- {m.get('memory')} (updated_at: {m.get('updated_at') or m.get('created_at')})"
            for m in items
        ]
        return "\n".join(lines)
    except Exception:  # noqa: BLE001
        log.exception("could not load memories")
        return ""


async def save_conversation(user_id: str, messages: list[dict]) -> None:
    """Send the new user/assistant messages to Mem0 once, at the end of a conversation."""
    if not messages:
        return
    try:
        await _client().add(messages, user_id=user_id)
        log.info("saved %d messages to Mem0", len(messages))
    except Exception:  # noqa: BLE001
        log.exception("could not save memories")
