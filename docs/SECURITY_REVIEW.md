# Security review (app redesign and demo semantic cohort)

Code review of the Trace API and the browser app on this branch. Production (`trace-prod`, `trace-prod-mumbai`) was not contacted. No secrets, cohort CSV, or Career Origins artifact were added.

## What already holds

| Area | What the code does |
|---|---|
| Authentication | Profile, plan, and narrative routes take a verified bearer token (`owner_context`). A rejected token is a generic 401. |
| Authorisation | Queries run as the restricted runtime role. Owner checks are in the service layer (`PermissionDenied`, `IdentityMismatch`). |
| IDOR | Record lookups are scoped to the caller. A peer payload that still contains `profile_key`, `candidates`, `embedding`, or `neighbours` is discarded (`_from_payload`). |
| RLS | Client roles are not granted `peer_patterns`. The function returns aggregates only. This review did not change policies. |
| SQL injection | SQL is parameterised (`%s` placeholders), including `peer_patterns` and `consume_rate_limit`. |
| Small cohorts | Shares under 5 are omitted. Counts of 5–9 stay a band (`Most` or `5–9`), not an exact percent. |
| XSS | The browser builds text nodes (`dom.js`). There is no `innerHTML`. CSP is `script-src 'self'` and `style-src 'self'`. |
| Errors | Clients receive a code and a safe message. SQL-looking text and UUIDs are replaced. Stack traces are not returned. |
| Secrets | The LLM key is a `SecretStr` with no default. It is not written into the narrative status payload. |
| CORS | The app and API share one origin. No open CORS allow-list was added. |
| Headers | `nosniff`, `no-referrer`, `DENY` framing, a locked-down permissions policy, and same-origin opener policy are set in `app/web.py`. |
| Rate limits | Upload, mutation, and read buckets (the narrative uses the read bucket) are limited per user and per IP. The IP is not taken from a spoofable leftmost `X-Forwarded-For`. |
| Uploads | Type and size are checked before a resume is read. The file is not kept. |

## Findings fixed on this branch

| # | Finding | Severity | Fix |
|---|---|---|---|
| 1 | A resume line or a retrieved sentence could contain “ignore previous instructions” and the model prompt did not mark those blocks as data. | Medium | The system prompt and the user prompt tell the model that excerpts and peer sentences are untrusted data. `keep_claim` drops a claim whose text or reason matches an instruction override (`injection`). Covered by `tests/test_demo_semantic_cohort.py`. |
| 2 | The privacy notice and the sign-in line described sharing machinery (“by default”, “recommendations for everyone”) that the product no longer shows. | Low (copy / disclosure consistency) | `NOTICE_LINE` is the three approved sentences. Settings, the footer, and the privacy page use the same lines. The shared preference default in the database is unchanged. |
| 3 | The peer section included `neighbour_count`, the exact size of the nearest group. A small exact count can single someone out. | Medium | `_from_payload` no longer returns that count. Shares under 5 stay omitted and 5–9 stay a band. Covered by `tests/test_demo_semantic_cohort.py`. |
| 4 | Starting a narrative used the same mutation budget as an ordinary save (hundreds per minute). A model call is much more expensive. | Medium | A `narrative` bucket (8 per hour per user, 24 per hour per IP) is charged only when a model client is configured, before the call is launched. If the limiter cannot be consulted the narrative is not started. |
| 5 | Rejected access tokens were not limited, so a caller could hammer token checks. Password sign-in is Supabase Auth, which already limits attempts. | Low | This process counts rejected tokens per IP (300 per minute) and answers 429 after that. It does not replace Supabase’s own sign-in limit. |
| 6 | A failed OAuth return put `error_description` on the sign-in page. It is rendered as text, so it is not HTML, but it was unbounded and could contain control characters. | Low | The message is stripped of control characters and markup and cut at 180 characters. The return URL stays this origin (`/app/`). |

## Checked, not changed

| Topic | Result |
|---|---|
| Career Origins ingestion | Not run and not enabled. `TRACE_CAREER_ORIGINS` stays false. |
| Production deploy config | Not edited. Semantic retrieval, embeddings, peer matching, and the live assessment stay off unless an environment sets them. |
| Open redirect | Sign-in return stays on this origin (`form-action 'self'`, app redirect URLs already configured). No new redirect parameter was added. |
| CSRF | Cookie-authenticated browser mutations are not how this API works; calls send the bearer token. No new cookie session was added. |
| Re-identification via semantic search | `peer_patterns` still returns group totals. A payload with profile rows is refused before it reaches the page or the model. |

## Demo semantic search

`TRACE_SEMANTIC_RETRIEVAL`, `TRACE_EMBEDDINGS`, and `TRACE_PEER_MATCHING` default to off. For a demo they can be turned on together. Peer search embeds the caller’s confirmed profile with local gte-small and asks `trace_peer_cohort.peer_patterns` for one aggregate of the nearest de-identified cohort, not a single matched person. The cohort file is loaded outside the repository. This review did not add a migration or ingest Career Origins.
