import asyncio
import json
import logging
import traceback
from typing import AsyncGenerator, Dict

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from opentelemetry import trace

from src.conf.env import get_configs
from src.core.model_factory import ModelFactory
from src.infrastructure.env import FUNCTION_SCHEMA_PARTICIPANTS, MODELO_PADRAO, MODELOS
from src.infrastructure.roles import DESENVOLVEDOR
from src.infrastructure.security_tokens import DecodedToken
from src.service.prompt_generator import PromptGenerator
from src.util.gabi_util import create_chat_messages, create_chat_messages_social_media

configs = get_configs()

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

MODELO_LLM = MODELOS[MODELO_PADRAO]


@tracer.start_as_current_span("participants_list_to_string")
async def participants_list_to_string(participants) -> str:
    participants_str = ""

    for participant in participants:
        participants_str += (
            f"Nome: {participant['name']}, Cargo/Função: {participant['position']}\n"
        )

    return participants_str


@tracer.start_as_current_span("extract_participants")
async def extract_participants(
    transcription_text: str,
    token: DecodedToken,
    # prompt_generator: PromptGenerator,
) -> str:
    logger.info("Ferramenta de extração de participantes iniciada")

    # Initialize the PromptGenerator with the correct tipo_conteudo
    generator = PromptGenerator("reuniao")

    # Get the prompt for "reuniao"
    prompts_and_functions = generator.get_prompts_and_functions()
    prompt = prompts_and_functions[0][
        "prompt"
    ]  # Assuming we take the first prompt for simplicity

    # Concatenate the prompt with the transcription text
    texto = prompt + transcription_text + "'"

    # Prepare the message
    message = await create_chat_messages(texto)

    # Enviar o texto para o modelo de extração de participantes
    try:
        logger.info("Enviando o texto para o modelo de extração de participantes...")

        llm = ModelFactory.get_generic_azure_openai_model(
            token=token,
            model=MODELOS[MODELO_PADRAO],
            api_base=configs.APIM_OPENAI_API_BASE,
            api_key=configs.APIM_OPENAI_API_KEY.get_secret_value(),
        )

        response = await llm.chat.completions.create(
            model=MODELO_LLM["deployment_name"],
            messages=message,
            functions=[FUNCTION_SCHEMA_PARTICIPANTS],
            function_call={"name": "extract_meeting_participants"},
            extra_headers={
                "usuario": token.login,
                "desenvol": str(DESENVOLVEDOR in token.roles),
            },
        )

        # Acessar a chamada da função
        function_call = response.choices[0].message.function_call
        function_arguments = json.loads(function_call.arguments)

        logger.info("Functions Arguments:")
        logger.info(function_arguments)

        participants = function_arguments["participants"]

        lista_participantes = await participants_list_to_string(participants)

        return "#### Participantes\n" + lista_participantes

    except Exception as e:
        traceback.print_exc()
        logger.error(f"Erro ao extrair participantes: {e}")
        return f"Erro ao extrair participantes: {e}"
    finally:
        # Liberar o controle do evento loop temporariamente
        await asyncio.sleep(0)


class SummarizeHandler:

    @tracer.start_as_current_span("__process_prompt")
    async def __process_prompt(
        self,
        prompt,
        function_name,
        message,
        token,
        cascade,
        previous_response,
    ):
        try:
            message = await create_chat_messages_social_media(message)

            if function_name and function_name in globals():
                logger.info(
                    f"Chamando a função: {function_name} com o prompt correspondente"
                )
                # Call the corresponding function if it exists
                function_response = await globals()[function_name](
                    previous_response, token
                )
                message_content = function_response
            else:
                logger.info("Enviando o texto para o modelo de sumarização")
                llm = ModelFactory.get_model(
                    api_key=configs.APIM_OPENAI_API_KEY.get_secret_value(),
                    api_base=configs.APIM_OPENAI_API_BASE,
                    api_type=configs.OPENAI_API_TYPE,
                    token=token,
                    model=MODELO_LLM,
                    max_tokens_out=4096,
                    temperature=0.7,
                    top_p=0.9,
                    verbose=False,
                )

                # Convertendo a lista de dicionários para uma lista de tuplas
                messages_tuples = [(msg["role"], msg["content"]) for msg in message]

                prompt = ChatPromptTemplate.from_messages(messages_tuples)
                chain = prompt | llm | StrOutputParser()

                # Certifique-se de que esta operação é assíncrona
                message_content = await chain.ainvoke({})

                logger.info(message_content)

            logger.info("Sumarização concluída com sucesso!")

            return message_content

        except Exception as e:
            traceback.print_exc()
            logger.info(f"Erro ao sumarizar com o prompt {prompt}: {e}")
            return f"Erro ao sumarizar com o prompt {prompt}: {e}"
        finally:
            await asyncio.sleep(0)

    @tracer.start_as_current_span("__gabi_summ")
    async def __gabi_summ(
        self,
        transcription_text: str,
        token: DecodedToken,
        tipo_conteudo: str = "",
    ) -> str:
        logger.info("Ferramenta de sumarização iniciada")

        # Defina o prompt com base na análise
        logger.info("Definindo o prompt com base na análise...")

        generator = PromptGenerator(tipo_conteudo)

        # Get the prompts and functions based on the type of media
        prompts_and_functions: AsyncGenerator[Dict[str, str], None] = (
            generator.get_async_generator_prompts_and_functions()
        )

        logger.info("Iniciando a sumarização...")

        # Initialize a list to collect all responses
        all_summaries = []
        previous_response = transcription_text

        numero_prompt = 1

        # Loop through each prompt and function
        async for pf in prompts_and_functions:
            cascade = pf.get("cascade", False)

            # Concatenate the prompt with the appropriate text
            if cascade:
                texto = pf["prompt"] + previous_response + "'"
            else:
                texto = pf["prompt"] + transcription_text + "'"

            logger.info(
                f"Processando o prompt {numero_prompt} de {generator.get_size_of()}..."
            )

            summary = await self.__process_prompt(
                pf["prompt"],
                pf["function"],
                texto,
                token,
                cascade,
                previous_response,
            )

            all_summaries.append(summary)

            numero_prompt += 1

        # Combine all summaries into a single response or handle them as needed
        combined_summary = "\n\n".join(all_summaries)
        return combined_summary

    async def summarize_transcription(
        self, total_transcript: str, token, tipo_conteudo: str
    ):
        # Tentar resumir o conteúdo das transcrição gerada
        logger.info("Tentando resumir o conteúdo das transcrições")

        summary = await self.__gabi_summ(total_transcript, token, tipo_conteudo)

        return summary
