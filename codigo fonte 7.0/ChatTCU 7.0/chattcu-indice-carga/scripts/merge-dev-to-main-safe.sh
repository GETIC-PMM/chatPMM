#!/bin/bash

# Script ROBUSTO para merge dev -> main com PROTEÇÃO GARANTIDA do arquivo azure-container-apps.yml
# Uso: ./scripts/merge-dev-to-main-safe.sh

set -e

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${YELLOW}ℹ️  $1${NC}"; }
print_success() { echo -e "${GREEN}✅ $1${NC}"; }
print_error() { echo -e "${RED}❌ $1${NC}"; }
print_warning() { echo -e "${BLUE}⚠️  $1${NC}"; }

print_warning "🔄 MERGE SEGURO: dev -> main (PRODUÇÃO - COM PROTEÇÃO GARANTIDA)"

# Arquivo que DEVE ser protegido (manter versão da MAIN)
PROTECTED_FILE=".github/workflows/azure-container-apps.yml"
BACKUP_FILE="/tmp/azure-container-apps-main-backup-$(date +%s).yml"

# Verifica se estamos em um repo git
if [ ! -d ".git" ]; then
    print_error "Este não é um repositório git!"
    exit 1
fi

# SEMPRE faz backup do arquivo na branch main PRIMEIRO
print_info "🛡️  FAZENDO BACKUP DO ARQUIVO PROTEGIDO DA MAIN..."
git checkout main 2>/dev/null || true
if [ -f "$PROTECTED_FILE" ]; then
    cp "$PROTECTED_FILE" "$BACKUP_FILE"
    print_success "Backup criado: $BACKUP_FILE"
    
    # Mostra conteúdo atual para confirmação
    echo "📋 Conteúdo atual do arquivo em MAIN (será preservado):"
    head -3 "$PROTECTED_FILE" | grep -E "(branches|main|dev)" || echo "Primeiro trigger/branch encontrado"
else
    print_error "Arquivo $PROTECTED_FILE não encontrado na branch main!"
    exit 1
fi

echo
print_warning "⚠️  ATENÇÃO: Você está fazendo merge para PRODUÇÃO!"
read -p "Tem certeza? O arquivo será PROTEGIDO. (s/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Ss]$ ]]; then
    print_info "Operação cancelada"
    rm -f "$BACKUP_FILE"
    exit 0
fi

# Executa o merge
print_info "🔄 Executando merge dev -> main..."
if git merge dev --no-edit; then
    print_success "Merge realizado!"
else
    print_info "Resolvendo conflitos..."
    # Em caso de conflito, sempre restaura o arquivo protegido
    if [ -f "$BACKUP_FILE" ]; then
        cp "$BACKUP_FILE" "$PROTECTED_FILE"
        git add "$PROTECTED_FILE"
    fi
    
    # Verifica se ainda há conflitos
    if git status --porcelain | grep -q "^UU\|^AA\|^DD"; then
        print_error "Há conflitos que precisam ser resolvidos manualmente"
        git status --porcelain | grep "^UU\|^AA\|^DD"
        print_info "Após resolver, execute: git commit"
        exit 1
    fi
    
    git commit --no-edit
    print_success "Conflitos resolvidos!"
fi

# SEMPRE restaura o arquivo protegido após o merge
print_info "🛡️  RESTAURANDO ARQUIVO PROTEGIDO DE PRODUÇÃO (GARANTIDO)..."
if [ -f "$BACKUP_FILE" ]; then
    cp "$BACKUP_FILE" "$PROTECTED_FILE"
    
    # Verifica se realmente mudou
    if git diff --quiet "$PROTECTED_FILE"; then
        print_success "Arquivo já estava correto"
    else
        git add "$PROTECTED_FILE"
        git commit -m "🛡️ Protege arquivo azure-container-apps.yml de produção após merge"
        print_success "Arquivo protegido restaurado e commitado!"
    fi
else
    print_error "Arquivo de backup não encontrado!"
fi

# Mostra resultado final
echo
print_success "🎉 MERGE PARA PRODUÇÃO CONCLUÍDO COM PROTEÇÃO GARANTIDA!"
echo "📋 Conteúdo final do arquivo protegido:"
head -3 "$PROTECTED_FILE" | grep -E "(branches|main|dev)" || echo "Primeiro trigger/branch encontrado"

# Limpa backup
rm -f "$BACKUP_FILE"

print_warning "⚠️  IMPORTANTE: Revise antes de fazer push!"
print_info "Para enviar: git push origin main"
