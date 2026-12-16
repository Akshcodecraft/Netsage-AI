# NetSage AI

AI-assisted network troubleshooting for Cisco-style / Packet Tracer lab
scenarios — with **mandatory human review** before any diagnosis is
accepted. The AI never applies configuration changes automatically.

> **Status: Phases 1-6 complete** (skeleton, database, dataset, rule
> checker, AI prompt, Claude integration). Runs entirely in free **Mock AI**
> mode by default — **no API key and no cost required.** A full README
> (architecture, API docs, demo script) lands in Phase 16.

## Quickest Start (recommended)

The database is already seeded (39 cases) so this works immediately after
unzipping — no setup steps to forget.

**Mac/Linux:**
```bash
./start.sh
```

**Windows:** double-click `start.bat` (or run it from Command Prompt).

Either one creates a virtual environment, installs dependencies, and starts
the server automatically. Once you see `Application startup complete`, open:

**http://localhost:8000**

⚠️ **Open that URL in your browser — don't double-click `index.html`
directly.** The page needs to be served by the backend to fetch data; opened
as a plain file it has nothing to talk to and will show an empty/broken
page. (If you do this by mistake, the page now shows a clear message telling
you to run `start.sh`/`start.bat` instead, rather than silently failing.)

## Manual Quick Start

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# AI_PROVIDER=mock is the default - no API key, no cost. Only switch to
# "claude" and add ANTHROPIC_API_KEY if you specifically want to pay for
# real Claude calls; the whole app (dataset, rules, dashboard, review
# workflow) works fully without one.

# 4. Seed the database (39 cases across all 9 fault categories) -
# skip this if netsage.db is already present (it ships pre-seeded)
python seed_database.py

# 5. Run the app (serves both the API and the frontend)
cd backend
uvicorn main:app --reload --port 8000
```

Then open **http://localhost:8000** in a browser.

- API docs (Swagger UI): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

## Troubleshooting: "the dashboard/cases page is empty"

This has exactly two causes:

1. **You opened the HTML file directly** instead of going through the
   running server. Fix: use `start.sh`/`start.bat`, then browse to
   `http://localhost:8000` — not to the file path.
2. **The database isn't seeded.** Fix: run `python seed_database.py` from
   the project root, then refresh. `start.sh`/`start.bat` do this
   automatically, so this should only come up if you're running things
   manually.

Either way, the page itself will now tell you exactly which of these it is
instead of just showing nothing.

## Running Tests

From the repo root (with the virtualenv active):

```bash
pytest tests/ -v
```

This covers the rule checker, the case/rules/diagnosis/dashboard API
endpoints, and the full Accept/Edit/Reject review workflow — all against
an isolated in-memory database, using Mock AI so no API key is required.

## What's implemented so far (Phases 1-6)

- Full folder structure per the project plan
- SQLite database with `cases`, `diagnoses`, `reviews`, `rule_results` —
  **ships pre-seeded** with all 39 cases so there's nothing to set up
- **Real visual design, not a bare CRUD page**: dark navy/cyan theme, stat
  cards, CSS bar charts for issue/severity distribution on the dashboard,
  severity-colored case cards, a confidence meter on AI diagnoses, and
  friendly empty/error states everywhere instead of a blank page when
  something's wrong (unseeded DB, server not running, file opened directly)
- **Deterministic rule checker, hardened in Phase 4**: duplicate IP, wrong/
  mismatched subnet mask, gateway mismatch, interface down, missing VLAN,
  missing route — each rule is now context-aware (only reads the kind of
  evidence it actually cares about: interface tables, ARP tables, VLAN
  tables, route tables) and explicitly ignores ACL lines and other evidence
  that superficially looks like addressing but isn't. Verified against the
  full 39-case dataset with **zero false positives** and a pinned regression
  test (`tests/test_dataset_rules.py`) that locks this in for future changes.
- **`prompts/diagnose_prompt.md`, expanded in Phase 5**: forces structured
  JSON output matching `AIDiagnosisSchema`, with 10 explicit rules (never
  invent evidence, confidence calibration bands, insufficient-evidence
  handling, no auto-apply, etc.) and **4 full worked examples** — a
  high-confidence single-cause case, an insufficient-evidence case, a
  physical-layer case, and a medium-confidence case with a real alternative
  cause. Every worked example is schema-validated automatically by
  `tests/test_prompt_examples.py`, not just manually reviewed.
- `AIService` abstraction with a working `MockAIService` (evidence-grounded,
  no API key needed) and a `ClaudeAIService` (real Anthropic API, loads the
  full prompt file above as its system prompt, with timeout/rate-limit/
  malformed-JSON handling)
- All API endpoints from the Phase 0 design, wired end-to-end
- Human review workflow (Accept / Edit / Reject) with validation and audit
  trail
- Dashboard metrics computed live from the database (nothing hardcoded)
- Functional (not yet fully styled) frontend: case list, case detail with
  the full symptom→topology→evidence→rules→AI→review pipeline, dashboard,
  and review history
- **39 realistic troubleshooting cases** across all 9 required fault
  categories (Routing, VLAN, DHCP, DNS, ACL, NAT, Wireless, Interface,
  Gateway) — comfortably past the 30-case minimum, with real Cisco IOS-style
  `show` output, varied IPs/VLANs/devices/topologies per case
  (`data/cases.csv`, generated by `generate_dataset.py`), and at least one
  case that exercises each of the 6 rule-checker rule types end-to-end
- Automated tests for rules, the full dataset, the prompt's worked examples,
  the API, and the review workflow (38 tests total)

## What's coming in later phases

- **Phase 6**: nothing structurally new — Claude integration already works
  end-to-end (`ClaudeAIService`, `.env` with `AI_PROVIDER=claude`), Phase 6
  is really about live-testing it against a real API key and the full
  dataset
- **Phase 9/10**: richer review UI (structured edit form instead of raw
  JSON prompt), 5+ Responsible AI log entries
- **Phase 11/12**: full dashboard charts and dark navy/cyan visual design
- **Phase 13**: topology visualization
- **Phase 14**: custom troubleshooting page UI (the API endpoint already
  works — `POST /api/custom-diagnosis`)
- **Phase 16**: complete README with architecture diagrams, full API
  reference, and demo script

## Project Structure

```
netsage-ai/
├── backend/            FastAPI app, models, routes, services
├── frontend/            HTML/CSS/vanilla JS (served by the backend)
├── rule_checker/        Deterministic checks (pure Python, no AI)
├── data/                cases.csv, responsible_ai_log.csv
├── prompts/              diagnose_prompt.md
├── tests/                pytest suite
├── seed_database.py
├── requirements.txt
└── .env.example
```
