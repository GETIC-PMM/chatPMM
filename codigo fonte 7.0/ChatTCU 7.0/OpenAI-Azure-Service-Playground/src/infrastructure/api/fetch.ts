import { Environments } from '../environments/Environments'
import { IMessageHistory } from '../utils/types'
import getAccesToken from './access_token'

export const createFetchRequest = async (body: object, endpoint: string, signal: AbortSignal): Promise<Response> => {
    const accessToken = await getAccesToken()
    const fetchConfig: RequestInit = {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${accessToken}`,
            'X-Client-App': 'chat-tcu-playground'
        },
        body: JSON.stringify(body),
        signal: signal
    }
    return fetch(`${process.env.REACT_APP_BACK_ENDPOINT}${endpoint}`, fetchConfig)
}

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export const sendMsgToStream = async (prompt: IMessageHistory, signal: AbortSignal) => {
    const env = prompt.chat_id !== '' ? `${Environments.urlChat}/${prompt.chat_id}` : `${Environments.urlChat}/`
    return createFetchRequest(
        {
            // Regra adicionada por limitação do Deepseek quanto ao Seletor automático e stream
            stream: true,
            prompt_usuario: prompt.conteudo,
            imagens: prompt.imagens,
            arquivos_selecionados: prompt.arquivos_selecionados,
            arquivos_selecionados_prontos: prompt.arquivos_selecionados_prontos,
            tool_selecionada: prompt.tool_selecionada,
            parametro_modelo_llm: prompt.parametro_modelo_llm,
            correlacao_chamada_id: prompt.correlacao_chamada_id,
            prompt_sistema: prompt.prompt_sistema,
            temperature: prompt.temperature,
            top_documento: prompt.top_documento,
            busca_web: prompt.usar_busca_web,
            raciocinio: prompt.usar_raciocinio
        },
        env,
        signal
    )
}

export const sendMsgToStreamV2 = async (prompt: IMessageHistory, signal: AbortSignal) => {
    let env = `${Environments.urlChatV2}/`

    if (prompt.chat_id !== '') {
        env = `${Environments.urlChatV2}/${prompt.chat_id}`

        if (prompt.codigo) {
            env += `/regerar/${prompt.codigo}`
        }
    }

    //const env = prompt.chat_id !== '' ? `${Environments.urlChatV2}/${prompt.chat_id}` : `${Environments.urlChatV2}/`
    return createFetchRequest(
        {
            // Regra adicionada por limitação do Deepseek quanto ao Seletor automático e stream
            stream: true,
            prompt_usuario: prompt.conteudo,
            prompt_sistema: prompt.prompt_sistema,
            arquivos_selecionados: prompt.arquivos_selecionados,
            arquivos_selecionados_prontos: prompt.arquivos_selecionados_prontos,
            base_conhecimento_selecionada: prompt.tool_selecionada,
            temperatura: prompt.temperature,
            quantidade_trechos_contexto: prompt.top_documento,
            llm: prompt.parametro_modelo_llm,
            correlacao_chamada_id: prompt.correlacao_chamada_id,
            imagens: prompt.imagens,
            incluir_steps: true,
            busca_web: prompt.usar_busca_web ?? true,
            raciocinio: prompt.usar_raciocinio ?? true
        },
        env,
        signal
    )
}
