import { useContext, useEffect, useState } from 'react'
import { msalInstance } from '../browser-auth'
import { AccountInfo } from '@azure/msal-browser'
import getAccesToken from '../infrastructure/api/access_token'
import { Environment, EnvironmentContext } from '../context/AppContext'

export interface IUserInfo {
    login: string
    name: string
    initialLetters: string
    perfilDev: boolean
    perfilPreview: boolean
    perfilDevOrPreview: boolean
    perfilDashboard: boolean
}

const PERFIL_DEV = 'P400S1'
const PERFIL_PREVIEW = 'P400S3'
const PERFIL_DASHBOARD = 'P400S11'

export function getUserInfoFromTeamsAccessToken(accessToken: string): IUserInfo {
    const parseJwt = (token: string) => {
        try {
            return JSON.parse(window.atob(token.split('.')[1]))
        } catch (error) {
            console.error('Erro ao decodificar o access token:', error)
            throw new Error(`Erro ao decodificar o access token: ${error}`)
        }
    }
    const claims = parseJwt(accessToken)
    const siga_roles = get_siga_roles(claims.siga_roles)
    const login = claims.preferred_username
    const name = claims.name
    const perfilDev = siga_roles.includes(PERFIL_DEV)
    const perfilPreview = siga_roles.includes(PERFIL_PREVIEW)
    const perfilDevOrPreview = siga_roles.includes(PERFIL_DEV) || siga_roles.includes(PERFIL_PREVIEW)
    const perfilDashboard = siga_roles.includes(PERFIL_DASHBOARD)
    const initialLetters = extrairIniciais(name)
    return {
        login,
        name,
        initialLetters,
        perfilDev,
        perfilPreview,
        perfilDevOrPreview,
        perfilDashboard
    }
}

export function getUserInfoFromBrowserAccountInfo(accountInfo?: AccountInfo | null) {
    const accountClaims = accountInfo?.idTokenClaims ?? {}
    const siga_roles = get_siga_roles(accountClaims.siga_roles as string[])
    const login = accountInfo?.username ?? ''
    const name = accountInfo?.name ?? ''
    const perfilDev = siga_roles.includes(PERFIL_DEV)
    const perfilPreview = siga_roles.includes(PERFIL_PREVIEW)
    const perfilDevOrPreview = siga_roles.includes(PERFIL_DEV) || siga_roles.includes(PERFIL_PREVIEW)
    const perfilDashboard = siga_roles.includes(PERFIL_DASHBOARD)
    const initialLetters = extrairIniciais(name ?? '')
    return {
        login,
        name,
        initialLetters,
        perfilDev,
        perfilPreview,
        perfilDevOrPreview,
        perfilDashboard
    }
}

export function get_siga_roles(siga_roles: string[]) {
    if (process.env.REACT_APP_PROFILE === 'local') {
        const roles: string[] = []
        const sigaProfile = process.env.REACT_APP_SIGA_PROFILE ?? ''

        if (sigaProfile.includes('PERFIL_DEV')) {
            roles.push(PERFIL_DEV)
        }
        if (sigaProfile.includes('PERFIL_PREVIEW')) {
            roles.push(PERFIL_PREVIEW)
        }
        if (sigaProfile.includes('PERFIL_DASHBOARD')) {
            roles.push(PERFIL_DASHBOARD)
        }

        if (roles.length === 0 || sigaProfile === 'PERFIL_COMUM') {
            return []
        }

        return roles
    }
    return siga_roles
}

export function extrairIniciais(nome: string) {
    nome = nome.replace(/\s(de|da|dos|das)\s/g, ' ')
    const iniciais = nome.match(/\b(\w)/gi)
    if (iniciais) {
        const iniciaisConcatenados = [iniciais[0], iniciais[iniciais.length - 1]].join('').toUpperCase()
        return iniciaisConcatenados
    }
    return ''
}

export function useUserInfo() {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams ? true : false

    const [userInfo, setUserInfo] = useState<IUserInfo>({
        login: '',
        name: '',
        perfilDev: false,
        perfilPreview: false,
        perfilDevOrPreview: false,
        perfilDashboard: false,
        initialLetters: ''
    })
    useEffect(() => {
        async function getUserInfoFromTeams() {
            try {
                const accessToken = await getAccesToken()
                const userInfo = getUserInfoFromTeamsAccessToken(accessToken)
                setUserInfo(userInfo)
            } catch (error) {
                console.error('Erro ao obter userInfo:', error)
            }
        }
        if (inTeams === true) {
            getUserInfoFromTeams()
        } else if (inTeams === false) {
            const account = msalInstance.getActiveAccount()
            const userInfo = getUserInfoFromBrowserAccountInfo(account)
            setUserInfo(userInfo)
        }
    }, [inTeams])

    return userInfo
}
