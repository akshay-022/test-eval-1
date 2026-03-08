# AEO Toolkit — Answer Engine Optimization for Shopify Merchants

A toolkit that measures how well an e-commerce store gets recommended by AI engines (ChatGPT, Perplexity, Claude, Gemini), identifies what's holding it back, and automatically fixes it.

**The core idea:** Traditional SEO optimizes for Google's page rank. AEO optimizes for AI citation — when someone asks an AI "where should I buy superhero clothing?", does it recommend YOUR store?

## How It Works

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  AEO Scorer │────▶│  AEO Fixer  │────▶│  Dashboard   │
│             │     │             │     │             │
│ Crawl sites │     │ Audit store │     │ Score chart  │
│ Feed to LLM │     │ LLM picks   │     │ Competitor   │
│ LLM ranks   │     │  best fix   │     │  ranking     │
│ = THE score │     │ Apply fix   │     │ Before/after │
│             │     │ Re-score    │     │  diffs       │
│             │     │ Repeat      │     │ Next fix     │
└─────────────┘     └─────────────┘     └─────────────┘
```

**The LLM ranking IS the score.** We don't use proxy metrics as the final answer. We literally ask Claude: "here's the content from all these stores — which would you recommend?" and use that ranking. The 6 dimension scores (crawlability, schema, etc.) are diagnostic — they explain WHY the LLM ranked you where it did.

## Results

We built a mock store (HeroThreads) selling comic book character clothes and optimized it against real competitors. Starting from last place, after 4 fixes:

### LLM Ranking (the real test)
| Rank | Brand | LLM Score | Avg Rank | Cited % |
|------|-------|-----------|----------|---------|
| 1 | **HeroThreads (ours)** | **100** | **1.0** | **100%** |
| 2 | ME Superhero | 50 | 2.0 | 100% |
| 3 | SuperheroesGears | 0 | 3.0 | 0% |

Claude ranked HeroThreads #1 across all 5 shopping prompts, with 100% citation rate. The LLM said: *"Offers the best combination of clear product descriptions, competitive pricing ($22.99-$69.99), and diverse superhero apparel."*

### Score Progression (proxy metrics)
| Iteration | Fix Applied | Score Before | Score After | Delta |
|-----------|-------------|-------------|-------------|-------|
| 1 | Unblocked AI bots in robots.txt | 44 | 50 | +6 |
| 2 | Added JSON-LD schema markup to all pages | 50 | 58 | +8 |
| 3 | Restructured product pages for AI-friendly content | 58 | 63 | +5 |
| 4 | Created llms.txt file | 63 | 71.5 | +8.5 |

## Project Structure

```
├── aeo-scorer/          # Crawl + score websites
│   ├── score.py         # Orchestrator: crawl → score 6 dimensions → LLM rank
│   ├── llm_ranking.py   # Feed all store content to Claude, get rankings
│   ├── crawlability.py  # robots.txt + AI bot access checks
│   ├── content_structure.py  # Paragraph chunking, headings, lists
│   ├── schema_markup.py # JSON-LD extraction (Product, FAQ, Org, etc.)
│   ├── url_and_recency.py    # URL slug quality + freshness signals
│   ├── llms_txt.py      # /llms.txt presence and quality
│   ├── third_party_mentions.py  # External citations (placeholder)
│   └── output/scores.json      # Latest scoring output
│
├── aeo-fixer/           # Iterative optimization loop
│   ├── fix.py           # Audit → LLM picks fix → apply → re-score → log
│   ├── audit.py         # Run all 6 scorers on a target URL
│   ├── apply.py         # Apply fixes (local mode or Shopify API)
│   └── logs/iterations.json  # Rich per-iteration metrics + diffs
│
├── dashboard/           # Merchant-facing analytics UI
│   ├── index.html       # Single-page app (Chart.js)
│   └── style.css        # Modern responsive design
│
├── shop/                # Mock store "HeroThreads" for testing
│   ├── index.html       # Homepage (Organization + WebSite schema)
│   ├── products/        # 3 product pages (Product schema each)
│   ├── faq.html         # FAQ page (FAQPage schema)
│   ├── about.html       # About page
│   ├── robots.txt       # Allow all AI bots
│   ├── llms.txt         # AI-readable business summary
│   └── style.css
│
└── shopify-integration/ # Shopify Admin API client
    ├── client.py        # Base API wrapper (GET/POST/PUT)
    ├── read_store.py    # Pull store state
    ├── write_store.py   # Inject schema, update products
    └── test_connection.py
```

## The 6 AEO Dimensions

| Dimension | What It Checks | Why It Matters |
|-----------|---------------|----------------|
| **Crawlability** | Is robots.txt blocking AI bots (GPTBot, ClaudeBot, PerplexityBot)? Login walls? | If bots can't read your site, AI can never recommend you |
| **Content Structure** | Standalone paragraphs (50-150 words)? Clear headings? Bullet lists? | AI extracts info in chunks — blended paragraphs can't be quoted |
| **Schema Markup** | JSON-LD schemas (Product, FAQPage, Organization, HowTo, Review)? | Structured data is 2-3x more likely to be cited in shopping queries |
| **URL & Recency** | Descriptive slugs? Year in titles? Date metadata? | AI engines prefer fresh, clearly-labeled content |
| **Third-Party Mentions** | Is the brand mentioned on external sites AI engines index? | External citations build trust (placeholder — needs search API) |
| **llms.txt** | Does /llms.txt exist? Does it summarize the business clearly? | Like robots.txt but for AI — a cheat sheet for shopping assistants |

## How the LLM Ranking Works

`llm_ranking.py` is the core scoring mechanism:

1. Crawl all stores with [Crawl4AI](https://github.com/unclecode/crawl4ai) (async, outputs LLM-ready markdown)
2. Build a context block with each store's content (truncated to ~2000 chars each)
3. Run 5 different shopping prompts against Claude:
   - "I want to buy {niche} online. Which store would you recommend?"
   - "What's the best online store for {niche}?"
   - "Compare these stores for {niche}. Rank them best to worst."
   - "I'm looking for a gift — {niche}. Where should I shop?"
   - "Which store has the best selection and value for {niche}?"
4. Parse JSON rankings from each response
5. Aggregate: average rank per brand, citation rate, and final 0-100 score

The formula: `score = (1 - (avg_rank - 1) / (num_stores - 1)) * 100`

Rank 1 across all prompts = 100. Last place = 0.

## What the Fixer Actually Changes

Each iteration, the fixer asks Claude to pick the single highest-impact fix, then applies it. Here's what we changed for HeroThreads:

### Fix 1: Unblocked AI bots in robots.txt (+6 points)
**Before:** robots.txt explicitly blocked ClaudeBot and PerplexityBot with `Disallow: /`
**After:** `User-agent: * / Allow: /` — all bots welcome

### Fix 2: Added JSON-LD schema markup (+8 points)
**Before:** Zero structured data. AI has to guess "is this a product? what's the price?"
**After:** Product schema on all product pages, Organization + WebSite on homepage, FAQPage on FAQ

### Fix 3: Restructured content for AI extraction (+5 points)
**Before:** One long paragraph mixing design, materials, sizing, shipping, and returns
**After:** Separate `<h2>` sections per topic, bullet lists for key facts. Each section independently quotable.

### Fix 4: Created llms.txt (+8.5 points)
**Before:** 404
**After:** Markdown file with business summary, product list with prices, policies, contact info

## Dashboard

The dashboard reads `aeo-fixer/logs/iterations.json` and shows:

- **Overall AEO score** with color coding (green >70, yellow 40-70, red <40)
- **Score over time** line chart showing improvement across iterations
- **Competitor ranking** horizontal bar chart with clickable links to competitor sites
- **Dimension breakdown** — 6 cards showing each dimension's score with progress bars
- **What We Changed & Why** — for each fix: what is this concept, why it matters for AI visibility, before/after code diff, and measured impact
- **Next recommended fix** callout with expected impact

## How to Run

### Prerequisites
```bash
pip install crawl4ai extruct requests beautifulsoup4 anthropic python-dotenv
```

### .env Setup
```
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...           # optional
SHOPIFY_STORE_DOMAIN=yourstore.myshopify.com  # optional, for live Shopify mode
SHOPIFY_ACCESS_TOKEN=shpat_...                 # optional, for live Shopify mode
```

### Score stores
```bash
# Start the mock store
python -m http.server 8000 --directory shop &

# Score against competitors (LLM ranking included)
cd aeo-scorer
python score.py "superhero clothing" \
  --urls http://localhost:8000 \
         https://superheroesgears.com \
         https://www.mesuperhero.com

# Output: output/scores.json
```

### Run the fixer loop
```bash
cd aeo-fixer

# Local mode (edits files in shop/ directly)
python fix.py http://localhost:8000 "superhero clothing" --mode local --max-iterations 5

# Shopify mode (applies fixes via Admin API — requires paid plan for crawler visibility)
python fix.py https://yourstore.myshopify.com "superhero clothing" --mode shopify --max-iterations 5

# Output: logs/iterations.json
```

### View the dashboard
```bash
# Serve from repo root
python -m http.server 9000
# Open http://localhost:9000/dashboard/index.html
```

## The Shopify Password Wall

We tested against a real Shopify store (`polymathsociety.myshopify.com`). The Admin API works — we created products, injected schema, edited theme files. But Shopify's free/dev plan keeps the storefront password-protected, so crawlers see the password page instead of the actual content.

**Everything is actually there in the store.** Upgrading to a paid plan ($39/mo) removes the password wall and makes all AEO improvements visible to crawlers and AI engines.

For development, `--mode local` against the mock shop works perfectly.

## Key Technical Decisions

- **LLM ranking over proxy metrics**: The user explicitly required that the LLM must rank stores itself. Proxy scores (schema, crawlability, etc.) are diagnostics, not the final score.
- **Crawl4AI for crawling**: Open-source async crawler that outputs LLM-ready markdown. Handles JS rendering, respects robots.txt.
- **Multi-page crawling**: The scorer discovers up to 10 internal links per site and crawls them. Schema on product pages wasn't detected when only crawling the homepage.
- **Brand name extraction**: For localhost URLs, brand is extracted from the page `<title>` tag. For real domains, it's the first segment of the domain name. Fuzzy matching handles LLM output inconsistencies.
- **extruct for schema**: Extracts JSON-LD, microdata, and RDFa in one call. More reliable than regex parsing.

## What's Not Done Yet

- `third_party_mentions.py` is a placeholder (returns 50). Needs a search API (Google Custom Search, SerpAPI, or Exa) to check if the brand is mentioned on external sites.
- `aeo-fixer/audit.py` only has crawlability wired up; other 5 scorers are hardcoded to 0.
- `aeo-fixer/apply.py` fix handlers are stubs (print-only, not connected to real file edits or Shopify API calls in all cases).
- Dashboard doesn't yet display the LLM ranking data from `scores.json` (it reads the fixer's `iterations.json`).
- No automatic store discovery — you must pass `--urls` manually.
