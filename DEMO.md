# Running a Trace demo

Use a **fictional** resume. Do not upload a real person's CV. The twenty personas in
`backend/evaluation/ai_demo/personas.py` are invented and say so in the header.

This does not deploy anything and does not touch the production database.

## What the demo shows

Upload a resume, confirm the profile, pick a target on the product ladder, and read three things: what the experience
proves for that role, what is still missing, and a concrete next step. Every stated result cites a line from the profile.
A figure that is not in the cited line is dropped. "Worked with", "supported" and "partnered" are not treated as
ownership. "Did not own" is not treated as ownership.

Associate Product Manager, Product Manager and Senior Product Manager produce a plan. The moves Trace assesses in full
are: into Associate or Product Manager from outside product, Associate to Product Manager, and Product Manager to
Senior Product Manager. Any other move on that ladder is labelled **Limited support**: the lines are shown, and no
capability status is assigned.

## Local app

```sh
cd data-foundation && supabase start
cd ../backend && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
# fill SUPABASE_URL and SUPABASE_ANON_KEY from `supabase status`
.venv/bin/python -m scripts.provision_runtime_role
.venv/bin/python -m uvicorn app.main:app --port 8000
```

Open http://127.0.0.1:8000/app/ . Create an account, upload a fictional PDF or Word file, confirm the profile, choose
Associate Product Manager or Product Manager, and open the plan.

Apply database migrations only to this local stack (or a preview project). Do not apply them to production.
v2.36.0 is required for the private-by-default sharing preference and for account deletion.
v2.37.0 grants the owner role usage of `trace_private` so that deletion can actually be called. It grants no table access.
v2.34.0 and v2.35.0 are required before semantic retrieval can use pgvector.
For the demo, set `TRACE_CONTRIBUTION_POLICY=anonymous`. Continuing sign-up then stores the shared default
(anonymous use to improve recommendations) and shows that notice. A contribution grant is still refused, so nothing
is queued for a shared pool. `disabled` is the public-site setting: it records private instead.

v2.39.0 adds `trace_peer_cohort`. v2.40.0 lets a blank degree or pre-PM count stay unknown.
v2.42.0 keeps the rerank inside the database and returns group sentences only. The embedded sentences are unchanged,
so a cohort loaded for v2.41.0 does not need to be loaded again. It is off until `TRACE_PEER_MATCHING=1`. The real cohort file is not in this
repository. Load a local CSV with:

```sh
cd backend && .venv/bin/python -m scripts.load_peer_cohort --csv PATH --dsn-env DATABASE_URL --cohort-version india-pm-v3
```

`DATABASE_URL` is the admin connection string, read from the environment and never printed. The plan then shows
"PMs with a background like yours" from group patterns only. `TRACE_CAREER_ORIGINS` is unchanged.
For a demo of semantic cohort search, set `TRACE_PEER_MATCHING=1`, `TRACE_EMBEDDINGS=1` and `TRACE_SEMANTIC_RETRIEVAL=1`
together. All three stay off unless the environment sets them. Do not set them on production.

## Model and retrieval

The narrative is off until these are set in the environment (or `.env`, which is not committed):

| Variable | Purpose |
|---|---|
| `TRACE_AI_ASSESSMENT` | `1` to turn the narrative on |
| `TRACE_LLM_PROVIDER` | A label. For xAI Grok, `xai` |
| `TRACE_LLM_BASE_URL` | OpenAI-compatible origin. For xAI, `https://api.x.ai/v1` |
| `TRACE_LLM_MODEL` | Model name the provider expects, for example `grok-4.7` |
| `TRACE_LLM_API_KEY` | Secret. Never commit it |
| `TRACE_LLM_TIMEOUT` | Seconds for the whole reading, including one retry. Default `120` |
| `TRACE_LLM_FIRST_ATTEMPT_SECONDS` | First try stops here. Default `90`. A try that uses the full 90 seconds is not retried inside the 120 second budget |
| `TRACE_LLM_REASONING_EFFORT` | `low` by default. grok-4.7 accepts `low`, `medium`, `high`, `xhigh` on chat completions. Omitting it makes xAI use `high` |
| `TRACE_EMBEDDINGS` | `1` to compute gte-small vectors locally |
| `TRACE_SEMANTIC_RETRIEVAL` | `1` to use the pgvector hybrid function |

The plan returns immediately. The page shows “Preparing your career assessment.” After about 30 seconds it says it is still working, and if the first call times out or the provider returns a server error it tries once more. The wait stops on its own. It does not hang.
The model call shuts the socket down when its budget ends, including when headers have already arrived and the body is still arriving. The first try uses `TRACE_LLM_FIRST_ATTEMPT_SECONDS` (default 90). A timeout or a server error is tried once more only when that try was faster than half of `TRACE_LLM_TIMEOUT` and time remains. The browser keeps asking for the reading for 240 seconds. On Cloud Run, set the service request timeout to at least 300 seconds so that wait is not cut off (`gcloud run services update SERVICE --timeout=300`). The page returns immediately; the model runs while those polls are in flight. `TRACE_LLM_REASONING_EFFORT` stays `low`. Omitting it makes grok-4.7 reason at high, which uses more reasoning tokens. The chat endpoint has no separate reasoning-token cap.
A short profile (eight excerpts or fewer) is passed in full. A longer one is ranked with local gte-small, and with
pgvector when `TRACE_SEMANTIC_RETRIEVAL=1` and the database is available. A denial and a measured result are always kept.
The key is sent only as an `Authorization` header. Logs record latency and token counts, not the text and not the key.

Confirmed experience is sent to the configured provider when the narrative runs. Say that before a demo with anyone
else's text. Embeddings are not sent to the provider. The same `TRACE_LLM_TIMEOUT` is read by `python -m evaluation.ai_demo`.

## Fictional evaluation set

```sh
cd backend && .venv/bin/python -m evaluation.ai_demo
```

This writes `backend/evaluation/ai_demo/outputs/`. Without a key, each file is the retrieval packet and
`status: not_configured`. It does not invent a reading. With a key, each file also contains the guarded narrative.

## Preview, not production

The steps for a Cloud Run preview in `asia-south1` are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Use a preview
Supabase project. Do not point it at production, and do not set `TRACE_AI_ASSESSMENT` on the production Fly app.
