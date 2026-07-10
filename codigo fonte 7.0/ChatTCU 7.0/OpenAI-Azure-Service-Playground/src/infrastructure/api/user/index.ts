import { Environments } from '../../environments/Environments'
import { PreferencesUpdate, UserPreferences } from '../../utils/types'
import { createAxiosInstance } from '../http'

export const recuperarInformacoesUsuario = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(Environments.urlUserInfo))
    return data
}

export const linkLogin = async (origin: string, pathname: string) => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(Environments.urlLinkLogin, {
            params: { origin, pathname, context: false }
        })
    )
    return data
}

export const checkHealth = async () => {
    const { data } = await createAxiosInstance().then(instance => instance.get(Environments.urlCheckHealth))
    return data
}

export const getUserTheme = async (): Promise<{ theme: string; user_id: string }> => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlListThemeUser}`))
    return data
}

export const saveUserTheme = async (theme: string): Promise<{ theme: string; user_id: string }> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlListThemeUser}`, { theme })
    )
    return data
}

export const getUserPreferences = async (): Promise<UserPreferences> => {
    const { data } = await createAxiosInstance().then(instance => instance.get(`${Environments.urlUserPreferences}`))
    return data
}

export const updateUserPreferences = async (updates: PreferencesUpdate): Promise<UserPreferences> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.post(`${Environments.urlUserPreferences}`, updates)
    )
    return data
}

export const buscarAvatar = async (): Promise<string> => {
    const { data } = await createAxiosInstance().then(instance =>
        instance.get(`${Environments.urlBuscarImagens}/avatar`)
    )
    return data.imagem_base64
}
