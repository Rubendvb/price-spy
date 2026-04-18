#!/usr/bin/env python3
"""
PriceSpy — Servidor proxy multi-loja.
- Mercado Livre: scraping por-card direto do HTML (preços via aria-label)
- Amazon / Shopee: via Bing Shopping (agrega sem bloqueio)

Uso: venv/bin/python proxy_server.py
Acesse: http://localhost:8080/rastreador-precos.html
"""
import json
import re
import threading
import urllib.request
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler

PORT = 8080

HEADERS_BASE = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Accept-Encoding": "identity",
}


def _fetch(url: str, extra_headers: dict = None) -> str:
    headers = {**HEADERS_BASE, **(extra_headers or {})}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _aria_to_price(aria_text: str) -> float:
    """
    Converte aria-label do ML para float.
    Ex: '22 reais com 98 centavos' → 22.98
        '2 mil 300 reais com 00 centavos' → 2300.00
    """
    try:
        nums = re.findall(r"\d+", aria_text)
        if not nums:
            return 0.0
        if "mil" in aria_text.lower():
            # '2 mil 300 reais ...' → 2*1000+300
            idx = aria_text.lower().index("mil")
            before = re.findall(r"\d+", aria_text[:idx])
            after  = re.findall(r"\d+", aria_text[idx:])
            whole  = int(before[-1]) * 1000 + (int(after[0]) if after else 0)
            cents  = int(after[1]) if len(after) > 1 else 0
        else:
            whole = int(nums[0])
            cents = int(nums[1]) if len(nums) > 1 else 0
        return whole + cents / 100
    except Exception:
        return 0.0


def _price_from_str(raw: str) -> float:
    """'R$ 22,98' ou '22.98' → 22.98"""
    try:
        clean = re.sub(r"[^\d,]", "", str(raw))
        clean = clean.replace(".", "").replace(",", ".")
        return float(clean) if clean else 0.0
    except Exception:
        return 0.0


# ─── Mercado Livre (scraping por-card, preço via aria-label) ──────────────────

def scrape_ml(query: str, limit: int = 20):
    url = f"https://lista.mercadolivre.com.br/{urllib.parse.quote(query)}"
    try:
        html = _fetch(url)
    except Exception as e:
        return [], str(e)

    # Extrai cada card individualmente para não desalinhar preços/títulos
    cards = re.findall(
        r'<li[^>]+class="[^"]*ui-search-layout__item[^"]*"[^>]*>(.*?)</li>',
        html, re.DOTALL
    )

    products = []
    for i, card in enumerate(cards):
        if len(products) >= limit:
            break

        # ── Título + permalink ──────────────────────────────────────────────
        title_m = re.search(
            r'class="poly-component__title[^"]*"[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>\s*([^\n<]{5,150})\s*</a>',
            card
        )
        if not title_m:
            continue
        link  = title_m.group(1).strip()
        title = title_m.group(2).strip()

        # ── Preço atual via aria-label dentro de poly-price__current ────────
        # Pega o bloco do preço atual (não riscado)
        price_block = re.search(
            r'class="poly-price__current[^"]*"[^>]*>(.*?)(?:class="poly-price__discount|</div>)',
            card, re.DOTALL
        )
        price = 0.0
        if price_block:
            aria_m = re.search(r'aria-label="([^"]+)"', price_block.group(1))
            if aria_m:
                price = _aria_to_price(aria_m.group(1))

        # Fallback 1: qualquer aria-label de valor monetário referente ao primeiro preço
        if price <= 0:
            aria_all = re.findall(r'aria-label="(\d[^"]*reais[^"]*)"', card)
            if aria_all:
                price = _aria_to_price(aria_all[0])

        # Fallback 2: primeiro andes-money-amount__fraction do card
        if price <= 0:
            frac_m = re.search(
                r'<span class="andes-money-amount__fraction"[^>]*>(\d[\d\.]*)</span>', card
            )
            if frac_m:
                cents_m = re.search(
                    r'<span class="andes-money-amount__cents[^"]*"[^>]*>(\d+)</span>', card
                )
                whole = frac_m.group(1).replace(".", "")
                cents = cents_m.group(1).strip() if cents_m else "00"
                price = float(f"{whole}.{cents.zfill(2)}")

        if price <= 0:
            continue

        # ── Preço original riscado ──────────────────────────────────────────
        original_price = None
        orig_block = re.search(r'<s\b[^>]*>(.*?)</s>', card, re.DOTALL)
        if orig_block:
            orig_aria = re.search(r'aria-label="([^"]+)"', orig_block.group(1))
            if orig_aria:
                op = _aria_to_price(orig_aria.group(1))
                original_price = op if op > price else None

        # ── Imagem ──────────────────────────────────────────────────────────
        img_m = re.search(r'<img[^>]+src="(https://[^"]+)"', card)
        thumb = img_m.group(1) if img_m else ""

        # ── Frete grátis ────────────────────────────────────────────────────
        free_ship = bool(re.search(r'frete\s+grát', card, re.I))

        products.append({
            "id":             f"ml_{i}",
            "title":          title,
            "price":          round(price, 2),
            "original_price": round(original_price, 2) if original_price else None,
            "thumbnail":      thumb,
            "permalink":      link,
            "source":         "ml",
            "condition":      "new",
            "free_shipping":  free_ship,
        })

    return products, None


# ─── Bing Shopping (agrega Amazon, Shopee e outros) ───────────────────────────

BING_STORE_MAP = {
    "amazon":        "amazon",
    "mercado livre": "ml",
    "mercadolivre":  "ml",
    "magazine luiza": "magalu",
    "magazine":      "magalu",
    "magalu":        "magalu",
    "americanas":    "outros",
    "submarino":     "outros",
    "netshoes":      "outros",
    "casas bahia":   "outros",
}

def _identify_store(text: str) -> str:
    lc = text.lower()
    for key, val in BING_STORE_MAP.items():
        if key in lc:
            return val
    return "outros"


def scrape_bing_shopping(query: str, limit: int = 20, target_store: str = "all"):
    url = f"https://www.bing.com/shop?q={urllib.parse.quote(query)}&mkt=pt-BR"
    try:
        html = _fetch(url)
    except Exception as e:
        return [], str(e)

    cards = re.findall(r'<li[^>]+class="[^"]*br-item[^"]*"[^>]*>(.*?)</li>', html, re.DOTALL)

    products = []
    for i, card in enumerate(cards):
        if len(products) >= limit:
            break

        text = re.sub(r'<[^>]+>', ' ', card)
        text = re.sub(r'\s+', ' ', text).strip()

        prices_found = re.findall(r'R\$\s*([\d\.,]+)', text)
        if not prices_found:
            continue
        price = _price_from_str(prices_found[0])
        orig  = _price_from_str(prices_found[1]) if len(prices_found) > 1 else None
        if orig and orig <= price:
            orig = None

        title_raw = text.split("R$")[0].strip()
        title_raw = re.sub(r'^(VENDA|OFERTA|NOVO)\s+', '', title_raw, flags=re.I)
        title = re.sub(r'\s*…$', '', title_raw.split('…')[0]).strip()[:120]
        if not title or len(title) < 5:
            continue

        # Identifica loja pelo texto após o preço
        after_price = text.split("R$")[-1] if "R$" in text else text
        store = _identify_store(after_price + card)

        if target_store not in ("all", "outros") and store != target_store:
            continue

        links = re.findall(r'href="(https://www\.bing\.com/ck/a[^"]+)"', card)
        link  = links[-1] if links else ""
        if not link:
            direct = re.findall(r'href="(https://(?:www\.amazon|magazineluiza|magalu|produto\.mercadolivre)[^"]+)"', card)
            link = direct[0] if direct else ""

        thumb_m = re.search(r'<img[^>]+src="([^"]+)"', card)
        thumb = thumb_m.group(1) if thumb_m else ""

        products.append({
            "id":             f"bing_{i}",
            "title":          title,
            "price":          price,
            "original_price": orig,
            "thumbnail":      thumb,
            "permalink":      link,
            "source":         store,
            "condition":      "new",
            "free_shipping":  False,
        })

    return products, None


# ─── Handler HTTP ─────────────────────────────────────────────────────────────

class ProxyHandler(SimpleHTTPRequestHandler):

    def do_GET(self):
        if self.path.startswith("/api/search"):
            self.handle_search()
        else:
            super().do_GET()

    def handle_search(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        query  = params.get("q", [""])[0]
        limit  = int(params.get("limit", ["20"])[0])
        store  = params.get("store", ["all"])[0]

        if not query:
            self._json(400, {"error": "query required"})
            return

        print(f"[search] '{query}' | store={store}")
        results, errors = [], {}
        lock = threading.Lock()

        def run_ml():
            items, err = scrape_ml(query, limit)
            with lock:
                if err and not items:
                    errors["ml"] = err
                    print(f"[ml] erro: {err}")
                else:
                    print(f"[ml] {len(items)} itens")
                    results.extend(items)

        def run_bing(target):
            items, err = scrape_bing_shopping(query, limit, target_store=target)
            with lock:
                if err and not items:
                    errors[target] = err
                    print(f"[bing/{target}] erro: {err}")
                else:
                    print(f"[bing/{target}] {len(items)} itens")
                    results.extend(items)

        threads = []
        if store in ("all", "ml"):
            t = threading.Thread(target=run_ml, daemon=True)
            threads.append(t); t.start()
        if store in ("all", "amazon"):
            t = threading.Thread(target=run_bing, args=("amazon",), daemon=True)
            threads.append(t); t.start()
        if store in ("all", "magalu"):
            t = threading.Thread(target=run_bing, args=("magalu",), daemon=True)
            threads.append(t); t.start()

        for t in threads:
            t.join(timeout=30)

        self._json(200, {
            "results": results,
            "paging":  {"total": len(results)},
            "errors":  errors,
        })

    def _json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        msg = fmt % args
        if "/api/search" not in msg:
            print(f"[http] {msg}")


if __name__ == "__main__":
    server = HTTPServer(("", PORT), ProxyHandler)
    print(f"🚀 PriceSpy multi-loja  →  http://localhost:{PORT}")
    print(f"📄 App: http://localhost:{PORT}/rastreador-precos.html")
    print("Ctrl+C para encerrar.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
