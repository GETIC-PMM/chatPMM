FROM python:3.12.5-slim-bullseye AS builder

RUN apt-get update \
    && apt-get install gcc -y \
    && apt-get clean 

WORKDIR /app

COPY requirements.txt ./requirements.txt

RUN pip install --user -r requirements.txt --trusted-host=pypi.org --trusted-host=files.pythonhosted.org

# Production image
FROM python:3.12.5-slim-bullseye AS app
EXPOSE 8000
WORKDIR /app

# COPY ./resources /resources

RUN apt-get update \
    && apt-get install -y ca-certificates apt-transport-https curl ffmpeg gnupg lsb-release unzip\
    && apt-get clean

# Instalação do Deno usando o instalador oficial (https://github.com/denoland/deno_install)
ENV DENO_VERSION=1.48.3
ENV DENO_INSTALL=/root/.deno

RUN curl -fsSL https://deno.land/install.sh | sh

# atualiza o PATH
ENV PATH=/root/.deno/bin:/root/.local/bin:$PATH

COPY --from=builder /root/.local /root/.local
# COPY newrelic.ini .
COPY ./src/ ./src

ENTRYPOINT ["uvicorn", "src.main:app", "--host", "0.0.0.0"]