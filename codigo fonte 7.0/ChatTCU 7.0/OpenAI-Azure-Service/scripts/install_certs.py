"""
Instala os certificados CA internos do TCU no bundle Python local.

Gera um arquivo combinado (certifi CA bundle + SRV-CA02.crt) em ssl/ca-bundle.crt
e configura as variáveis de ambiente SSL_CERT_FILE e REQUESTS_CA_BUNDLE.

Uso:
    python scripts/install_certs.py          # gera o bundle e mostra as env vars
    python scripts/install_certs.py --export # imprime os exports para copiar no shell

Funciona em Windows, WSL, macOS e Linux sem precisar de sudo/admin.
"""

import os
import sys
from pathlib import Path


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def get_certifi_bundle() -> Path:
    try:
        import certifi

        return Path(certifi.where())
    except ImportError:
        print("ERRO: pacote 'certifi' não encontrado. Execute: uv pip install certifi")
        sys.exit(1)


def build_ca_bundle(output_path: Path | None = None) -> Path:
    """
    Cria um CA bundle combinado (certifi + CAs internas do TCU).

    Returns:
        Path do bundle gerado.
    """
    root = get_project_root()
    custom_cas = [root / "SRV-CA01.crt", root / "SRV-CA02.crt"]

    missing = [ca for ca in custom_cas if not ca.exists()]
    if missing:
        print(
            f"ERRO: certificados CA não encontrados: {', '.join(str(m) for m in missing)}"
        )
        sys.exit(1)

    certifi_bundle = get_certifi_bundle()
    if output_path is None:
        output_path = root / "ssl" / "ca-bundle.crt"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    certifi_content = certifi_bundle.read_text(encoding="utf-8")
    combined = certifi_content.rstrip() + "\n"

    for ca_file in custom_cas:
        ca_content = ca_file.read_text(encoding="utf-8").strip()
        if ca_content not in certifi_content:
            combined += f"\n# TCU Internal CA ({ca_file.stem})\n{ca_content}\n"

    output_path.write_text(combined, encoding="utf-8")

    return output_path


def apply_env_vars(bundle_path: Path) -> None:
    """Configura as variáveis de ambiente para que todas as libs Python confiem no bundle."""
    bundle_str = str(bundle_path.resolve())
    os.environ["SSL_CERT_FILE"] = bundle_str
    os.environ["REQUESTS_CA_BUNDLE"] = bundle_str


def main():
    export_mode = "--export" in sys.argv

    bundle_path = build_ca_bundle()
    resolved = bundle_path.resolve()

    if export_mode:
        # Imprime comandos de export para o shell (copiar e colar)
        if sys.platform == "win32":
            print(f"set SSL_CERT_FILE={resolved}")
            print(f"set REQUESTS_CA_BUNDLE={resolved}")
        else:
            print(f'export SSL_CERT_FILE="{resolved}"')
            print(f'export REQUESTS_CA_BUNDLE="{resolved}"')
    else:
        print(f"Bundle CA gerado em: {resolved}")
        print()
        print("Para aplicar no seu shell atual:")
        if sys.platform == "win32":
            print(f"  set SSL_CERT_FILE={resolved}")
            print(f"  set REQUESTS_CA_BUNDLE={resolved}")
        else:
            print(f'  export SSL_CERT_FILE="{resolved}"')
            print(f'  export REQUESTS_CA_BUNDLE="{resolved}"')
        print()
        print(
            "Ou use automaticamente ao rodar o backend local (já integrado no startup)."
        )


if __name__ == "__main__":
    main()
