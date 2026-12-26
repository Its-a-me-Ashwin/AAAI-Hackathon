# FakeXplainer AI

A reasoning game by Ashwin Ravindra Bharadwaj and Ankit Sinha, originally built for the [AAAI-25 Hackathon](https://aaai.org/conference/aaai/aaai-25/hackathon/) under AI for Social Good. [Watch the original demo](https://youtu.be/7lxT85gBHzM).

[**Play FakeXplainer**](https://fakexplainer.onrender.com/) · [Compare two claims](https://fakexplainer.onrender.com/#pair) · [Explore the 2025 archive](https://fakexplainer.onrender.com/#archive-single)

No sign-up required. Read the evidence and decide whether a claim follows, or compare two claims and pick the misleading one. Press 1 or 2 to answer. Each correct judgment earns 100 points. After each answer, the game explains the reasoning.

[![Single claim mode asks what a plant experiment shows when both light and water vary.](docs/game.png)](https://fakexplainer.onrender.com/)

<details>
<summary>See a comparison round and its explanation</summary>

[![Two groups scored differently on an exam. The game explains why the difference alone cannot show that tutoring caused the gap.](docs/comparison.png)](https://fakexplainer.onrender.com/#pair)

</details>

Practice uses fictional scenarios. The **2025 archive** lets you play 54 original examples without model calls. Optional browser speech tries different voice settings based on answers to rounds played with audio. Device voice availability varies.

## Run locally

With Docker Compose, run `docker compose up --build` and open [localhost:5000](http://localhost:5000). The web container connects to Redis over the Compose network. No account, database import or model key is needed.

Alternatively, use Python 3.12 with Redis running on localhost. From the repository root run

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
COOKIE_SECURE=0 flask --app app run
```

Set `REDIS_URL` for an alternate Redis connection. Only disable secure cookies for local HTTP. The root page opens directly into a round. Old guest and email bookmarks open the same page. No old MongoDB accounts or scores are imported.

## Automatic Redis seeding

Each web worker loads [archive.json](backend/archive.json) on startup. This is a lossless JSON export of the original `MOCK_RESPONSES` list in `backend/mockResponses.py` at commit `1bf6696`. The duplicate `utils/mock_db.py` contained the same list. The two files describe AI-generated examples. The labels are historical and have not been independently verified.

The Redis hash `fx:archive:v1` contains 54 entries with no expiry. Check it with `redis-cli HLEN fx:archive:v1` locally or `docker compose exec redis redis-cli HLEN fx:archive:v1` in Compose. Each worker inserts only missing fields with HSETNX in a transaction. Existing records and session keys are untouched. If Redis restarts separately, the next health check or round request repopulates the catalog. Keep indices stable when appending new records. Bump the namespace for edits or reordering.

Single mode draws from all 54 entries, including eight standalone stories. Compare mode draws only from the 46 complete pairs. Each mode shuffles without replacement. These examples are separate from the formatted training export described below. The export omitted six counterpart summaries and represented the eight standalone stories differently. Never add the counts together.

## Deploy on Render

1. Connect the repository in Render, select **New > Blueprint**, and choose the reviewed branch containing [render.yaml](render.yaml).
2. Check that the free web service and free Key Value instance are available in the workspace. Review the plan before applying it. The Blueprint supplies the internal Redis URL and keeps external datastore access closed. Automatic web deploys are off.
3. Check `/healthz` for a 200 response, then play both modes. Refresh to check progress, try a private window for isolation, and reset the session. Use the actual Render URL when sharing the demo.

The web service binds to Render's `PORT`. A missing Redis connection returns 503. Free Render Key Value can lose all state on restart and allows only one free instance per workspace. Use this for temporary demo progress only. See [Render free service limits](https://render.com/docs/free).

## Model and data handling

The default deck has 12 original practice scenarios. To enable optional live generation, set `OPENAI_API_KEY` in the web service's secret environment settings. Never put it in a file tracked by Git. `OPENAI_MODEL` defaults to `gpt-4.1-mini` and must support strict JSON Schema via Chat Completions. Only a topic and writing instructions go to the model. No player input, cookies or game history are included. AI rounds are labeled. Schema checks cannot establish factual accuracy.

Generation attempts have a 20-second session cooldown and a shared limit of 60 per UTC clock hour, configurable with `AI_REQUESTS_PER_HOUR`. These Redis counters can be lost on eviction or restart. Configure spending controls separately. Missing keys, refusals, timeouts, malformed pairs and exhausted limits fall back to the practice deck.

A random HttpOnly, SameSite=Lax cookie identifies an anonymous session. Redis stores the current round per deck and mode, remaining deck indices, totals, streak and speech statistics for up to 30 days of inactivity. Reset clears the session and cookie. A short-lived throttle key can remain for up to 20 seconds. The app has no email login, background retraining, or participant export. The server holds the solution until a choice is submitted and uses a Redis transaction to prevent duplicate credit.

## Verify

Use an isolated local Redis database. Starting the app seeds the catalog in the selected database. Tests use fresh random session keys with expiry, isolated test catalogs and mocked model calls.

```sh
REDIS_URL=redis://localhost:6379/15 python -m unittest discover -s tests -v
node --check static/js/script.js
python dataset/audit.py
```

## Historical material

The [February 2025 competition snapshot](https://github.com/AAAI-2025-Hackathon/team_110/tree/263211d4f02a65b6c0b0dd203794fd410723dff4) documents the original prototype. The current website is a later rebuild. The two formatted exports have 54 matching completions. Forty contain both reports, six only the misleading report, and eight neither. All have explanations. These records describe training material and cannot establish participant counts or educational outcomes.

The historical files in `dataset/` and offline tools in `train/` are excluded from the image. The training scripts require the optional OpenAI Python SDK, a separately configured key and explicit arguments. Check current model support, file format and data permissions before any paid upload. The app never runs these scripts.

Previously committed credentials remain in earlier Git revisions. Keep them revoked, rotate any other exposed values, and coordinate any history cleanup separately.
