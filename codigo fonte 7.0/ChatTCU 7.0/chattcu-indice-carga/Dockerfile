FROM python:3.12.1-slim

WORKDIR /app/

# Copia o conteúdo do projeto para dentro do container
COPY . /app/

# Instala apenas as dependências necessárias
RUN apt-get update && apt-get install -y \
    cron \
    curl \
    nano \
    && rm -rf /var/lib/apt/lists/*

# Instala as dependências Python do projeto
COPY ./requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Configuração de ambiente
ENV PROFILE=production

# Variável de ambiente para o modo de teste (roda 2 chunks apenas)
# ENV TEST_MODE=True

# Permissão de execução para scripts (opcional)
RUN chmod +x /app/src/scripts/*.py

# Permissão de execução para scripts de inicialização
RUN chmod +x /app/init/*.sh

# Adiciona o cronjob - teste simples para verificar se o cron está ativo
# RUN crontab -l | { cat; echo "* * * * * bash -c 'echo \"Cron ativo: $(date)\" \
#     >> /var/log/cron_ativo.log'"; } \
#     | crontab -

# # Adiciona os cronjobs para testes dos scripts de normas e jurisprudência
# RUN { crontab -l 2>/dev/null; \
#     echo "0 22 * * * bash /app/init/run_with_env_normas.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
#     echo "0 23 * * * bash /app/init/run_with_env_juris.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
# } | crontab -

# Rotina de produção para as sextas-feiras        
RUN { crontab -l 2>/dev/null; \
    echo "0 22 * * 5 bash /app/init/run_with_env_normas.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
    echo "0 23 * * 5 bash /app/init/run_with_env_juris.sh >> /proc/1/fd/1 2>> /proc/1/fd/2"; \
} | crontab -       

# Expondo a porta 8400
EXPOSE 8400

CMD ["/app/init/entrypoint.sh"]