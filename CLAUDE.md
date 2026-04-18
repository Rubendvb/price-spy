# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**PriceSpy** — Brazilian e-commerce price comparison and tracking app. Scrapes Mercado Livre directly and Amazon/Shopee via Bing Shopping, presenting results in a single-page dark-themed UI. All user-facing text is in Portuguese (Brazil).

## Commands

```bash
make install   # Create venv and install Playwright + Chromium
make start     # Start proxy server on port 8080 and open browser
make stop      # Stop the proxy server
make open      # Open app in browser (server must already be running)
make log       # Tail server log at /tmp/pricespy.log
```

Override port: `PORT=9090 make start`

## Architecture

The project is three files: `proxy_server.py` (backend), `rastreador-precos.html` (frontend), and `Makefile`.

### Backend — `proxy_server.py`

Python stdlib HTTP server. Single endpoint: `GET /api/search?q=<query>&limit=<n>&store=<all|ml|amazon|shopee>`

Two scraping strategies run in parallel threads (30 s timeout each):
- **`scrape_ml(query, limit)`** — Direct HTML scrape of Mercado Livre. Prices are extracted from `aria-label` attributes in Brazilian Portuguese text (e.g. "2 mil 300 reais com 98 centavos" → 2300.98), handled by `_aria_to_price()`.
- **`scrape_bing_shopping(query, limit, target_store)`** — Proxies through Bing Shopping to reach Amazon and Magazine Luiza; store is identified by text-pattern matching on result cards via `BING_STORE_MAP`. Shopee does not appear in Bing Shopping BR and blocks all scraping (error 90309999 even with Playwright stealth), so it was replaced by Magalu.

HTTP headers spoof a Portuguese-locale Chrome browser to avoid blocks.

### Frontend — `rastreador-precos.html`

Single-page app: all HTML, CSS, and JavaScript in one file (~1 280 lines).

**Key JS globals:**
- `allProducts` / `filteredProducts` — full result set vs. current view
- `currentSort` — `'price' | 'rating' | 'discount'`
- `currentFilter` / `currentStore` — post-search filter vs. pre-search store selector
- `searchHistory` — persisted in `localStorage['ph']` (last 6 searches)

**Key functions:**
- `buscarProdutos()` — calls `/api/search` and populates `allProducts`
- `renderProducts(products)` — builds product card DOM
- `sortBy(key)` / `applyFilter(filter)` — mutate `filteredProducts` and re-render
- `checkAlert()` — highlights cards whose price ≤ user-supplied threshold

**Styling:** dark blue/black background, mint green accent `#00e5a0`. Store badge colors: ML yellow, Shopee red, Amazon orange. Fonts: Syne (headings), Space Mono (mono).
