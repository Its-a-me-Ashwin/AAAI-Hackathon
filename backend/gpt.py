"""Optional, bounded generation of self-contained reasoning exercises."""
import json
import logging
import os
import random
import time

import httpx

from backend.deck import DECK, Story

LOG = logging.getLogger(__name__)
SCHEMA = {
    "type": "object",
    "properties": {name: {"type": "string"} for name in Story._fields},
    "required": list(Story._fields),
    "additionalProperties": False,
}


def generate_story(topic, key):
    response = httpx.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        timeout=httpx.Timeout(8, connect=3),
        json={
            "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            "store": False,
            "max_completion_tokens": 550,
            "messages": [{"role": "user", "content": (
                f"Write a short fictional evidence puzzle in English about {topic}. "
                "Use a one or two word topic. Give a neutral brief with all necessary facts. "
                "Write two equally plausible, similarly sized claims based on that brief. "
                "One follows directly, the other subtly distorts a number or inference. "
                "Explain the discrepancy with reference to the brief. Avoid referring to "
                "order, labels, real people, health advice, links or outside sources. "
                "Limit each field to at most two short sentences."
            )}],
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "challenge", "strict": True, "schema": SCHEMA,
            }},
        },
    )
    response.raise_for_status()
    choice = response.json()["choices"][0]
    if choice["finish_reason"] != "stop" or choice["message"].get("refusal"):
        raise ValueError("No complete answer")
    data = json.loads(choice["message"]["content"])
    if not isinstance(data, dict) or set(data) != set(Story._fields):
        raise ValueError("Invalid fields")
    for name, value in data.items():
        limit = 28 if name == "topic" else 450
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
            raise ValueError("Invalid text")
        data[name] = value.strip()
    if data["supported"].casefold() == data["misleading"].casefold():
        raise ValueError("Duplicate claims")
    return Story(**data)


def choose_story(db, state, session_key):
    key = os.getenv("OPENAI_API_KEY", "").strip()
    # Limit billable requests even when a visitor clears their cookies.
    if key and db.set(f"{session_key}:cooldown", "1", ex=20, nx=True):
        bucket = f"fx:hour:{int(time.time() // 3600)}"
        with db.pipeline() as pipe:
            count, _ = pipe.incr(bucket).expire(bucket, 3700).execute()
        if count <= int(os.getenv("AI_REQUESTS_PER_HOUR", "60")):
            try:
                return generate_story(random.choice(DECK).topic, key), True
            except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as exc:
                LOG.warning("Using practice deck after generation failure (%s)", type(exc).__name__)

    if not state["remaining"]:
        state["remaining"] = list(range(len(DECK)))
        random.shuffle(state["remaining"])
    return DECK[state["remaining"].pop()], False
