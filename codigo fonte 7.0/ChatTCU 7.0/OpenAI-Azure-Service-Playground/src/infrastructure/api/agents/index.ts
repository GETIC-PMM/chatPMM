import { Environments } from '../../environments/Environments'
import { ICommandRequest } from '../../../shared/interfaces/AgentPageInterfaces'
import { createAxiosInstance } from '../http'

export const listBasesConhecimentos = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlListBasesConhecimentos}`)
    )
    return data
}

export const listCategorias = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlStore}/categorias`))
    return data
}

export const listTotaisAgentesPorTipo = async () => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlStore}/agentes/totais`)
    )
    return data
}

export const inserirAgente = async (agente: any) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(Environments.urlStore + '/agente', agente)
    )
    return data
}

export const deleteAgente = async (id_agente: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.delete(`${Environments.urlStore}/agente/${id_agente}`)
    )
    return data
}

export const findAgenteById = async (id_agente: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlStore}/agente/${id_agente}`)
    )
    return data
}

export const updateAgente = async (agente: any) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.put(`${Environments.urlStore}/agente/${agente.id}`, {
            id: agente.id,
            label: agente.label,
            autor: agente.autor,
            descricao: agente.descricao,
            instrucoes: agente.instrucoes,
            selected: false,
            icon: agente.icon,
            categoria: { nome: agente.categoria.nome },
            quebra_gelo: agente.quebra_gelo,
            data_criacao: null
        })
    )
    return data
}

export const listAgentesPaginado = async (params: any) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlStore}/agentes`, { params })
    )
    return data
}

export const sendCommandComponentConfig = async (commandDTO: ICommandRequest) => {
    try {
        const axiosInstance = await createAxiosInstance()
        const { data } = await axiosInstance.post(`${Environments.urlCommandComponentConfig}`, commandDTO)
        return data
    } catch (error) {
        console.error('Erro ao enviar o commando component config:', error)
        throw error
    }
}

export const buscarImagemB64Agp = async (imagemHashId: string): Promise<string> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlBuscarImagemB64Agp}/${imagemHashId}`)
    )
    return data.image_base64
}

export const fetchImagemCarrosselTamanhoReal = async (imagemHashId: string): Promise<string> => {
    if (!imagemHashId || imagemHashId.trim() === '') throw new Error('Imagem hash_id passado é inválido')
    return await buscarImagemB64Agp(imagemHashId)
}
