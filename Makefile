.PHONY: start stop open install help

PORT ?= 8080

## install: Instala dependências (Playwright + Chromium) na venv
install:
	@echo "📦 Criando venv e instalando dependências..."
	@test -d venv || python3 -m venv venv
	@venv/bin/pip install playwright --quiet
	@venv/bin/playwright install chromium
	@echo "✅ Pronto! Agora rode: make start"

## start: Inicia o servidor proxy e abre o app no browser
start:
	@echo "🚀 Iniciando PriceSpy em http://localhost:$(PORT)..."
	@-pkill -f proxy_server.py 2>/dev/null
	@nohup venv/bin/python proxy_server.py > /tmp/pricespy.log 2>&1 &
	@sleep 1.5
	@xdg-open http://localhost:$(PORT)/rastreador-precos.html 2>/dev/null || echo "Acesse: http://localhost:$(PORT)/rastreador-precos.html"
	@echo "✅ Servidor rodando! Log em /tmp/pricespy.log"

## stop: Para o servidor proxy
stop:
	@if pkill -f proxy_server.py 2>/dev/null; then echo "🛑 Servidor encerrado."; else echo "⚠️  Nenhum servidor rodando."; fi

## open: Abre o app no browser (servidor já deve estar rodando)
open:
	@xdg-open http://localhost:$(PORT)/rastreador-precos.html 2>/dev/null || echo "Acesse: http://localhost:$(PORT)/rastreador-precos.html"

## log: Mostra o log do servidor em tempo real
log:
	@tail -f /tmp/pricespy.log

## help: Mostra esta ajuda
help:
	@grep -E '^## ' Makefile | sed 's/## /  make /'
