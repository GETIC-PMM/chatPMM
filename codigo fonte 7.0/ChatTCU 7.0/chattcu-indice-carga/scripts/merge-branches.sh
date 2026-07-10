#!/bin/bash

# Script utilitário para escolher a direção do merge
# Uso: ./scripts/merge-branches.sh

set -e

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${YELLOW}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_header() {
    echo -e "${BLUE}🔄 $1${NC}"
}

print_header "Utilitário de Merge Automático"
echo
echo "Escolha a direção do merge:"
echo
echo "1) main -> dev (desenvolvimento - atualizar dev com main)"
echo "2) dev -> main (produção - deploy para main)"
echo "3) Cancelar"
echo

read -p "Digite sua escolha (1-3): " choice

case $choice in
    1)
        print_info "Executando merge: main -> dev"
        echo "🛡️ Protegerá arquivo azure-container-apps.yml (versão do dev será mantida)"
        echo
        read -p "Continuar? (s/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Ss]$ ]]; then
            ./scripts/merge-main-to-dev-safe.sh
        else
            print_info "Operação cancelada"
        fi
        ;;
    2)
        print_info "Executando merge: dev -> main"
        echo "⚠️  ATENÇÃO: Isso afetará a branch de PRODUÇÃO!"
        echo "🛡️ Protegerá arquivo azure-container-apps.yml (versão da main será mantida)"
        echo
        read -p "Tem certeza que deseja continuar? (s/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Ss]$ ]]; then
            ./scripts/merge-dev-to-main-safe.sh
        else
            print_info "Operação cancelada pelo usuário"
        fi
        ;;
    3)
        print_info "Operação cancelada pelo usuário"
        exit 0
        ;;
    *)
        print_error "Opção inválida!"
        exit 1
        ;;
esac
