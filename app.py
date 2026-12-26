import json
import os
import re
import secrets

from flask import Flask, jsonify, make_response, render_template, request
from redis import Redis, RedisError, WatchError

from backend.archive import draw_archive, ensure_archive, seed_archive
from backend.gpt import choose_story
from utils.ucb import select_next_accent_and_convincingness, update_tags

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
db = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"),
                    decode_responses=True, socket_timeout=3, socket_connect_timeout=2)
COOKIE = "fx_session"
TTL = 30 * 86400
SECURE = os.getenv("COOKIE_SECURE", "1") != "0"
STALE = "This round has changed or expired. Reload to continue."


try:
    app.logger.info("Inserted %s missing archive records", seed_archive(db))
except RedisError:
    app.logger.warning("Archive seed deferred until Redis is available")


@app.after_request
def headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(WatchError)
def changed(_):
    return jsonify(error=STALE), 409


@app.errorhandler(RedisError)
def unavailable(_):
    return jsonify(error="The game store is unavailable. Please try again shortly."), 503


@app.get("/healthz")
def health():
    db.ping()
    ensure_archive(db)
    return jsonify(ok=True)


@app.get("/")
@app.get("/login/guest")
@app.get("/login/email")
def home():
    return render_template("index.html")


def new_round(state, mode, key, archive):
    if archive:
        story, generated = draw_archive(db, state, mode), False
    else:
        story, generated = choose_story(db, state, key)
    index = secrets.randbelow(2) if story.misleading else 0
    if mode == "single":
        claims = [[story.supported, story.misleading][index]]
    else:
        claims = [story.supported, story.supported]
        claims[index] = story.misleading
    accent, settings = select_next_accent_and_convincingness(state["tags"])
    return {
        "id": secrets.token_urlsafe(16), "mode": mode, "topic": story.topic,
        "brief": story.brief, "claims": claims, "generated": generated, "archive": archive,
        "voice": {"lang": accent, **settings},
        "answer": index, "explanation": story.explanation,
    }


def grade(state, current, choice, heard):
    correct = choice == current["answer"]
    state["attempts"] += 1
    state["score"] += 100 if correct else 0
    state["streak"] = state["streak"] + 1 if correct else 0
    current["choice"] = choice
    if heard:
        voice = current["voice"]
        update_tags(state["tags"], voice["lang"], voice, not correct)


@app.post("/api/<action>")
def play(action):
    # Require JSON for all state changes. No cross-origin preflight permission.
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or action not in ("round", "answer", "reset"):
        return jsonify(error="Invalid request."), 400
    sid = request.cookies.get(COOKIE, "")
    if not re.fullmatch(r"[a-f0-9]{64}", sid):
        sid = secrets.token_hex(32)
    key = f"fx:v1:{sid}"
    if action == "reset":
        db.delete(key)
        response = make_response("", 204)
        response.delete_cookie(COOKIE, secure=SECURE, httponly=True, samesite="Lax")
        return response

    mode = data.get("mode")
    if mode not in ("single", "pair"):
        return jsonify(error="Choose a game mode."), 400

    archive = data.get("archive", False)
    if type(archive) is not bool:
        return jsonify(error="Choose a deck."), 400
    slot = f"archive:{mode}" if archive else mode
    if action == "round":
        ensure_archive(db)

    # Compare-and-set prevents duplicate scoring across tabs and workers.
    with db.pipeline() as pipe:
        pipe.watch(key)
        raw = pipe.get(key)
        if not raw:
            if action == "answer" or "next" in data:
                return jsonify(error=STALE), 409
            # Never let a client choose a previously unknown session ID.
            sid = secrets.token_hex(32)
            key = f"fx:v1:{sid}"
            pipe.watch(key)
            state = dict(score=0, streak=0, attempts=0, tags={}, remaining=[], rounds={})
        else:
            state = json.loads(raw)
        current = state["rounds"].get(slot)
        if action == "answer":
            if not current or current["id"] != data.get("id") or "choice" in current:
                return jsonify(error=STALE), 409
            choice = data.get("choice")
            if type(choice) is not int or choice not in (0, 1):
                return jsonify(error="Choose one answer."), 400
            grade(state, current, choice, data.get("heard") is True)
        else:
            if "next" in data and (
                not current or current["id"] != data["next"] or "choice" not in current
            ):
                return jsonify(error=STALE), 409
            if not current or "next" in data:
                current = new_round(state, mode, key, archive)
                state["rounds"][slot] = current
        pipe.multi()
        pipe.set(key, json.dumps(state), ex=TTL)
        pipe.execute()

    visible = current.copy()
    if "choice" not in current:
        del visible["answer"], visible["explanation"]
    response = jsonify(**visible, score=state["score"], attempts=state["attempts"],
                       streak=state["streak"])
    response.set_cookie(COOKIE, sid, max_age=TTL, secure=SECURE, httponly=True, samesite="Lax")
    return response
