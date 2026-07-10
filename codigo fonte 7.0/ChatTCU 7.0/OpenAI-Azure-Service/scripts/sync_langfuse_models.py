#!/usr/bin/env python3
"""
Script para sincronizar modelos de pricing com o Langfuse.

Documentação da API: https://api.reference.langfuse.com/#tag/models/POST/api/public/models

Uso:
    python scripts/sync_langfuse_models.py sync        # Sincroniza modelos
    python scripts/sync_langfuse_models.py sync --dry-run  # Dry-run
    python scripts/sync_langfuse_models.py list        # Lista modelos existentes
    python scripts/sync_langfuse_models.py sync -k     # Com SSL desabilitado

Opções:
    --insecure, -k  - Desabilita verificação SSL (para certificados auto-assinados)

Variáveis de ambiente (ou .env.local.cached):
    LANGFUSE_PUBLIC_KEY  - Chave pública do Langfuse
    LANGFUSE_SECRET_KEY  - Chave secreta do Langfuse
    LANGFUSE_HOST        - URL do Langfuse (default: https://cloud.langfuse.com)
"""

import os
import sys
from pathlib import Path

import httpx

# Adiciona o diretório raiz ao path para importar models_pricing
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.infrastructure.models_pricing import MODELS_PRICING


def load_env_from_file(env_file: Path) -> dict:
    """Carrega variáveis de um arquivo .env."""
    env_vars = {}
    if not env_file.exists():
        return env_vars

    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, _, value = line.partition("=")
                # Remove aspas se presentes
                value = value.strip().strip("'").strip('"')
                env_vars[key.strip()] = value
    return env_vars


def get_langfuse_credentials() -> tuple[str, str, str]:
    """
    Obtém credenciais do Langfuse.
    Prioridade: variáveis de ambiente > .env.local.cached
    """
    public_key = os.environ.get("LANGFUSE_PUBLIC_KEY")
    secret_key = os.environ.get("LANGFUSE_SECRET_KEY")
    host = os.environ.get("LANGFUSE_HOST")

    # Se não encontrou nas variáveis de ambiente, tenta .env.local.cached
    if not public_key or not secret_key:
        env_file = Path(__file__).parent.parent / ".env.local.cached"
        if env_file.exists():
            print(f"\033[34mCarregando credenciais de {env_file}\033[0m")
            env_vars = load_env_from_file(env_file)
            public_key = public_key or env_vars.get("LANGFUSE_PUBLIC_KEY")
            secret_key = secret_key or env_vars.get("LANGFUSE_SECRET_KEY")
            host = host or env_vars.get("LANGFUSE_HOST")

    if not public_key or not secret_key:
        raise ValueError(
            "LANGFUSE_PUBLIC_KEY e LANGFUSE_SECRET_KEY devem estar definidas.\n"
            "Opções:\n"
            "  1. Variáveis de ambiente:\n"
            "     export LANGFUSE_PUBLIC_KEY='pk-lf-...'\n"
            "     export LANGFUSE_SECRET_KEY='sk-lf-...'\n"
            "  2. Arquivo .env.local.cached na raiz do projeto"
        )

    host = host or "https://cloud.langfuse.com"
    return public_key, secret_key, host


# Mapeamento de host para project_id
HOST_PROJECT_MAP = {
    "langfuse.desenvol.rancher.tcu.gov.br": {
        "project_id": "cmcnl258g0006zd07z9q4iy5f",
        "env_name": "Desenvolvimento",
    },
    "langfuse.producao.rancher.tcu.gov.br": {
        "project_id": "cmdeoxoly00060q07nsq4g06l",
        "env_name": "Produção",
    },
}


def get_project_id_for_host(host: str) -> tuple[str | None, str]:
    """
    Retorna o project_id e nome do ambiente baseado no host.

    Returns:
        tuple: (project_id, env_name) ou (None, "Desconhecido") se não mapeado
    """
    for host_pattern, config in HOST_PROJECT_MAP.items():
        if host_pattern in host:
            return config["project_id"], config["env_name"]
    return None, "Desconhecido"


class LangfuseModelSync:
    def __init__(self, verify_ssl: bool = True):
        self.public_key, self.secret_key, self.host = get_langfuse_credentials()
        self.api_endpoint = f"{self.host}/api/public/models"
        self.verify_ssl = verify_ssl

        # Detecta project_id automaticamente baseado no host
        self.default_project_id, self.env_name = get_project_id_for_host(self.host)

        if self.default_project_id:
            print(f"\033[34mAmbiente detectado: {self.env_name}\033[0m")

        if not verify_ssl:
            print("\033[33mAviso: Verificação SSL desabilitada (--insecure)\033[0m")

    def _get_tokenizer_id(self, model_name: str, fornecedora: str) -> str | None:
        """Determina o tokenizer baseado no modelo/fornecedor."""
        if fornecedora == "AZURE":
            return "openai"
        if "anthropic" in model_name or "claude" in model_name.lower():
            return "claude"
        return None

    def _get_match_pattern(self, model_name: str) -> str:
        """Gera um match pattern para o modelo.

        Padrão: (?i)^(model_name)$
        - (?i) = case insensitive
        - ^ = início da string
        - $ = fim da string
        """
        return f"(?i)^({model_name})$"

    def create_model(self, display_name: str, config: dict) -> dict:
        """Cria um modelo no Langfuse."""
        model_name = config["model_name"]
        fornecedora = config.get("fornecedora", "")

        payload = {
            "modelName": model_name,
            "matchPattern": self._get_match_pattern(model_name),
            "inputPrice": config.get("input", 0),
            "outputPrice": config.get("output", 0),
            "unit": "TOKENS",
        }

        # Adicionar tokenizer se disponível
        tokenizer_id = self._get_tokenizer_id(model_name, fornecedora)
        if tokenizer_id:
            payload["tokenizerId"] = tokenizer_id

        # Adicionar tokenizerConfig se definido no models_pricing.py
        if "tokenizer_config" in config:
            payload["tokenizerConfig"] = config["tokenizer_config"]

        return payload

    def _fetch_langfuse_models(self, project_id: str | None = None) -> list[dict]:
        """Busca todos os modelos do Langfuse.

        Args:
            project_id: ID do projeto (opcional, melhora resultados)
        """
        all_models = []
        page = 1
        limit = 100

        with httpx.Client(
            auth=(self.public_key, self.secret_key),
            timeout=30,
            verify=self.verify_ssl,
        ) as client:
            while True:
                try:
                    # Monta URL com parâmetros de paginação e project_id
                    params = {"page": page, "limit": limit}
                    if project_id:
                        params["projectId"] = project_id

                    response = client.get(self.api_endpoint, params=params)

                    if response.status_code != 200:
                        print(
                            f"\033[31mErro ao listar modelos (HTTP {response.status_code})\033[0m"
                        )
                        print(f"\033[31m{response.text}\033[0m")
                        break

                    data = response.json()
                    models = data.get("data", [])

                    if not models:
                        break

                    all_models.extend(models)

                    # Verifica se há mais páginas
                    meta = data.get("meta", {})
                    total_pages = meta.get("totalPages", 1)
                    if page >= total_pages:
                        break
                    page += 1

                except httpx.HTTPError as e:
                    print(f"\033[31mErro de conexão: {e}\033[0m")
                    break

        return all_models

    def debug_models(self, project_id: str | None = None) -> None:
        """Lista todos os modelos do Langfuse com seus matchPatterns."""
        print("=" * 90)
        print("  Modelos no Langfuse (debug)")
        print("=" * 90)
        print(f"Host: {self.host}")
        if project_id:
            print(f"Project ID: {project_id}")
        print()

        langfuse_models = self._fetch_langfuse_models(project_id)

        if not langfuse_models:
            print("Nenhum modelo encontrado no Langfuse.")
            return

        print(f"Total de modelos: {len(langfuse_models)}\n")
        print(f"{'Model Name':<45} {'Match Pattern':<35} {'Input':<12}")
        print("-" * 92)

        for model in sorted(langfuse_models, key=lambda m: m.get("modelName", "")):
            name = model.get("modelName", "N/A")
            pattern = model.get("matchPattern", "N/A")
            input_price = model.get("inputPrice", 0) or 0
            print(f"{name:<45} {pattern:<35} ${input_price:.8f}")

    def list_models(self, project_id: str | None = None) -> dict:
        """
        Compara modelos do models_pricing.py com os existentes no Langfuse.
        Retorna status de cada modelo e indica se sync é necessário.

        A comparação é feita verificando se o model_name do models_pricing.py
        faz match com algum matchPattern dos modelos no Langfuse.
        """
        import re

        print("=" * 60)
        print("  Comparação: models_pricing.py vs Langfuse")
        print("=" * 60)
        print(f"Host: {self.host}")
        if project_id:
            print(f"Project ID: {project_id}")
        print()

        # Buscar modelos do Langfuse
        print("Buscando modelos do Langfuse...")
        langfuse_models = self._fetch_langfuse_models(project_id)

        # Coletar modelName e matchPattern de cada modelo do Langfuse
        langfuse_model_names = set()
        langfuse_match_patterns = []
        for m in langfuse_models:
            if m.get("modelName"):
                langfuse_model_names.add(m.get("modelName"))
            if m.get("matchPattern"):
                langfuse_match_patterns.append(m.get("matchPattern"))

        # Modelos esperados (do models_pricing.py)
        expected_models = {config["model_name"] for config in MODELS_PRICING.values()}

        # Função para verificar se um modelo está instalado
        def is_model_installed(model_name: str) -> bool:
            # Verifica match exato com modelName
            if model_name in langfuse_model_names:
                return True

            # Verifica se algum matchPattern (regex) faz match com o model_name
            for pattern in langfuse_match_patterns:
                if pattern:
                    try:
                        if re.match(pattern, model_name):
                            return True
                    except re.error:
                        # Ignora patterns inválidos
                        pass

            return False

        # Comparar
        installed = set()
        missing = set()
        for model_name in expected_models:
            if is_model_installed(model_name):
                installed.add(model_name)
            else:
                missing.add(model_name)

        extra = langfuse_model_names - expected_models - installed

        # Exibir resultados
        print()
        print(f"{'Status':<12} {'Modelo':<55}")
        print("-" * 67)

        for model_name in sorted(expected_models):
            if model_name in installed:
                print(f"\033[32m{'✓ Instalado':<12}\033[0m {model_name}")
            else:
                print(f"\033[31m{'✗ Faltando':<12}\033[0m {model_name}")

        # Resumo
        print()
        print("=" * 60)
        print("                    Resumo")
        print("=" * 60)
        print(f"Modelos em models_pricing.py: {len(expected_models)}")
        print(f"\033[32mInstalados no Langfuse:       {len(installed)}\033[0m")
        print(f"\033[31mFaltando no Langfuse:         {len(missing)}\033[0m")

        # Recomendação
        print()
        if missing:
            print(
                "\033[33m⚠ Recomendação: Execute 'sync' para criar os modelos faltantes:\033[0m"
            )
            print("  python scripts/sync_langfuse_models.py sync")
        else:
            print(
                "\033[32m✓ Todos os modelos estão sincronizados. Nenhuma ação necessária.\033[0m"
            )

        return {
            "installed": list(installed),
            "missing": list(missing),
            "extra": list(extra),
            "needs_sync": len(missing) > 0,
        }

    def _get_missing_models(self, project_id: str | None = None) -> set[str]:
        """Retorna os model_names que estão faltando no Langfuse."""
        import re

        langfuse_models = self._fetch_langfuse_models(project_id)

        # Coletar modelName e matchPattern de cada modelo do Langfuse
        langfuse_model_names = set()
        langfuse_match_patterns = []
        for m in langfuse_models:
            if m.get("modelName"):
                langfuse_model_names.add(m.get("modelName"))
            if m.get("matchPattern"):
                langfuse_match_patterns.append(m.get("matchPattern"))

        # Modelos esperados (do models_pricing.py)
        expected_models = {config["model_name"] for config in MODELS_PRICING.values()}

        # Função para verificar se um modelo está instalado
        def is_model_installed(model_name: str) -> bool:
            if model_name in langfuse_model_names:
                return True
            for pattern in langfuse_match_patterns:
                if pattern:
                    try:
                        if re.match(pattern, model_name):
                            return True
                    except re.error:
                        pass
            return False

        # Retorna apenas os modelos faltantes
        return {m for m in expected_models if not is_model_installed(m)}

    def sync_all(self, dry_run: bool = False, project_id: str | None = None) -> dict:
        """Sincroniza apenas os modelos faltantes com o Langfuse.

        Args:
            dry_run: Se True, apenas mostra o que seria feito sem executar
            project_id: ID do projeto para buscar modelos existentes
        """
        results = {"success": [], "skipped": [], "failed": []}

        print("=" * 60)
        print("  Sincronizando Modelos com Langfuse")
        print("=" * 60)
        print(f"Host: {self.host}")
        if project_id:
            print(f"Project ID: {project_id}")
        print()

        # Primeiro, verifica quais modelos já estão instalados
        print("Verificando modelos existentes...")
        missing_models = self._get_missing_models(project_id)

        if not missing_models:
            print()
            print(
                "\033[32m✓ Todos os modelos já estão instalados. Nada a fazer.\033[0m"
            )
            return results

        # Filtra apenas os modelos que precisam ser criados
        models_to_create = {
            display_name: config
            for display_name, config in MODELS_PRICING.items()
            if config["model_name"] in missing_models
        }

        print(f"Modelos a criar: {len(models_to_create)}")
        print(f"Modelos já instalados: {len(MODELS_PRICING) - len(models_to_create)}")
        print()

        with httpx.Client(
            auth=(self.public_key, self.secret_key),
            timeout=30,
            verify=self.verify_ssl,
        ) as client:
            for display_name, config in models_to_create.items():
                model_name = config["model_name"]
                print(f"\033[33mCriando modelo: {model_name}\033[0m")

                payload = self.create_model(display_name, config)

                if dry_run:
                    print(f"  \033[34m[DRY-RUN] Payload: {payload}\033[0m")
                    results["success"].append(model_name)
                    continue

                try:
                    response = client.post(
                        self.api_endpoint,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                    )

                    if response.status_code in (200, 201):
                        print("  \033[32m✓ Criado com sucesso\033[0m")
                        results["success"].append(model_name)
                    elif response.status_code == 409:
                        print("  \033[33m⊘ Modelo já existe (pulando)\033[0m")
                        results["skipped"].append(model_name)
                    else:
                        print(f"  \033[31m✗ Erro (HTTP {response.status_code})\033[0m")
                        print(f"  \033[31m  Response: {response.text}\033[0m")
                        results["failed"].append((model_name, response.text))

                except httpx.HTTPError as e:
                    print(f"  \033[31m✗ Erro de conexão: {e}\033[0m")
                    results["failed"].append((model_name, str(e)))

        # Resumo
        print()
        print("=" * 60)
        print("                    Resumo")
        print("=" * 60)
        print(f"\033[32mCriados:    {len(results['success'])}\033[0m")
        print(f"\033[33mExistentes: {len(results['skipped'])}\033[0m")
        print(f"\033[31mErros:      {len(results['failed'])}\033[0m")

        return results


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Gerencia modelos de pricing no Langfuse",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
O ambiente é detectado automaticamente pelo LANGFUSE_HOST configurado.

Ambientes suportados:
  - langfuse.desenvol.rancher.tcu.gov.br (Desenvolvimento)
  - langfuse.producao.rancher.tcu.gov.br (Produção)

Exemplos:
  python scripts/sync_langfuse_models.py list             # Compara models_pricing.py com Langfuse
  python scripts/sync_langfuse_models.py debug            # Lista todos os modelos do Langfuse
  python scripts/sync_langfuse_models.py sync             # Sincroniza modelos (cria faltantes)
  python scripts/sync_langfuse_models.py sync --dry-run   # Simula sincronização
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Comando a executar")

    # Subcomando: list
    list_parser = subparsers.add_parser(
        "list", help="Compara models_pricing.py com modelos no Langfuse"
    )
    list_parser.add_argument(
        "--project-id",
        help="Project ID do Langfuse (sobrescreve o detectado automaticamente)",
    )
    list_parser.add_argument(
        "--insecure",
        "-k",
        action="store_true",
        help="Desabilita verificação SSL (para certificados auto-assinados)",
    )

    # Subcomando: debug
    debug_parser = subparsers.add_parser(
        "debug", help="Lista todos os modelos do Langfuse com matchPatterns"
    )
    debug_parser.add_argument(
        "--project-id",
        help="Project ID do Langfuse (sobrescreve o detectado automaticamente)",
    )
    debug_parser.add_argument(
        "--insecure",
        "-k",
        action="store_true",
        help="Desabilita verificação SSL (para certificados auto-assinados)",
    )

    # Subcomando: sync
    sync_parser = subparsers.add_parser(
        "sync", help="Sincroniza modelos com o Langfuse"
    )
    sync_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra o que seria feito sem executar",
    )
    sync_parser.add_argument(
        "--project-id",
        help="Project ID do Langfuse (sobrescreve o detectado automaticamente)",
    )
    sync_parser.add_argument(
        "--insecure",
        "-k",
        action="store_true",
        help="Desabilita verificação SSL (para certificados auto-assinados)",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        # Verifica se --insecure foi passado
        insecure = getattr(args, "insecure", False)
        sync = LangfuseModelSync(verify_ssl=not insecure)

        # Usa project_id do argumento ou o detectado automaticamente
        project_id = getattr(args, "project_id", None) or sync.default_project_id

        if not project_id:
            print(
                f"\033[33mAviso: Host '{sync.host}' não reconhecido. Use --project-id para especificar.\033[0m"
            )

        if args.command == "list":
            sync.list_models(project_id=project_id)
        elif args.command == "debug":
            sync.debug_models(project_id=project_id)
        elif args.command == "sync":
            results = sync.sync_all(dry_run=args.dry_run, project_id=project_id)
            if results["failed"]:
                sys.exit(1)

    except ValueError as e:
        print(f"\033[31mErro: {e}\033[0m")
        sys.exit(1)


if __name__ == "__main__":
    main()
