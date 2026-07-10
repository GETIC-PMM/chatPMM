import os
import subprocess
import sys

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import escape

from src.services.utils import data_br_format, info_arquivo_remoto

# Garante que o diretório raiz está no sys.path para importação correta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="templates/static"), name="static")

SCRIPTS = {
    "Jurisprudência": "src/scripts/jurisprudencia_indice_completo.py",
    "Normas": "src/scripts/normas_indice_completo.py",
    "AgpRudi": "src/scripts/agp_rudi_indice_completo.py",
    "AgpConecta": "src/scripts/agp_conecta_indice_completo.py",
}


def run_script(script_path):
    # Executa o script Python em background
    with subprocess.Popen(["python", script_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE):
        pass


def run_script_with_logs(script_path):
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    module_name = None
    if script_path.endswith("normas_indice_completo.py"):
        module_name = "src.scripts.normas_indice_completo"
    elif script_path.endswith("jurisprudencia_indice_completo.py"):
        module_name = "src.scripts.jurisprudencia_indice_completo"
    elif script_path.endswith("agp_rudi_indice_completo.py"):
        module_name = "src.scripts.agp_rudi_indice_completo"
    elif script_path.endswith("agp_conecta_indice_completo.py"):
        module_name = "src.scripts.agp_conecta_indice_completo"
    if module_name:
        with subprocess.Popen(
            [sys.executable, "-m", module_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=project_root,
        ) as process:
            for line in iter(process.stdout.readline, ""):
                if line:
                    yield f"data: {line.rstrip()}<br>\n\n"
            process.stdout.close()
            process.wait()
    else:
        with subprocess.Popen(
            [sys.executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        ) as process:
            for line in iter(process.stdout.readline, ""):
                if line:
                    yield f"data: {line.rstrip()}<br>\n\n"
            process.stdout.close()
            process.wait()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    # URLs dos arquivos
    url_normas = "https://sites.tcu.gov.br/dados-abertos/normas/arquivos/norma.csv"
    url_juris = (
        "https://sites.tcu.gov.br/dados-abertos/jurisprudencia/arquivos/jurisprudencia-selecionada/jurisprudencia-selecionada.csv"
    )
    info_normas = info_arquivo_remoto(url_normas)
    info_juris = info_arquivo_remoto(url_juris)
    # Formata datas para exibir no tooltip
    data_normas = data_br_format(info_normas.get("data_modificacao"))
    data_juris = data_br_format(info_juris.get("data_modificacao"))
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "scripts": SCRIPTS,
            "info_normas": info_normas,
            "info_juris": info_juris,
            "data_normas": data_normas,
            "data_juris": data_juris,
        },
    )


@app.post("/executar/{script_name}")
def executar_script(script_name: str, background_tasks: BackgroundTasks):
    script_path = SCRIPTS.get(script_name)
    if script_path and os.path.exists(script_path):
        background_tasks.add_task(run_script, script_path)
        return RedirectResponse(url="/", status_code=303)
    return HTMLResponse(f"Script '{escape(script_name)}' não encontrado.", status_code=404)


@app.get("/logs/{script_name}", response_class=HTMLResponse)
def logs_page(request: Request, script_name: str):
    script_path = SCRIPTS.get(script_name)
    if not script_path or not os.path.exists(script_path):
        return HTMLResponse(f"Script '{escape(script_name)}' não encontrado.", status_code=404)
    return templates.TemplateResponse(
        request,
        "logs.html",
        {"script_name": script_name, "titulo": "Atualização de índices"},
    )


@app.get("/stream_logs/{script_name}")
def stream_logs(script_name: str):
    script_path = SCRIPTS.get(script_name)
    if not script_path or not os.path.exists(script_path):

        def error_gen():
            yield f"data: Script '{escape(script_name)}' não encontrado.\n\n"

        return StreamingResponse(error_gen(), media_type="text/event-stream")
    return StreamingResponse(run_script_with_logs(script_path), media_type="text/event-stream")
