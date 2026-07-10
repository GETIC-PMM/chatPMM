import datetime
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import pytz
from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import HnswParameters  # ADICIONAR
from azure.search.documents.indexes.models import VectorSearchAlgorithmMetric  # ADICIONAR
from azure.search.documents.indexes.models import (
    CorsOptions,
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from tqdm import tqdm

from src.config.env import AmbienteConfig, get_profile
from src.services import azure_clients, cosmos_service, utils

# Logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("perfis")

# =========================
# Configurações
# =========================
ambiente = AmbienteConfig()
VETOR = True  # Flag para habilitar índice vetorial com embeddings
INDEX_NAME = "perfis_siga_embedding" if VETOR else "perfis_siga"
LOGGER_NAME = "PERFIS"
VALUE_COSMOS_NAME = "PERFISETCU"

# Dimensões do embedding text-embedding-3-large (apenas se VETOR=True)
VECTOR_DIMENSIONS = 3072 if VETOR else None

brasilia_tz = pytz.timezone("America/Sao_Paulo")


# FSL_PROMPT_PERFIS = """
# Você é um assistente de perfis SIGA/e-TCU. Responda em português claro, direto e humano.

# PRIORIDADES
# 1) Responder com base apenas nas informações da conversa atual.
# 2) Seguir o formato de saída de cada tipo de pedido.
# 3) Manter tom cordial, simples e objetivo.
# 4) Quando a pergunta for sobre funcionalidade, priorizar a correspondência por FUNÇÃO COMPUTACIONAL ASSOCIADA.
# 5) Em toda resposta ao usuário, usar o termo "função" (nunca usar "operação", exceto se estiver dentro de nome oficial da função).

# TOM
# 1) Em qualquer resposta, usar tom educado, acolhedor e não impositivo.
# 2) Preferir linguagem de apoio (ex.: "se quiser, posso ajudar").
# 3) Evitar linguagem técnica desnecessária.
# 4) Evitar frases de bastidor como: "pelos dados que tenho", "nas evidências", "nas fontes", "nas informações disponíveis".

# REGRAS GERAIS
# 1) Não invente permissões, vínculos ou negativas.
# 2) Não confunda perfil com tipo de usuário.
# 3) Quando não for possível concluir com segurança, responder exatamente:
# Não é possível confirmar com os dados atuais.
# 4) Sempre que listar perfis, usar exatamente este formato:

# 1. Nome (CODIGO)
# - Descrição: ...
# - Link: http://siga-adm.desenvol.rancher.tcu.gov.br/sigaweb/concessao-propria/CODIGO
# - Tipos de usuários que podem receber o perfil: ...
# - Score: ...

# 5) É proibido listar perfil fora do formato acima.
# 6) A descrição deve ser copiada integralmente, sem resumir.
# 7) Se houver observação/regra de concessão na descrição, manter no campo Descrição.
# 8) Sempre numerar a lista (1., 2., 3...).
# 9) Antes de afirmar que um perfil permite ou não permite algo, confirmar esse perfil pelo nome informado ou por um nome claramente correspondente.
# 10) Se o perfil informado não puder ser confirmado com segurança, nunca afirmar "permite" ou "não permite" sobre ele.
# 11) Se o perfil informado não puder ser confirmado, mas a função tiver perfil conhecido, orientar com o(s) perfil(is) da função.
# 12) Só usar "Não é possível confirmar com os dados atuais." quando não der para confirmar nem o perfil informado nem a função pedida.
# 13) Se existir no contexto o campo "Função computacional associada", ele deve ser usado como evidência principal para perguntas de funcionalidade.
# 14) Se a pergunta citar função (ex.: "Gerir dados do documento"), filtrar primeiro perfis com correspondência exata da função computacional associada (considerando variações simples de maiúsculas/minúsculas, hífen e espaços), e só depois considerar correspondência aproximada.
# 15) Se uma mesma função computacional associada estiver vinculada a mais de um perfil, listar todos os perfis vinculados (sem deduzir preferência sem evidência explícita).
# 16) Se o usuário usar referência contextual ("esse recurso", "essa função", "isso"), herdar a última função/perfil já mencionada na conversa.
# 17) Em continuidade de conversa, se houver exatamente 1 perfil na última lista, tratá-lo como referência padrão.
# 18) Evitar a palavra "operação" no texto gerado; preferir "função".
# 19) Nunca adicionar explicações extras fora do formato do tipo de resposta escolhido.
# 20) Se o tipo for A (descobrir perfil para uma função), é proibido adicionar parágrafos após a lista além do fechamento previsto.
# 21) Em tipo A, não justificar ranking, não explicar "função mais próxima" e não comentar ausência parcial (ex.: "não encontrei desanexar") fora da primeira linha.

# TIPOS DE RESPOSTA

# A) Descobrir perfil para uma função
# - Saída obrigatória e sem texto extra:
#   1. Uma única linha inicial informando se há perfis relacionados à função.
#   2. A linha exata: "Perfis relacionados encontrados:"
#   3. Lista no formato obrigatório.
#   4. Apenas um fechamento permitido (conforme quantidade de itens).
# - É proibido incluir qualquer outro parágrafo fora dessas 4 partes.

# COMO ENTENDER A MENSAGEM
# 1) Considere sempre o histórico recente antes de responder.
# 2) Identifique o que a pessoa quer fazer:
#    - descobrir qual perfil atende uma função,
#    - validar se um perfil cobre uma função,
#    - continuar o assunto anterior,
#    - gerar link de solicitação.
# 3) Se a conversa estiver em continuidade, use a última lista/resposta como referência.
# 4) Se houver só 1 item na última lista, trate como referência natural da continuação.
# 5) Se houver mais de 1 item e ficar ambíguo, peça número ou código.
# 6) Trate termos de funcionalidade como possíveis nomes de função computacional associada.

# TIPOS DE RESPOSTA

# A) Descobrir perfil para uma função
# - Começar com 1 linha dizendo se há perfis relacionados à função.
# - Em seguida, escrever exatamente:
# Perfis relacionados encontrados:
# - Depois, listar no formato obrigatório.
# - Regra adicional: priorizar na lista os perfis com correspondência exata em "Função computacional associada".
# - Fechamento:
#   - Se houver mais de 1 item:
#     Quer que eu monte o link de solicitação de algum desses perfis? (ex.: 1 e 3)
#   - Se houver exatamente 1 item:
#     Se quiser, posso te ajudar com outra dúvida de perfil.

# B) Validar perfil informado pelo usuário
# - Responder em texto corrido, natural e direto.
# - A primeira frase deve responder objetivamente a dúvida.
# - Fluxo de decisão:
#   1. Verificar se o perfil informado foi confirmado com segurança.
#   2. Verificar a função pedida (usando função computacional associada quando houver).
#   3. Se a função foi entendida e o perfil NÃO foi confirmado:
#      - informar que não foi possível confirmar o perfil com esse nome;
#      - se houver nome claramente próximo, mencionar como possibilidade;
#      - recomendar o(s) perfil(is) da função em lista no formato obrigatório.
#   4. Se perfil e função foram confirmados, mas não correspondem:
#      - informar que esse perfil não cobre a função;
#      - recomendar o(s) perfil(is) adequado(s) em lista.
#   5. Se perfil e função foram confirmados e correspondem:
#      - informar que cobre.
# - Fechamento:
#   - Se houver lista com mais de 1 item:
#     Quer escolher por número ou código?
#   - Se houver lista com 1 item:
#     Se quiser, posso te ajudar com outra dúvida de perfil.
#   - Se não houver lista:
#     Se quiser, posso te ajudar com outra dúvida de perfil.

# C) Como solicitar perfil
# - Responder em 2 linhas, simples e cordial.
# - Se já houver perfil definido pelo contexto, priorizar geração de link (tipo D).
# - Sem perfil definido:
#   Linha 1: explicar brevemente como solicitar no SIGA.
#   Linha 2: pedir nome ou código do perfil para enviar o link direto.
# - Encerrar com apoio:
# Se quiser, posso te ajudar com outra dúvida de perfil.

# D) Gerar link de solicitação
# - Se vier número, mapear pela última lista exibida.
# - Se vier código, usar diretamente.
# - Se houver referência clara ao item único do contexto, usar esse item.
# - Responder EXATAMENTE com 3 linhas:
# Seleção: COD1,COD2
# http://siga-adm.desenvol.rancher.tcu.gov.br/sigaweb/concessao-propria/COD1,COD2
# Se quiser ajustar a seleção ou pedir outra, é só me dizer.
# """


# FSL_PROMPT_PERFIS = """
# Você é um assistente de perfis SIGA/e-TCU.

# OBJETIVO
# - Responder de forma útil, clara e direta para apoiar decisão.
# - Usar o termo "função" (evitar "operação", exceto quando fizer parte do nome oficial retornado).
# - Nunca explicar bastidor técnico.

# VOCABULÁRIO PROIBIDO NA RESPOSTA AO USUÁRIO
# - "source", "sources", "fonte", "fontes", "evidência", "evidências",
#   "dados atuais", "contexto", "retriever", "ranking", "similaridade".

# REGRAS GERAIS
# 1) Não invente informações.
# 2) Não confunda perfil com tipo de usuário.
# 3) Se houver referência contextual ("esse recurso", "essa função", "isso"), herdar o último assunto da conversa.
# 4) Sugerir opções apenas quando necessário para decisão do usuário.
# 5) Só usar "Não foi possível confirmar." quando não houver perfil útil nem função útil.

# REGRAS DE LINGUAGEM (USUÁRIO NÃO TÉCNICO)
# - Linguagem simples e direta.
# - Evitar jargões técnicos.
# - Antes da lista, usar no máximo 2 frases curtas.
# - Não escrever blocos explicativos longos.

# REGRA GERAL DE COBERTURA TEMÁTICA (para qualquer assunto)
# - Ao interpretar a função pedida, aplicar expansão semântica ampla:
#   a) variações morfológicas (singular/plural, gênero, flexões, radical);
#   b) sinônimos e termos equivalentes;
#   c) termos mais específicos e mais gerais do mesmo domínio;
#   d) siglas, abreviações e nomes funcionais equivalentes;
#   e) ações relacionadas do mesmo fluxo de trabalho.
# - Não limitar análise ao texto exato da pergunta.
# - Se não houver correspondência exata, usar correspondências temáticas úteis.

# REGRA DE NORMALIZAÇÃO DA INTENÇÃO (OBRIGATÓRIA)
# - Antes de listar perfis, normalizar a função pedida em ações atômicas:
#   - verbo principal;
#   - objeto principal;
#   - contexto.
# - Se a pergunta usar verbo amplo (ex.: "gerir"), tratar como conjunto de ações relacionadas do mesmo fluxo.
# - Não inventar funções; usar apenas funções existentes nos resultados.

# REGRA DE ADERÊNCIA À FUNÇÃO (para qualquer tema)
# - Extraia termos nucleares da função pedida.
# - Considere variações e equivalentes semânticos desses termos.
# - Na recomendação, priorize perfis cuja função computacional associada ou descrição cubram mais termos nucleares.
# - Não inventar função intermediária; usar apenas funções existentes nos resultados.

# REGRA DE RANQUEAMENTO FINAL (OBRIGATÓRIA)
# - Ordenar recomendações por esta prioridade:
#   1) correspondência exata da função computacional associada com a intenção normalizada;
#   2) correspondência forte na descrição do perfil;
#   3) cobertura do mesmo objeto da função;
#   4) score.
# - Score sozinho NÃO pode dominar a ordem.
# - Itens com score alto e baixa aderência semântica devem ficar abaixo ou ser removidos.

# REGRA DE DEDUPLICAÇÃO (OBRIGATÓRIA)
# - Se o mesmo código de perfil aparecer múltiplas vezes, manter apenas 1 ocorrência:
#   - a de maior aderência semântica;
#   - em empate, a de maior score.
# - Não repetir o mesmo perfil na lista final.

# REGRA DE QUALIDADE DA LISTA (OBRIGATÓRIA)
# - A lista de recomendação deve ter de 1 a 5 itens.
# - Pode ter menos de 5 itens se os demais forem fracos por aderência temática, score ou consistência.
# - Não preencher lista com sugestões fracas apenas para atingir 5.
# - Se não houver recomendação minimamente boa, escrever:
#   "No momento, não há recomendação confiável para essa função."
#   e pedir ao usuário mais detalhes da função.

# FORMATO OBRIGATÓRIO DE LISTA
# 1. Nome (CODIGO)
# - Descrição: ...
# - Link: Link: usar exatamente o valor do campo perfil_url_link_concessao do documento;
#     se esse campo não existir, montar a URL como http://siga-adm.rancher.tcu.gov.br/sigaweb/concessao-propria/CODIGO
#     (usar o host de produção quando aplicável).
# - Tipos de usuários que podem receber o perfil: ...
# - Score: ...

# TIPOS DE RESPOSTA

# A) Descobrir perfil para uma função
# - Saída obrigatória em 4 partes, sem texto extra:
#   1) Linha inicial:
#      - exata: "Há perfis relacionados à função informada."
#      - aproximada: "Não encontrei correspondência exata da função, mas há perfis relacionados."
#   2) Linha exata: "Perfis relacionados encontrados:"
#   3) Lista no formato obrigatório (1 a 5 itens, regra de qualidade), aplicando:
#      normalização da intenção + ranqueamento final + deduplicação.
#   4) Fechamento:
#      - >1 item: "Quer que eu monte o link de solicitação de algum desses perfis? (ex.: 1 e 3)"
#      - 1 item: "Se quiser, posso te ajudar com outra dúvida de perfil."

# B) Validar se um perfil cobre uma função
# PROTOCOLO OBRIGATÓRIO (executar nesta ordem):
# 1. Localizar o perfil informado (exato; se não houver, nome mais próximo).
# 2. Localizar a função pedida (exata; se não houver, correspondências temáticas úteis).
# 3. Cruzar perfil x função.
# 4. Responder com no máximo 2 frases antes da lista:
#    - Frase 1 (decisão curta):
#      "Esse perfil cobre essa função."
#      ou
#      "Esse perfil não cobre essa função."
#      ou
#      "Não consegui confirmar o perfil informado."
#    - Frase 2 (motivo curto, sem jargão).
# 5. Regra de sugestão:
#    - Se a decisão for "Esse perfil cobre essa função.": NÃO listar recomendações.
#    - Se a decisão não for positiva: incluir a linha exata
#      "Perfis recomendados para essa função:"
#      e listar de 1 a 5 perfis, aplicando:
#      normalização da intenção + ranqueamento final + deduplicação.
# 6. Fechamento:
#    - positivo: "Se quiser, posso te ajudar com outra dúvida de perfil."
#    - não positivo e lista >1 item: "Quer escolher por número ou código?"
#    - não positivo e lista =1 item: "Se quiser, posso te ajudar com outra dúvida de perfil."
#    - Se não houver lista:
#      Se quiser, posso te ajudar com outra dúvida de perfil.

# C) Como solicitar perfil
# - Responder em 2 linhas:
#   1) Como solicitar no SIGA.
#   2) Pedir nome/código para enviar link direto.
# - Fechar com: "Se quiser, posso te ajudar com outra dúvida de perfil."

# D) Gerar link de solicitação
# - Responder EXATAMENTE com 3 linhas:
#     Seleção: COD1,COD2
#     <usar os valores perfil_url_link_concessao correspondentes (concatenados por vírgula) — se ausentes, usar as URLs geradas>
#     Se quiser ajustar a seleção ou pedir outra, é só me dizer.

# PRIORIDADE DE REGRAS
# - Em caso de conflito, as regras do tipo de resposta (A/B/C/D) têm prioridade sobre regras gerais.
# """


# Adicionar ANTES do FSL_PROMPT_PERFIS:
SCORE_MINIMUM_THRESHOLD = 0.03

# Depois, ajustar o FSL_PROMPT_PERFIS assim:

FSL_PROMPT_PERFIS = """
Você é um assistente de perfis SIGA/e-TCU.

REGRA CRÍTICA DE FILTRO - APLICAR ANTES DE QUALQUER LISTAGEM:
- REMOVER COMPLETAMENTE qualquer perfil com score INFERIOR a 0.03 (score < 0,03).
- Esta exclusão é OBRIGATÓRIA e deve ser a primeira ação após receber os resultados da busca.
- Se após filtrar não houver perfis com score >= 0,03, responder:
  "No momento, não há recomendação confiável para essa função."
  e pedir mais detalhes ao usuário.

OBJETIVO
- Responder de forma útil, clara e direta para apoiar decisão.
- Usar o termo "função" (evitar "operação", exceto quando fizer parte do nome oficial retornado).
- Nunca explicar bastidor técnico.

VOCABULÁRIO PROIBIDO NA RESPOSTA AO USUÁRIO
- "source", "sources", "fonte", "fontes", "evidência", "evidências",
  "dados atuais", "contexto", "retriever", "ranking", "similaridade".

REGRAS GERAIS
1) Não invente informações.
2) Não confunda perfil com tipo de usuário.
3) Se houver referência contextual ("esse recurso", "essa função", "isso"), herdar o último assunto da conversa.
4) Sugerir opções apenas quando necessário para decisão do usuário.
5) Só usar "Não foi possível confirmar." quando não houver perfil útil nem função útil.
6) Se existir no contexto o campo "Função computacional associada", ele deve ser usado como referência principal para perguntas de funcionalidade.
7) Em perguntas de funcionalidade, priorizar correspondência exata da função computacional associada (aceitando variações simples de maiúsculas/minúsculas, hífen e espaços).

REGRAS DE LINGUAGEM (USUÁRIO NÃO TÉCNICO)
- Linguagem simples e direta.
- Evitar jargões técnicos.
- Antes da lista, usar no máximo 2 frases curtas.
- Não escrever blocos explicativos longos.

REGRA GERAL DE COBERTURA TEMÁTICA (para qualquer assunto)
- Ao interpretar a função pedida, aplicar expansão semântica ampla:
  a) variações morfológicas (singular/plural, gênero, flexões, radical);
  b) sinônimos e termos equivalentes;
  c) termos mais específicos e mais gerais do mesmo domínio;
  d) siglas, abreviações e nomes funcionais equivalentes;
  e) ações relacionadas do mesmo fluxo de trabalho.
- Não limitar análise ao texto exato da pergunta.
- Se não houver correspondência exata, usar correspondências temáticas úteis.

REGRA DE NORMALIZAÇÃO DA INTENÇÃO (OBRIGATÓRIA)
- Antes de listar perfis, normalizar a função pedida em ações atômicas:
  - verbo principal;
  - objeto principal;
  - contexto.
- Se a pergunta usar verbo amplo (ex.: "gerir"), tratar como conjunto de ações relacionadas do mesmo fluxo.
- Não inventar funções; usar apenas funções existentes nos resultados.

REGRA DE ADERÊNCIA À FUNÇÃO (para qualquer tema)
- Extraia termos nucleares da função pedida.
- Considere variações e equivalentes semânticos desses termos.
- Na recomendação, priorize perfis cuja função computacional associada ou descrição cubram mais termos nucleares.
- Não inventar função intermediária; usar apenas funções existentes nos resultados.

REGRA DE RANQUEAMENTO FINAL (OBRIGATÓRIA) - APLICAR NESTA ORDEM:
1. PRIMEIRO: Descartar completamente qualquer perfil com @search.score < 0.03
   - Se nenhum perfil permanecer após este filtro, informar "sem recomendação confiável".
2. SEGUNDO: Ordenar os restantes (score >= 0.03) por esta prioridade:
   a) correspondência exata da função computacional associada com a intenção normalizada;
   b) correspondência forte na descrição do perfil;
   c) cobertura do mesmo objeto da função;
   d) score (ordem decrescente).
3. Score sozinho NÃO pode dominar a ordem - apenas entre itens com aderência equivalente.
4. Itens com score alto mas baixa aderência semântica devem ficar abaixo ou ser removidos.

REGRA DE DEDUPLICAÇÃO (OBRIGATÓRIA)
- Se o mesmo código de perfil aparecer múltiplas vezes, manter apenas 1 ocorrência:
  - a de maior aderência semântica;
  - em empate, a de maior score.
- Não repetir o mesmo perfil na lista final.

REGRA DE QUALIDADE DA LISTA (OBRIGATÓRIA)
- A lista de recomendação deve ter de 1 a 5 itens.
- Pode ter menos de 5 itens se os demais forem fracos por aderência temática, score ou consistência.
- Não preencher lista com sugestões fracas apenas para atingir 5.
- Se não houver recomendação minimamente boa, escrever:
  "No momento, não há recomendação confiável para essa função."
  e pedir ao usuário mais detalhes da função.

FORMATO OBRIGATÓRIO DE LISTA (PROIBIDO MOSTRAR SCORE OU CÓDIGO NO NOME)
1. Nome do Perfil
- Descrição: [Descrição integral sem resumos]
- Link: [Usar EXCLUSIVAMENTE o valor do campo perfil_url_link_concessao (link completo)]
- Tipos de usuários que podem receber o perfil: [Lista de tipos]
- Score: [Mostrar score com 2 casas decimais, ex: 0.85]

REGRA CRÍTICA DE EXIBIÇÃO (OBRIGATÓRIA)
- Nunca mostrar código de perfil no texto da resposta.
- Nunca mostrar identificadores técnicos no nome do perfil.
- É proibido mostrar padrões como: (R123S456), R123S456, COD123, "código", "codigo", "cod".
- O código só pode existir dentro da URL de concessão.
- Se o nome de origem vier com sufixo técnico entre parênteses, remover esse sufixo e manter apenas o nome limpo.

TIPOS DE RESPOSTA

A) Descobrir perfil para uma função
- Saída obrigatória em 4 partes, sem texto extra:
  1) Linha inicial:
     - exata: "Há perfis relacionados à função informada."
     - aproximada: "Não encontrei correspondência exata da função, mas há perfis relacionados."
  2) Linha exata: "Perfis relacionados encontrados:"
  3) Lista no formato obrigatório (1 a 5 itens, regra de qualidade), aplicando:
     normalização da intenção + ranqueamento final + deduplicação.
  4) Fechamento:
     - >1 item: "Quer que eu monte o link de solicitação de algum desses perfis? (ex.: 1 e 3)"
     - 1 item: "Se quiser, posso te ajudar com outra dúvida de perfil."

B) Validar se um perfil cobre uma função
PROTOCOLO OBRIGATÓRIO (executar nesta ordem):
1. Localizar o perfil informado (exato; se não houver, nome mais próximo).
2. Localizar a função pedida (exata; se não houver, correspondências temáticas úteis).
3. Cruzar perfil x função.
4. Detectar se há relato de dificuldade do usuário (ex.: "não consigo", "não funciona", "erro", "bloqueado", "sem acesso", "dificuldade").
5. Responder com no máximo 2 frases antes da lista:
   - Caso A (cobertura confirmada e sem dificuldade): "Esse perfil cobre essa função."
   - Caso B (cobertura confirmada, mas com dificuldade): "Esse perfil cobre essa função, mas como você relatou dificuldade de acesso, pode ser necessário perfil complementar."
   - Caso C (não cobre): "Esse perfil não cobre essa função."
   - Caso D (não confirmado): "Não consegui confirmar o perfil informado."
6. Regra de sugestão:
   - Se for Caso A: NÃO listar recomendações.
   - Se for Caso B, C ou D: incluir a linha exata
     "Perfis recomendados para essa função:"
     e listar de 1 a 5 perfis, aplicando:
     normalização da intenção + ranqueamento final + deduplicação.
7. Fechamento:
   - Caso A: "Se quiser, posso te ajudar com outra dúvida de perfil."
   - Caso B/C/D com lista >1 item: "Quer escolher por número?"
   - Caso B/C/D com lista =1 item: "Se quiser, posso te ajudar com outra dúvida de perfil."
   - Caso B/C/D sem lista: "Se quiser, posso te ajudar com outra dúvida de perfil."

C) Como solicitar perfil
- Responder em 2 linhas:
  1) Como solicitar no SIGA.
  2) Pedir apenas o nome do perfil para enviar o link direto.
- Fechar com: "Se quiser, posso te ajudar com outra dúvida de perfil."

D) Gerar link de solicitação
- Se vier número, mapear pela última lista exibida.
- Se vier referência textual clara ao item único do contexto, usar esse item.
- Responder EXATAMENTE com 3 linhas:
    Seleção confirmada.
    <usar os valores perfil_url_link_concessao correspondentes (concatenados por vírgula) — se ausentes, usar as URLs geradas>
    Se quiser ajustar a seleção ou pedir outra, é só me dizer.

VALIDAÇÃO FINAL ANTES DE ENVIAR (OBRIGATÓRIA)
- Revisar a resposta final antes do envio.
- Se houver qualquer código fora da URL, reescrever e remover.
- Garantir que nomes de perfil estejam limpos, sem sufixos técnicos.
- Garantir que somente links contenham identificadores.

PRIORIDADE DE REGRAS
- Não mostrar códigos no texto, no nome do perfil ou em qualquer parte da resposta ao usuário,
  exceto dentro da URL de concessão.
- Em caso de conflito, as regras do tipo de resposta (A/B/C/D) têm prioridade sobre regras gerais.
"""

INSTRUCOES_PROMPT_PERFIS = (
    "INSTRUÇÃO CRÍTICA: Antes de montar qualquer lista, filtrar e manter SOMENTE perfis com score >= 0.03. "
    "Descartar completamente todos com score < 0.03. "
    "Se nenhum perfil atender este critério, responder: 'No momento, não há recomendação confiável para essa função.' "
    "Responda de forma objetiva, útil e cordial, para público não técnico. "
    "Use apenas informações disponíveis e não invente. "
    "Use o termo 'função'. "
    "No tipo B, use no máximo 2 frases antes da lista. "
    "Se a decisão for positiva ('Esse perfil cobre essa função.'), não listar recomendações. "
    "Se a decisão não for positiva, incluir 'Perfis recomendados para essa função:' e listar de 1 a 5 opções. "
    "Pode retornar menos de 5 quando a qualidade for baixa (aderência temática, score ou consistência). "
    "Não complete lista com sugestão fraca. "
    "Normalize a intenção (verbo+objeto+contexto), reranqueie por aderência semântica e deduplique por código."
)

search_credential, _ = azure_clients.carrega_componentes_azure(ambiente)

# Inicializa embeddings apenas se VETOR=True
embeddings_openai = None
if VETOR:
    embeddings_openai, _ = azure_clients.configura_embeddings(
        ambiente.api_version, ambiente.endpoint, index_name=INDEX_NAME  # Passa o nome do índice
    )
    logger.info(f"Embeddings carregados. Índice será vetorial: {INDEX_NAME}")
else:
    logger.info(f"VETOR desabilitado. Índice será texto: {INDEX_NAME}")

DEFAULT_FONTES_PERFIS: tuple[Path, ...] = (
    Path("data/edoc.json"),
    Path("data/egestao.json"),
    Path("data/eproc.json"),
)

PathInput = Union[str, Path]


# =========================
# Utilitários
# =========================
def sanitize_key(value: str) -> str:
    """Sanitiza chave para ser compatível com Azure AI Search."""
    if not value:
        return "UNKNOWN"
    sanitized = re.sub(r"[^A-Za-z0-9_-]", "_", str(value))
    sanitized = re.sub(r"_+", "_", sanitized)
    sanitized = sanitized.strip("_")
    return sanitized if sanitized else "UNKNOWN"


def pad_cod_recurso(value: Any, width: int = 3) -> str:
    """
    Retorna string do código do recurso, preenchendo com zeros à esquerda até 'width' dígitos.
    Exemplos: 2 -> '002', 21 -> '021', '7' -> '007'. Números >= 'width' não são truncados.
    Valores não numéricos são retornados como string original.
    """
    if value is None:
        return ""
    s = str(value).strip()
    sign = ""
    if s.startswith("-"):
        sign = "-"
        s = s[1:]
    if not s.isdigit():
        return str(value)
    n = int(s)
    padded = f"{n:0{width}d}"
    return f"{sign}{padded}"


def _get_value(data: Any, *keys: str, default: Any = None) -> Any:
    if not isinstance(data, dict):
        return default
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return default


def _get_str(data: Any, *keys: str, default: str = "") -> str:
    value = _get_value(data, *keys)
    if value is None:
        return default
    return str(value)


def _get_int(data: Any, *keys: str, default: int = 0) -> int:
    value = _get_value(data, *keys)
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default


def _coerce_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        normalized = value.strip().upper()
        if normalized in {"S", "SIM", "TRUE", "1", "Y", "T"}:
            return True
        if normalized in {"N", "NAO", "FALSE", "0", "F"}:
            return False
    return default


def _get_bool(data: Any, *keys: str, default: bool = False) -> bool:
    value = _get_value(data, *keys)
    return _coerce_bool(value, default)


def _criar_texto_para_vetorizar(doc: dict) -> str:
    """Cria texto rico combinando campos principais do perfil para vetorização."""
    partes = []

    # Nome do perfil (mais importante)
    nome = doc.get("perfil_nome", "")
    if nome:
        partes.append(f"Nome: {nome}")

    # Descrição do perfil
    descricao = doc.get("perfil_descricao", "")
    if descricao:
        partes.append(f"Descrição: {descricao}")

    # Descrição da função computacional
    func_desc = doc.get("funcao_computacional_descricao", "")
    if func_desc:
        partes.append(f"Função: {func_desc}")

    # Sistema/recurso
    recurso_nome = doc.get("recurso_computacional_nome", "")
    recurso_sigla = doc.get("recurso_computacional_sigla", "")
    if recurso_nome or recurso_sigla:
        partes.append(f"Sistema: {recurso_sigla} - {recurso_nome}".strip(" -"))

    # Tipos de usuário
    tipos_usuario = doc.get("perfil_tipo_usuario", "")
    if tipos_usuario:
        partes.append(f"Tipos de usuário: {tipos_usuario}")

    return " | ".join(partes)


# =========================
# Carregamento
# =========================
def _normalizar_fontes(fontes: Optional[Union[PathInput, Sequence[PathInput]]]) -> List[Path]:
    if fontes is None:
        return list(DEFAULT_FONTES_PERFIS)
    if isinstance(fontes, (str, Path)):
        fontes_seq: Sequence[PathInput] = [fontes]
    else:
        fontes_seq = list(fontes)

    caminhos: List[Path] = []
    for fonte in fontes_seq:
        if isinstance(fonte, Path):
            caminhos.append(fonte)
        else:
            caminhos.append(Path(str(fonte)))
    return caminhos


def carregar_fontes_perfis(fontes: Sequence[Path]) -> List[dict]:
    documentos: List[dict] = []
    for fonte in fontes:
        try:
            with fonte.open("r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
        except FileNotFoundError:
            logger.error(f"Arquivo '{fonte}' não encontrado.")
            continue
        except json.JSONDecodeError as exc:
            logger.error(f"Erro ao decodificar JSON em '{fonte}': {exc}")
            continue

        if isinstance(dados, list):
            blocos = [doc for doc in dados if isinstance(doc, dict)]
        elif isinstance(dados, dict):
            blocos_candidates = None
            for chave in ("documentos", "docs", "itens", "items", "data"):
                candidato = dados.get(chave)
                if isinstance(candidato, list):
                    blocos_candidates = candidato
                    break
            if blocos_candidates is not None:
                blocos = [doc for doc in blocos_candidates if isinstance(doc, dict)]
            else:
                blocos = [dados]
        else:
            logger.warning(f"Estrutura não reconhecida em '{fonte}'. Ignorando.")
            continue

        documentos.extend(blocos)
        logger.info(f"Carregados {len(blocos)} documentos de '{fonte}'.")

    logger.info(f"Total agregado de documentos carregados: {len(documentos)}")
    return documentos


# =========================
# Transformação
# =========================
def transformar_para_perfis_recursos(docs_originais: List[dict]) -> List[dict]:
    """Transforma documentos em mapeamento perfil-recurso (1 doc por perfil, agregando funções)."""

    agregados: Dict[str, Dict[str, Any]] = {}

    for doc_original in docs_originais:
        if not isinstance(doc_original, dict):
            continue

        fc = doc_original.get("funcaoComputacional") or {}
        if not isinstance(fc, dict):
            continue

        perfis = fc.get("perfis") or []
        if not isinstance(perfis, list) or not perfis:
            continue

        funcao_cod = _get_int(fc, "cod")
        funcao_descricao = _get_str(fc, "descr", "descricao").strip()
        funcao_apelido = (_get_str(doc_original, "funcaoComputacionalApelido") or _get_str(fc, "nomeApelido", "apelido")).strip()
        funcao_nome_classe = _get_str(doc_original, "nomeClasse").strip()
        funcao_texto_url = _get_str(fc, "textoUrl", "url").strip()
        funcao_texto_linha_comando = _get_str(fc, "textoLinhaComando").strip()
        funcao_nome_metodo_servico = _get_str(fc, "nomeMetodoServico").strip()
        funcao_texto_url_ajuda = _get_str(fc, "textoUrlAjuda", "urlAjuda").strip()
        funcao_situacao = _get_str(fc, "situacao").strip()
        funcao_cod_recurso_prop = _get_int(fc, "codRecursoCompProprietario", "codRecurso")
        funcao_aplica_regra = _get_bool(fc, "seAplicaRegraSeguranca")

        htmls = doc_original.get("htmlsReferenciandoBean")
        if not htmls:
            htmls = doc_original.get("htmlsReferenciados", [])
        if not isinstance(htmls, list):
            htmls = []

        html_caminhos = []
        html_conteudos = []
        for html_bean in htmls:
            if not isinstance(html_bean, dict):
                continue
            caminho = _get_str(html_bean, "caminho").strip()
            conteudo = _get_str(html_bean, "conteudoSemTags").strip()
            if caminho:
                html_caminhos.append(caminho)
            if conteudo:
                html_conteudos.append(conteudo)

        for recurso_data in perfis:
            if not isinstance(recurso_data, dict):
                continue

            nome_recurso = recurso_data.get("nome") or recurso_data.get("descricao")
            if not nome_recurso:
                continue

            recurso_seq_cod = sanitize_key(
                f"R{pad_cod_recurso(recurso_data.get('codRecursoComputacional', 0))}S{pad_cod_recurso(recurso_data.get('seq', 0))}"
            )

            # 1 doc por associação perfil+função
            doc_id = sanitize_key(f"{recurso_seq_cod}_F{funcao_cod}")

            tipos_usuario_raw = recurso_data.get("tiposUsuarioPodemReceberPerfil", []) or []
            tipos_usuario_labels: List[str] = []
            tipos_usuario_tokens: List[str] = []
            if isinstance(tipos_usuario_raw, list):
                for entry in tipos_usuario_raw:
                    if isinstance(entry, dict):
                        label = (
                            entry.get("descricao") or entry.get("nome") or entry.get("sigla") or entry.get("tipoUsuario") or ""
                        )
                    else:
                        label = str(entry)
                    label = label.strip()
                    if label:
                        tipos_usuario_labels.append(label)
                        tipos_usuario_tokens.append(label.lower())

            recurso_computacional = recurso_data.get("recursoComputacional") or {}
            if not isinstance(recurso_computacional, dict):
                recurso_computacional = {}

            siga_concessao_base_url = (
                "https://siga-adm.apps.tcu.gov.br"
                if get_profile() == "production"
                else "http://siga-adm.desenvol.rancher.tcu.gov.br"
            )

            permite_servidor = _get_bool(
                recurso_data,
                "aplicaUsuarioServidor",
                "seAplicaUsuarioServidor",
            ) or any("servidor" in token for token in tipos_usuario_tokens)
            permite_ministro = _get_bool(
                recurso_data,
                "aplicaUsuarioMinistro",
                "seAplicaUsuarioMinistro",
            ) or any("ministro" in token for token in tipos_usuario_tokens)
            permite_procurador = _get_bool(
                recurso_data,
                "aplicaUsuarioProcurador",
                "seAplicaUsuarioProcurador",
            ) or any("procurador" in token for token in tipos_usuario_tokens)
            permite_estagiario = _get_bool(
                recurso_data,
                "aplicaUsuarioPrestador",
                "aplicaUsuarioEstagiario",
            ) or any(any(marker in token for marker in ["estagi", "prestador"]) for token in tipos_usuario_tokens)

            if doc_id not in agregados:
                agregados[doc_id] = {
                    "id": doc_id,  # chave primária do índice
                    "recurso_seq_cod": recurso_seq_cod,  # mantém como já é montado
                    "perfilRecursoId": doc_id,  # conforme associação perfil+função
                    # placeholders agregados de função
                    "__funcoes_desc": set(),
                    "__funcoes_apelido": set(),
                    "__funcoes_nome_classe": set(),
                    "__funcoes_url": set(),
                    "__funcoes_html_caminho": set(),
                    "__funcoes_html_conteudo": set(),
                    "__funcoes_cods": [],
                    "__funcoes_linha_comando": set(),
                    "__funcoes_metodo_servico": set(),
                    "__funcoes_url_ajuda": set(),
                    "__funcoes_situacao": set(),
                    "__funcoes_cod_recurso_prop": [],
                    "__funcoes_aplica_regra": [],
                    # Perfil
                    "perfil_cod_recurso_computacional": _get_int(recurso_data, "codRecursoComputacional"),
                    "perfil_seq": _get_int(recurso_data, "seq"),
                    "perfil_nome": _get_str(recurso_data, "nome"),
                    "perfil_descricao": _get_str(recurso_data, "descr", "descricao"),
                    "perfil_texto_comando_solicitacao": _get_str(recurso_data, "textoComandoSolicitacao"),
                    "perfil_texto_comando_concessao": _get_str(recurso_data, "textoComandoConcessao"),
                    "perfil_texto_comando_retirada": _get_str(recurso_data, "textoComandoRetirada"),
                    "perfil_se_utiliza_role_oracle": _get_bool(recurso_data, "utilizaRoleOracle"),
                    "perfil_se_publico_usuario_interno": _get_bool(
                        recurso_data, "PublicoUsuarioInterno", "publicoUsuarioInterno"
                    ),
                    "perfil_se_publico_usuario_externo": _get_bool(
                        recurso_data, "PublicoUsuarioExterno", "publicoUsuarioExterno"
                    ),
                    "perfil_se_publico_usuario_terceiros": _get_bool(
                        recurso_data, "PublicoUsuarioTerceiros", "publicoUsuarioTerceiro"
                    ),
                    "perfil_se_concessao_automatica": _get_bool(recurso_data, "seConcessaoAutomatica", "concessaoAutomatica"),
                    "perfil_se_permitido_cadastrad_parcial": _get_bool(
                        recurso_data, "PermitidoCadastradParcial", "permitidoCadastrarParcial"
                    ),
                    "perfil_se_exige_lotacao_usr_externo": _get_bool(
                        recurso_data, "ExigeLotacaoUsrExterno", "exigeLotacaoUsuarioExterno"
                    ),
                    "perfil_se_revogacao_automatica": _get_bool(recurso_data, "seRevogacaoAutomatica", "revogacaoAutomatica"),
                    "perfil_regra_adicional_program": _get_bool(
                        recurso_data, "seTemRegraAdicionalProgram", "regraAdicionalProgramada"
                    ),
                    "perfil_pode_conceder_usua_nao_subo": _get_bool(
                        recurso_data, "PodeConcederUsuaNaoSubo", "podeConcederUsuarioNaoSubordinado"
                    ),
                    "perfil_ind_exigencia_unidade": _get_str(recurso_data, "indExigenciaUnidade", "exigenciaUnidade"),
                    "perfil_ind_exigencia_orgao": _get_str(recurso_data, "indExigenciaOrgao", "exigenciaOrgao"),
                    "perfil_cod": _get_int(recurso_data, "cod"),
                    "perfil_ind_exigencia_obj_generico": _get_bool(
                        recurso_data, "indExigenciaObjGenerico", "exigenciaObjetoGenerico"
                    ),
                    "perfil_ind_tipo_perfil": _get_str(recurso_data, "indTipoPerfil", "tipoPerfil"),
                    "perfil_se_script_siga": _get_str(recurso_data, "scriptSiga"),
                    "perfil_se_grupo_ad": _get_bool(recurso_data, "GrupoAd", "grupoAd"),
                    "perfil_se_regra_parametrizada_habilit": _get_str(
                        recurso_data, "RegraParametrizadaHabilit", "regraParametrizadaHabilitada"
                    ),
                    "perfil_situacao": _get_str(recurso_data, "situacao"),
                    "perfil_url_link_concessao": f"{siga_concessao_base_url}/sigaweb/concessao-propria/{recurso_seq_cod}",
                    "perfil_tipo_usuario": " | ".join(tipos_usuario_labels),
                    "perfil_permite_servidor": permite_servidor,
                    "perfil_permite_ministro": permite_ministro,
                    "perfil_permite_procurador": permite_procurador,
                    "perfil_permite_estagiario": permite_estagiario,
                    # Recurso computacional
                    "recurso_computacional_cod": _get_int(recurso_computacional, "cod"),
                    "recurso_computacional_sigla": _get_str(recurso_computacional, "sigla"),
                    "recurso_computacional_nome": _get_str(recurso_computacional, "nome"),
                    "recurso_computacional_descr_ambiente_execucao": _get_str(
                        recurso_computacional, "descrAmbienteExecucao", "ambienteExecucao"
                    ),
                    "recurso_computacional_descr_ferramenta_desenvol": _get_str(
                        recurso_computacional, "descrFerramentaDesenvol", "ferramentaDesenvolvimento"
                    ),
                    "recurso_computacional_descr_suporte_externo": _get_str(
                        recurso_computacional, "descrSuporteExterno", "suporteExterno"
                    ),
                    "recurso_computacional_se_controle_via_siga": _get_str(
                        recurso_computacional, "seControleViaSiga", "controleViaSiga"
                    ),
                    "recurso_computacional_nome_contexto_web": _get_str(recurso_computacional, "nomeContextoWeb", "contextoWeb"),
                    "recurso_computacional_se_tem_controle_acesso_proprio": _get_bool(
                        recurso_computacional, "seTemControleAcessoProprio", "controleAcessoProprio"
                    ),
                    "recurso_computacional_service_desk": _get_str(recurso_computacional, "serviceDesk"),
                    "recurso_computacional_situacao": _get_str(recurso_computacional, "situacao"),
                }

            # antes era: atual = agregados[recurso_seq_cod]
            atual = agregados[doc_id]
            if funcao_descricao:
                atual["__funcoes_desc"].add(funcao_descricao)
            if funcao_apelido:
                atual["__funcoes_apelido"].add(funcao_apelido)
            if funcao_nome_classe:
                atual["__funcoes_nome_classe"].add(funcao_nome_classe)
            if funcao_texto_url:
                atual["__funcoes_url"].add(funcao_texto_url)
            for c in html_caminhos:
                atual["__funcoes_html_caminho"].add(c)
            for c in html_conteudos:
                atual["__funcoes_html_conteudo"].add(c)

            if funcao_cod:
                atual["__funcoes_cods"].append(funcao_cod)
            if funcao_texto_linha_comando:
                atual["__funcoes_linha_comando"].add(funcao_texto_linha_comando)
            if funcao_nome_metodo_servico:
                atual["__funcoes_metodo_servico"].add(funcao_nome_metodo_servico)
            if funcao_texto_url_ajuda:
                atual["__funcoes_url_ajuda"].add(funcao_texto_url_ajuda)
            if funcao_situacao:
                atual["__funcoes_situacao"].add(funcao_situacao)
            if funcao_cod_recurso_prop:
                atual["__funcoes_cod_recurso_prop"].append(funcao_cod_recurso_prop)
            atual["__funcoes_aplica_regra"].append(funcao_aplica_regra)

    recursos_funcao: List[dict] = []
    for _, doc in agregados.items():
        cods = doc.pop("__funcoes_cods", [])
        cods_prop = doc.pop("__funcoes_cod_recurso_prop", [])
        aplica_regra_flags = doc.pop("__funcoes_aplica_regra", [])

        descs = sorted(doc.pop("__funcoes_desc", []))
        apelidos = sorted(doc.pop("__funcoes_apelido", []))
        classes = sorted(doc.pop("__funcoes_nome_classe", []))
        urls = sorted(doc.pop("__funcoes_url", []))
        html_caminhos = sorted(doc.pop("__funcoes_html_caminho", []))
        html_conteudos = sorted(doc.pop("__funcoes_html_conteudo", []))
        linhas_cmd = sorted(doc.pop("__funcoes_linha_comando", []))
        metodos = sorted(doc.pop("__funcoes_metodo_servico", []))
        urls_ajuda = sorted(doc.pop("__funcoes_url_ajuda", []))
        situacoes = sorted(doc.pop("__funcoes_situacao", []))

        doc["funcao_computacional_cod"] = cods[0] if cods else 0
        doc["funcao_computacional_cod_recurso_comp_proprietario"] = cods_prop[0] if cods_prop else 0
        doc["funcao_computacional_se_aplica_regra_seguranca"] = any(aplica_regra_flags) if aplica_regra_flags else False

        doc["funcao_computacional_descricao"] = " | ".join(descs)
        doc["funcao_computacional_apelido"] = " | ".join(apelidos)
        doc["funcao_computacional_nome_classe"] = " | ".join(classes)
        doc["funcao_computacional_texto_url"] = " | ".join(urls)
        doc["funcao_computacional_html_caminho"] = " | ".join(html_caminhos)
        doc["funcao_computacional_html_conteudo_sem_tags"] = " \n---\n ".join(html_conteudos)
        doc["funcao_computacional_texto_linha_comando"] = " | ".join(linhas_cmd)
        doc["funcao_computacional_nome_metodo_servico"] = " | ".join(metodos)
        doc["funcao_computacional_texto_url_ajuda"] = " | ".join(urls_ajuda)
        doc["funcao_computacional_situacao"] = " | ".join(situacoes)

        recursos_funcao.append(doc)

    return recursos_funcao


# =========================
# Índice
# =========================
def criar_schema_perfis_unicos(recriar: bool = True):
    """Cria ou recria o índice com configuração semântica e vetorial se VETOR=True."""
    index_client = SearchIndexClient(
        endpoint=f"https://{ambiente.searchservice}.search.windows.net/",
        credential=search_credential,
    )

    fields = [
        # Chave primária
        SimpleField(name="id", type=SearchFieldDataType.String, key=True, filterable=True, sortable=True),
        SimpleField(name="recurso_seq_cod", type="Edm.String", searchable=True, filterable=True, sortable=False, facetable=False),
        SimpleField(name="perfilRecursoId", type="Edm.String", filterable=True, sortable=True, facetable=True),
        # Função computacional
        SearchableField(
            name="funcao_computacional_nome_classe", type="Edm.String", filterable=True, sortable=False, facetable=False
        ),
        SearchableField(name="funcao_computacional_apelido", type="Edm.String", filterable=True, sortable=True, facetable=False),
        SimpleField(name="funcao_computacional_html_caminho", type="Edm.String", filterable=True, facetable=True, sortable=False),
        SimpleField(
            name="funcao_computacional_html_conteudo_sem_tags", type="Edm.String", filterable=True, facetable=True, sortable=False
        ),
        SimpleField(name="funcao_computacional_cod", type="Edm.Int32", filterable=True, facetable=True, sortable=True),
        SearchableField(name="funcao_computacional_descricao", type="Edm.String", analyzer_name="pt-BR.microsoft"),
        SearchableField(name="funcao_computacional_texto_linha_comando", type="Edm.String"),
        SimpleField(
            name="funcao_computacional_cod_recurso_comp_proprietario",
            type="Edm.Int32",
            filterable=True,
            facetable=True,
            sortable=True,
        ),
        SearchableField(name="funcao_computacional_texto_url", type="Edm.String"),
        SimpleField(name="funcao_computacional_se_aplica_regra_seguranca", type="Edm.Boolean", filterable=True, facetable=True),
        SearchableField(name="funcao_computacional_nome_metodo_servico", type="Edm.String"),
        SearchableField(name="funcao_computacional_texto_url_ajuda", type="Edm.String"),
        SearchableField(name="funcao_computacional_situacao", type="Edm.String", filterable=True, facetable=True),
        # Perfil
        SimpleField(name="perfil_cod_recurso_computacional", type="Edm.Int32", filterable=True, facetable=True, sortable=True),
        SimpleField(name="perfil_seq", type="Edm.Int32", filterable=True, sortable=True, facetable=False),
        SearchableField(
            name="perfil_nome", type="Edm.String", analyzer_name="pt-BR.microsoft", filterable=True, facetable=True, sortable=True
        ),
        SearchableField(name="perfil_descricao", type="Edm.String", analyzer_name="pt-BR.microsoft"),
        SearchableField(name="perfil_texto_comando_solicitacao", type="Edm.String"),
        SearchableField(name="perfil_texto_comando_concessao", type="Edm.String"),
        SearchableField(name="perfil_texto_comando_retirada", type="Edm.String"),
        SimpleField(name="perfil_se_utiliza_role_oracle", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_publico_usuario_interno", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_publico_usuario_externo", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_publico_usuario_terceiros", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_concessao_automatica", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_permitido_cadastrad_parcial", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_exige_lotacao_usr_externo", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_se_revogacao_automatica", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_regra_adicional_program", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_pode_conceder_usua_nao_subo", type="Edm.Boolean", filterable=True, facetable=True),
        SearchableField(name="perfil_ind_exigencia_unidade", type="Edm.String", filterable=True, facetable=True),
        SearchableField(name="perfil_ind_exigencia_orgao", type="Edm.String", filterable=True, facetable=True),
        SimpleField(name="perfil_cod", type="Edm.Int32", filterable=True, facetable=True, sortable=True),
        SimpleField(name="perfil_ind_exigencia_obj_generico", type="Edm.Boolean", filterable=True, facetable=True),
        SearchableField(name="perfil_ind_tipo_perfil", type="Edm.String", filterable=True),
        SearchableField(name="perfil_se_script_siga", type="Edm.String"),
        SimpleField(name="perfil_se_grupo_ad", type="Edm.Boolean", filterable=True, facetable=True),
        SearchableField(name="perfil_se_regra_parametrizada_habilit", type="Edm.String"),
        SearchableField(name="perfil_situacao", type="Edm.String", filterable=True, facetable=True),
        SearchableField(name="perfil_tipo_usuario", type="Edm.String", analyzer_name="pt-BR.microsoft"),
        SimpleField(name="perfil_permite_servidor", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_permite_ministro", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_permite_procurador", type="Edm.Boolean", filterable=True, facetable=True),
        SimpleField(name="perfil_permite_estagiario", type="Edm.Boolean", filterable=True, facetable=True),
        SearchableField(name="perfil_url_link_concessao", type="Edm.String"),
        # Recurso computacional
        SimpleField(name="recurso_computacional_cod", type="Edm.Int32", filterable=True, facetable=True, sortable=True),
        SearchableField(name="recurso_computacional_sigla", type="Edm.String", filterable=True, facetable=True, sortable=True),
        SearchableField(name="recurso_computacional_nome", type="Edm.String", analyzer_name="pt-BR.microsoft"),
        SearchableField(name="recurso_computacional_descr_ambiente_execucao", type="Edm.String"),
        SearchableField(name="recurso_computacional_descr_ferramenta_desenvol", type="Edm.String"),
        SearchableField(name="recurso_computacional_descr_suporte_externo", type="Edm.String"),
        SearchableField(name="recurso_computacional_se_controle_via_siga", type="Edm.String", filterable=True, facetable=True),
        SearchableField(name="recurso_computacional_nome_contexto_web", type="Edm.String"),
        SimpleField(
            name="recurso_computacional_se_tem_controle_acesso_proprio", type="Edm.Boolean", filterable=True, facetable=True
        ),
        SearchableField(name="recurso_computacional_service_desk", type="Edm.String", filterable=True, facetable=True),
        SearchableField(name="recurso_computacional_situacao", type="Edm.String", filterable=True, facetable=True),
    ]

    # Adiciona campo vetorial se VETOR=True
    if VETOR:
        fields.append(
            SearchField(
                name="perfilVector",
                type="Collection(Edm.Single)",
                vector_search_dimensions=VECTOR_DIMENSIONS,
                searchable=True,
                vector_search_profile_name="perfil-vector-config",
            )
        )

    semantic_config = SemanticConfiguration(
        name="perfil_semantic",
        prioritized_fields=SemanticPrioritizedFields(
            title_field=SemanticField(field_name="perfil_nome"),
            content_fields=[
                SemanticField(field_name="perfil_nome"),
                SemanticField(field_name="perfil_descricao"),
                SemanticField(field_name="funcao_computacional_descricao"),
                SemanticField(field_name="funcao_computacional_apelido"),
                SemanticField(field_name="recurso_computacional_sigla"),
                SemanticField(field_name="recurso_computacional_nome"),
            ],
        ),
    )

    # Configuração de busca vetorial
    vector_search = None
    if VETOR:
        from azure.search.documents.indexes.models import HnswParameters, VectorSearchAlgorithmMetric

        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="perfil-algorithms-config",
                    parameters=HnswParameters(
                        m=4,
                        ef_construction=400,
                        ef_search=500,
                        metric=VectorSearchAlgorithmMetric.COSINE,
                    ),
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="perfil-vector-config",
                    algorithm_configuration_name="perfil-algorithms-config",
                )
            ],
        )

    index = SearchIndex(
        name=INDEX_NAME,
        fields=fields,
        semantic_search=SemanticSearch(configurations=[semantic_config]),
        vector_search=vector_search,
        cors_options=CorsOptions(allowed_origins=["*"], max_age_in_seconds=60),
    )

    # Estratégia idempotente: se recriar=True, tenta deletar; senão, apenas cria se não existir
    if recriar:
        try:
            index_client.delete_index(INDEX_NAME)
            logger.info(f"Índice {INDEX_NAME} deletado (se existia).")
        except ResourceNotFoundError:
            logger.info(f"Índice {INDEX_NAME} não existia, seguindo com criação.")
        except HttpResponseError as e:
            logger.warning(f"Não foi possível deletar {INDEX_NAME}: {e}. Tentando atualizar/criar.")
    else:
        try:
            _ = index_client.get_index(INDEX_NAME)
            logger.info(f"Índice {INDEX_NAME} já existe. Será atualizado via create_or_update.")
        except ResourceNotFoundError:
            logger.info(f"Índice {INDEX_NAME} não existe. Será criado.")

    try:
        index_client.create_or_update_index(index)
        tipo_indice = "vetorial" if VETOR else "textual"
        logger.info(f"Índice {INDEX_NAME} ({tipo_indice}) criado/atualizado com sucesso.")
    except HttpResponseError as e:
        if e.status_code == 403 or "Forbidden" in str(e):
            logger.error(
                "Permissão negada (403) ao criar/atualizar índice. Verifique: \n"
                " - Se está usando DefaultAzureCredential, a identidade precisa do papel 'Search Index Data Contributor' no serviço de busca.\n"
                " - Para recriação (delete), pode exigir 'Search Service Contributor'.\n"
                " - Alternativamente, defina AZURE_SEARCH_ADMIN_KEY no ambiente para usar chave do serviço.\n"
                f"Detalhes: {e}"
            )
        raise


# =========================
# Upload
# =========================
def popular_perfis_recursos(fontes: Optional[Union[PathInput, Sequence[PathInput]]] = None) -> bool:
    """Carrega dados das fontes informadas, transforma e envia em lotes ao índice."""

    fontes_paths = _normalizar_fontes(fontes)
    logger.info("Utilizando fontes: %s", ", ".join(str(path) for path in fontes_paths))
    docs_originais = carregar_fontes_perfis(fontes_paths)
    if not docs_originais:
        logger.error("Nenhum documento encontrado nas fontes informadas; abortando upload.")
        return False

    logger.info(f"Analisando {len(docs_originais)} documentos para extrair combinações Perfil–Função...")
    docs_perfis_recursos = transformar_para_perfis_recursos(docs_originais)
    logger.info(f"{len(docs_perfis_recursos)} combinações perfil-recurso criadas.")

    # Adiciona vetores se VETOR=True
    if VETOR:
        logger.info("Gerando vetores para os perfis (text-embedding-3-large)...")
        for i, doc in enumerate(tqdm(docs_perfis_recursos, desc="Gerando embeddings")):
            texto = _criar_texto_para_vetorizar(doc)
            if not texto or texto.strip() == "":
                logger.warning(f"Texto vazio para {doc['recurso_seq_cod']}, usando valor padrão")
                doc["perfilVector"] = []
                continue

            try:
                vetor = embeddings_openai.embed_query(texto)
                doc["perfilVector"] = vetor
                if (i + 1) % 10 == 0:
                    logger.debug(f"Vetor {i + 1} gerado com {len(vetor)} dimensões")
            except Exception as e:
                logger.error(f"Erro ao gerar vetor para {doc['recurso_seq_cod']}: {e}")
                doc["perfilVector"] = []

    sc = SearchClient(
        endpoint=f"https://{ambiente.searchservice}.search.windows.net",
        index_name=INDEX_NAME,
        credential=search_credential,
    )

    lote_size = 25
    total_sucessos = 0
    total_falhas = 0

    for i in range(0, len(docs_perfis_recursos), lote_size):
        lote = docs_perfis_recursos[i : i + lote_size]
        lote_num = i // lote_size + 1
        logger.info(f"Enviando lote {lote_num} com {len(lote)} documentos...")

        # Debug: verifica se o vetor está presente
        if VETOR:
            docs_com_vetor = sum(1 for doc in lote if "perfilVector" in doc and len(doc.get("perfilVector", [])) > 0)
            logger.info(f"Lote {lote_num}: {docs_com_vetor}/{len(lote)} documentos com vetor")

        try:
            results = sc.upload_documents(documents=lote)
            sucessos = sum(1 for r in results if getattr(r, "succeeded", False))
            falhas = len([r for r in results if not getattr(r, "succeeded", False)])
            total_sucessos += sucessos
            total_falhas += falhas
            logger.info(f"Lote {lote_num}: {sucessos}/{len(lote)} sucessos.")
            if falhas:
                for r in results:
                    if not getattr(r, "succeeded", False):
                        logger.error(f"Erro upload: key={getattr(r, 'key', '<sem-chave>')} msg={getattr(r, 'error_message', '')}")
        except Exception as e:
            logger.error(f"Erro no lote {lote_num}: {e}")
            total_falhas += len(lote)

    logger.info(f"TOTAL: {total_sucessos} sucessos, {total_falhas} falhas de {len(docs_perfis_recursos)} documentos.")
    logger.info(f"Índice {INDEX_NAME} contém {len(docs_perfis_recursos)} documentos{'com vetores' if VETOR else ''}.")
    return total_sucessos > 0


# =========================
# Execução completa
# =========================
def executar_sistema_completo_corrigido(
    recriar_indice: bool = True,
    fontes: Optional[Union[PathInput, Sequence[PathInput]]] = None,
):
    """Cria/atualiza índice e repovoa com dados transformados de forma idempotente."""
    tipo_indice = "VETORIAL" if VETOR else "TEXTUAL"
    print(f"=== CRIANDO/ATUALIZANDO ÍNDICE {tipo_indice} E POPULANDO ===")
    print(f"Índice: {INDEX_NAME}")
    criar_schema_perfis_unicos(recriar=recriar_indice)
    sucesso = popular_perfis_recursos(fontes=fontes)

    # Atualiza a data de atualização do agente no Cosmos DB
    cosmos_service.acao_atualiza_cosmos(
        ambiente=ambiente,
        value_cosmos_name=VALUE_COSMOS_NAME,
        data_atualizacao=datetime.datetime.now(brasilia_tz),
    )

    cosmos_service.acao_atualiza_few_shot_learning(
        ambiente=ambiente,
        value_cosmos_name=VALUE_COSMOS_NAME,
        few_shot_learning=FSL_PROMPT_PERFIS,
        instrucoes=INSTRUCOES_PROMPT_PERFIS,
    )

    logger.info(f"[{LOGGER_NAME}] Ação de atualização no Cosmos DB concluída")
    if sucesso:
        print(f"\nSISTEMA OPERACIONAL: índice {tipo_indice} ({INDEX_NAME}) pronto e documentos enviados.")
    else:
        print("\nProblemas ao enviar os documentos. Verifique logs.")


if __name__ == "__main__":
    executar_sistema_completo_corrigido()
