#!/usr/bin/env python3
"""
Script para fazer merge da main para dev protegendo arquivos específicos.
Usa as configurações do .gitattributes mas adiciona verificações extras.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class Colors:
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    RED = "\033[0;31m"
    BLUE = "\033[0;34m"
    NC = "\033[0m"  # No Color


def print_info(message):
    print(f"{Colors.YELLOW}ℹ️  {message}{Colors.NC}")


def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.NC}")


def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.NC}")


def print_header(message):
    print(f"{Colors.BLUE}🔄 {message}{Colors.NC}")


def run_git_command(command, check=True):
    """Executa comando git e retorna o resultado."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=check)
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.CalledProcessError as e:
        if check:
            raise
        return e.stdout.strip(), e.stderr.strip(), e.returncode


def get_current_branch():
    """Retorna a branch atual."""
    stdout, _, _ = run_git_command("git branch --show-current")
    return stdout


def backup_protected_files(protected_files):
    """Faz backup dos arquivos protegidos."""
    backups = {}
    temp_dir = tempfile.mkdtemp(prefix="git_merge_backup_")

    for file_path in protected_files:
        if os.path.exists(file_path):
            backup_path = os.path.join(temp_dir, os.path.basename(file_path))
            shutil.copy2(file_path, backup_path)
            backups[file_path] = backup_path
            print_info(f"Backup criado: {file_path} -> {backup_path}")

    return backups, temp_dir


def restore_protected_files(backups):
    """Restaura arquivos protegidos do backup."""
    for original_path, backup_path in backups.items():
        if os.path.exists(backup_path):
            shutil.copy2(backup_path, original_path)
            print_info(f"Arquivo restaurado: {original_path}")


def cleanup_backups(temp_dir):
    """Remove diretório de backup temporário."""
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
        print_info("Backups temporários removidos")


def load_protected_files():
    """Carrega lista de arquivos protegidos do arquivo de configuração."""
    protected_files = []
    config_file = "scripts/protected_files.conf"

    if os.path.exists(config_file):
        with open(config_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    protected_files.append(line)
    else:
        # Fallback para arquivo padrão
        protected_files = [".github/workflows/azure-container-apps.yml"]

    return protected_files


def main():
    print_header("Iniciando merge da main para dev com proteção de arquivos")

    # Carrega arquivos que devem ser protegidos
    protected_files = load_protected_files()
    print_info(f"Arquivos protegidos: {', '.join(protected_files)}")

    # Verifica se estamos em um repositório git
    if not os.path.exists(".git"):
        print_error("Este não é um repositório git!")
        sys.exit(1)

    try:
        # Faz backup dos arquivos protegidos
        print_info("Fazendo backup dos arquivos protegidos...")
        backups, temp_dir = backup_protected_files(protected_files)

        # Verifica branch atual
        current_branch = get_current_branch()
        print_info(f"Branch atual: {current_branch}")

        # Muda para dev se necessário
        if current_branch != "dev":
            print_info("Mudando para a branch dev...")
            run_git_command("git checkout dev")

        # Muda para main para verificar
        print_info("Verificando branch main...")
        run_git_command("git checkout main")

        # Volta para dev
        print_info("Voltando para branch dev...")
        run_git_command("git checkout dev")

        # Tenta fazer o merge
        print_info("Executando merge da main para dev...")
        stdout, stderr, returncode = run_git_command("git merge main --no-edit", check=False)

        if returncode == 0:
            print_success("Merge realizado sem conflitos!")
        else:
            print_info("Houve conflitos durante o merge. Verificando...")

            # Verifica status dos arquivos
            stdout, _, _ = run_git_command("git status --porcelain")
            conflicted_files = [
                line for line in stdout.split("\n") if line.startswith("UU") or line.startswith("AA") or line.startswith("DD")
            ]

            if conflicted_files:
                print_info("Arquivos com conflito encontrados:")
                for file_line in conflicted_files:
                    print(f"  {file_line}")

                # Restaura arquivos protegidos
                restore_protected_files(backups)
                run_git_command("git add " + " ".join(f'"{f}"' for f in protected_files))

                # Verifica se ainda há conflitos
                stdout, _, _ = run_git_command("git status --porcelain")
                remaining_conflicts = [
                    line for line in stdout.split("\n") if line.startswith("UU") or line.startswith("AA") or line.startswith("DD")
                ]

                if remaining_conflicts:
                    print_error("Ainda há conflitos que precisam ser resolvidos manualmente:")
                    for conflict in remaining_conflicts:
                        print(f"  {conflict}")
                    print_info("Resolva os conflitos e execute: git commit")
                    sys.exit(1)

                # Commita as resoluções
                run_git_command("git commit --no-edit")
                print_success("Conflitos resolvidos e merge commitado!")

        # Verifica se arquivos protegidos foram alterados e restaura se necessário
        files_restored = False
        for original_path, backup_path in backups.items():
            if os.path.exists(original_path) and os.path.exists(backup_path):
                # Compara arquivos
                with open(original_path, "r") as f1, open(backup_path, "r") as f2:
                    if f1.read() != f2.read():
                        print_info(f"Arquivo {original_path} foi alterado. Restaurando...")
                        shutil.copy2(backup_path, original_path)
                        files_restored = True

        if files_restored:
            run_git_command("git add " + " ".join(f'"{f}"' for f in protected_files))
            run_git_command('git commit -m "Restaura arquivos protegidos após merge"')
            print_success("Arquivos protegidos restaurados!")
        else:
            print_success("Arquivos protegidos mantidos intactos!")

        print_success("Merge concluído com sucesso!")
        print_info("Para enviar as mudanças: git push origin dev")

    except Exception as e:
        print_error(f"Erro durante o processo: {str(e)}")
        sys.exit(1)

    finally:
        # Limpa backups
        cleanup_backups(temp_dir)


if __name__ == "__main__":
    main()
