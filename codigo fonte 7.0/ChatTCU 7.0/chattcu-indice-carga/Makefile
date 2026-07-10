all: help

help:
	@echo "📋 Comandos disponíveis:"
	@echo "  make merge - Script interativo para merge"

merge:
	@./scripts/merge-branches.sh

# Comandos Python
install:
	@echo "📦 Instalando dependências..."
	@pip install -r requirements.txt

test:
	@echo "🧪 Executando testes..."
	@python -m pytest

test-coverage:
	@echo "🧪 Executando testes com coverage..."
	@python -m pytest --cov=src --cov-report=html --cov-report=xml

# Comandos Docker
build:
	@echo "🐳 Fazendo build da imagem Docker..."
	@docker build -t chattcu-indice-carga .

build-dev:
	@echo "🐳 Fazendo build da imagem Docker de desenvolvimento..."
	@docker build -f Dockerfile.dev -t chattcu-indice-carga:dev .

run:
	@echo "🐳 Executando container..."
	@docker-compose up

run-dev:
	@echo "🐳 Executando container em modo desenvolvimento..."
	@docker-compose -f docker-compose.yaml up

# Comandos de limpeza
clean:
	@echo "🧹 Limpando arquivos temporários..."
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name "__pycache__" -delete
	@find . -type d -name "*.egg-info" -exec rm -rf {} +
	@rm -rf htmlcov/
	@rm -rf .coverage
	@rm -rf coverage.xml

clean-docker:
	@echo "🧹 Limpando Docker..."
	@docker-compose down
	@docker system prune -f

# Verifica se os scripts têm permissão de execução
check-scripts:
	@echo "🔍 Verificando permissões dos scripts..."
	@chmod +x scripts/*.sh
	@echo "✅ Permissões verificadas"

# Instala o projeto em modo desenvolvimento
install-dev: install
	@echo "📦 Instalando dependências de desenvolvimento..."
	@pip install -r requirements_test.txt
