.PHONY: setup sync status backup

# ─── Trading Tools ───────────────────────────────────
# Comandos estándar para proyectos en ~/projects/

setup:  ## Primera configuración: clonar/venv/deps
	@echo "🔧 Setup — primer uso del proyecto"
	@if [ ! -d ".git" ]; then git init; fi
	@cp -n config/.env.sample config/.env 2>/dev/null || true
	@echo "   Crea tu config/.env con las credenciales reales"
	@echo "   Luego ejecuta: make sync"

sync:   ## Pull → Commit → Push
	@bash sync.sh

status: ## Ver estado del repo y último commit
	@echo "📊 Status:"
	@git status --short 2>/dev/null || echo "   (no git repo)"
	@echo ""
	@echo "📅 Último commit:"
	@git log --oneline -1 2>/dev/null || echo "   (no commits)"
	@echo ""
	@echo "🔗 Remote:"
	@git remote -v 2>/dev/null || echo "   (no remote configured)"

backup: ## Alias de sync
	@bash sync.sh
