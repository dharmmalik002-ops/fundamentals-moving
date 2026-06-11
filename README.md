# CatalystDesk

A daily intelligence terminal for Indian equities. It scrapes NSE/BSE filings,
bulk-deal reports, credit-rating actions and financial news every morning,
runs every item through a Claude-powered impact-analysis engine, and surfaces
only **materially positive fundamental catalysts** — order wins, capacity
expansions, USFDA approvals, deleveraging, promoter buying — each with a
quantified P&L impact estimate and a 0–100 Catalyst Score.

> CatalystDesk is an information tool, not investment advice.

---

## Quick start

```bash
git clone <this repo> && cd fundamentals-moving

# Optional but recommended: enables full Claude impact analysis
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env

./run.sh
```

- App: **http://localhost:3000**
- API docs (FastAPI): **http://localhost:8000/docs**

Or with Docker: `ANTHROPIC_API_KEY=sk-ant-... docker compose up`.

**First run:** the backend seeds itself — it loads the bundled company master
list and ingests the last 7 days of BSE announcements. If live sources are
unreachable (NSE/BSE aggressively block datacenter IPs), it loads a bundled
set of *demo* announcements (clearly tagged "DEMO" in the UI) so the app is
never empty. Hit **↻ Refresh Now** on the Sources page anytime.

## Where the Anthropic API key goes

Set `ANTHROPIC_API_KEY` in your environment or in a `.env` file at the repo
root (`run.sh` loads it). The model and token limits are in
`backend/config.yaml` (`llm:` section, default `claude-opus-4-8`).

**Without a key** the pipeline still works end-to-end using a deterministic
keyword/heuristic analyzer — useful for trying the app, but the Claude
analysis is much better at materiality math, caveats and filtering noise.
Cards show which engine produced them (`Engine: claude` / `heuristic`).

## How the daily job runs

`APScheduler` runs the full pipeline every day at **08:30 IST** (configurable
in `backend/config.yaml → scheduler:`). The pipeline:

1. **Fetch** — every registered source pulls new items (BSE primary; NSE with
   cookie warm-up + retry/backoff; bulk deals; news RSS pre-filtered by
   catalyst keywords; CRISIL/ICRA rating pages). A broken source is logged to
   *Sources* health and skipped — it never blocks the run.
2. **Map** — raw company names are resolved to NSE symbols via the master
   list (exact alias containment, then fuzzy match).
3. **Dedupe** — the same event from the exchange + 3 news sites becomes ONE
   card. Exchange filings stay the authoritative (first) source link.
4. **Analyze** — Claude classifies the catalyst (13 tracked types), writes the
   plain-language "what happened / why it matters" card with the arithmetic
   shown (e.g. order value as % of TTM revenue → operating-profit add), rates
   Sales/Margin/Profit impact, and lists caveats. Structured JSON output is
   schema-enforced. It never invents numbers — if revenue data is missing it
   says "materiality not computable".
5. **Score** — Catalyst Score = 0.5·materiality + 0.3·certainty +
   0.2·freshness.
6. **Prices** — NSE bhavcopy EOD closes are stored for catalyst symbols so the
   History view can show "% move since catalyst".

Only positive catalysts appear in the default feed; negatives are stored but
filtered out (`include_negative=true` on the API if you want them).

## How to add a new data source

1. Create `backend/app/scrapers/my_source.py`:

   ```python
   from .base import Source, RawItem

   class MySource(Source):
       name = "my_source"

       def fetch(self, since):
           # return list[RawItem]; raise on hard failure (it's recorded,
           # the rest of the pipeline continues)
           ...
   ```

2. Register it in `backend/app/scrapers/registry.py`.
3. Done — health tracking, dedupe, ticker mapping and analysis are automatic.

## Project layout

```
backend/
  config.yaml             # keywords, thresholds, schedule, model, feeds
  app/
    main.py               # FastAPI app + lifespan (seed, scheduler)
    database.py           # SQLite schema + helpers (WAL)
    seed.py               # first-run: companies + last-7-days ingest
    scrapers/             # one file per source, common interface
    analysis/
      llm.py              # Claude call (structured JSON) + fallback
      heuristic.py        # no-key fallback analyzer
      prompts.py          # system prompt + JSON schema
      scoring.py          # composite Catalyst Score
      dedupe.py           # cross-source event dedupe
      ticker_map.py       # company-name → NSE symbol
    jobs/
      pipeline.py         # fetch → map → dedupe → analyze → store
      scheduler.py        # APScheduler daily cron
    data/prices.py        # NSE bhavcopy EOD closes (backtest view)
  seed/companies.json     # bundled master list (symbol, sector, TTM numbers,
                          # peers, aliases) — approximate FY24 snapshot
  seed/demo_announcements.json  # offline first-run demo data (tagged DEMO)

frontend/                 # Next.js 14 (App Router) + Tailwind, dark terminal UI
  app/                    # / (feed) /digest /brewing /watchlist /history
                          # /admin /company/[symbol]
  components/             # CatalystCard, ScoreBadge, ImpactChips, search…
```

## Notes & limitations

- Bundled company financials are an **approximate FY24 snapshot** for
  materiality math — verify against filings before trading on any card.
- NSE endpoints frequently 403 non-residential IPs; BSE is the primary feed
  by design. Source health is visible on the *Sources* page.
- SQLite keeps full history (`raw_items` + `catalysts`), so a company's
  catalyst timeline accumulates over time.
