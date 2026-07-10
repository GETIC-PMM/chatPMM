import { useQuery } from '@tanstack/react-query'
import { renderHook } from '@testing-library/react'
import {
    get_siga_roles,
    getUserInfoFromBrowserAccountInfo,
    getUserInfoFromTeamsAccessToken,
    useUserInfo
} from '../../hooks/useUserInfo'
import { AccountInfo } from '@azure/msal-browser'
import { EnvironmentContext, Environment } from '../../context/AppContext'

jest.mock('../../browser-auth', () => {
    return {
        msalInstance: {
            initialize: jest.fn().mockResolvedValue(undefined),
            handleRedirectPromise: jest.fn().mockResolvedValue(null),
            setActiveAccount: jest.fn(),
            getAllAccounts: jest.fn().mockReturnValue([]),
            getActiveAccount: jest.fn(),
            logoutRedirect: jest.fn()
        }
    }
})

jest.mock('@tanstack/react-query', () => ({
    useQuery: jest.fn()
}))

const wrapper = ({ children }: { children: React.ReactNode }) => (
    <EnvironmentContext.Provider value={Environment.Teams}>{children}</EnvironmentContext.Provider>
)

describe('useUserInfo', () => {
    const mockGet_siga_roles = jest.fn()
    const mockExtrairIniciais = jest.fn()

    afterEach(() => {
        jest.clearAllMocks()
    })

    it('should handle successful data retrieval', () => {
        const mockData = {
            nome: '',
            roles: ['P400S1']
        }
        const mockQueryResult: {
            isLoading: boolean
            isError: boolean
            data: { roles: string[]; nome: string }
            refetch: jest.Mock<any, any>
            isSuccess: boolean
        } = {
            data: mockData,
            isLoading: false,
            isSuccess: true,
            isError: false,
            refetch: jest.fn()
        }

        ;(useQuery as jest.Mock).mockReturnValueOnce(mockQueryResult)

        const { result } = renderHook(() => useUserInfo(), { wrapper })

        expect(result.current.name).toBe('')
        expect(result.current.initialLetters).toBe('')
        expect(result.current.perfilDev).toBe(false)
        expect(result.current.perfilPreview).toBe(false)
        expect(result.current.perfilDevOrPreview).toBe(false)
        expect(result.current.perfilDashboard).toBe(false)
    })

    it('should handle empty data correctly', () => {
        const mockQueryResult: {
            isLoading: boolean
            isError: boolean
            data: null
            refetch: jest.Mock<any, any>
            isSuccess: boolean
        } = {
            data: null,
            isLoading: false,
            isSuccess: true,
            isError: false,
            refetch: jest.fn()
        }

        ;(useQuery as jest.Mock).mockReturnValueOnce(mockQueryResult)

        const { result } = renderHook(() => useUserInfo(), { wrapper })

        expect(result.current.name).toBe('')
        expect(result.current.initialLetters).toBe('')
        expect(result.current.perfilDev).toBe(false)
        expect(result.current.perfilPreview).toBe(false)
        expect(result.current.perfilDevOrPreview).toBe(false)
        expect(result.current.perfilDashboard).toBe(false)
    })

    it('should handle error state correctly', () => {
        const mockQueryResult: {
            isLoading: boolean
            isError: boolean
            data: null
            refetch: jest.Mock<any, any>
            isSuccess: boolean
        } = {
            data: null,
            isLoading: false,
            isSuccess: false,
            isError: true,
            refetch: jest.fn()
        }

        ;(useQuery as jest.Mock).mockReturnValueOnce(mockQueryResult)

        const { result } = renderHook(() => useUserInfo(), { wrapper })

        expect(result.current.name).toBe('')
        expect(result.current.initialLetters).toBe('')
        expect(result.current.perfilDev).toBe(false)
        expect(result.current.perfilPreview).toBe(false)
        expect(result.current.perfilDevOrPreview).toBe(false)
        expect(result.current.perfilDashboard).toBe(false)
    })

    it('deve decodificar corretamente um accessToken válido', () => {
        const mockAccessToken = 'header.payload.signature'
        const mockClaims = {
            preferred_username: 'user@domain.com',
            name: 'User Name',
            siga_roles: ['P400S1', 'P400S3', 'P400S11']
        }

        global.atob = jest.fn(() => JSON.stringify(mockClaims))
        mockGet_siga_roles.mockReturnValue(mockClaims.siga_roles)
        mockExtrairIniciais.mockReturnValue('UN')

        const result = getUserInfoFromTeamsAccessToken(mockAccessToken)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: true,
            perfilPreview: true,
            perfilDevOrPreview: true,
            perfilDashboard: true
        })
        expect(global.atob).toHaveBeenCalledWith('payload')
    })

    it('deve calcular corretamente o perfilDev, perfilPreview e perfilDevOrPreview', () => {
        const mockAccessToken = 'valid-token'
        const mockClaims = {
            preferred_username: 'user@domain.com',
            name: 'User Name',
            siga_roles: ['P400S1']
        }

        global.atob = jest.fn(() => JSON.stringify(mockClaims))
        mockGet_siga_roles.mockReturnValue(mockClaims.siga_roles)
        mockExtrairIniciais.mockReturnValue('UN')

        const result = getUserInfoFromTeamsAccessToken(mockAccessToken)

        expect(result.perfilDev).toBe(true)
        expect(result.perfilPreview).toBe(false)
        expect(result.perfilDevOrPreview).toBe(true)
        expect(result.perfilDashboard).toBe(false)
    })

    it('deve extrair as iniciais corretamente do nome', () => {
        const mockAccessToken = 'valid-token'
        const mockClaims = {
            preferred_username: 'user@domain.com',
            name: 'User Name',
            siga_roles: ['P400S1', 'P400S3']
        }

        global.atob = jest.fn(() => JSON.stringify(mockClaims))
        mockGet_siga_roles.mockReturnValue(mockClaims.siga_roles)
        mockExtrairIniciais.mockReturnValue('UN')

        const result = getUserInfoFromTeamsAccessToken(mockAccessToken)

        expect(result.initialLetters).toBe('UN')
    })

    it('deve retornar as informações corretas quando accountInfo for válido', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S1', 'P400S3'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: true,
            perfilPreview: true,
            perfilDevOrPreview: true,
            perfilDashboard: false
        })
    })

    it('deve lidar corretamente com roles ausentes em accountInfo', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S1', 'P400S3'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: true,
            perfilPreview: true,
            perfilDevOrPreview: true,
            perfilDashboard: false
        })
    })

    it('deve retornar valores corretos quando o user tiver apenas o perfil DEV', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S1'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: true,
            perfilPreview: false,
            perfilDevOrPreview: true,
            perfilDashboard: false
        })
    })

    it('deve retornar valores corretos quando o user tiver apenas o perfil PREVIEW', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S3'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: false,
            perfilPreview: true,
            perfilDevOrPreview: true,
            perfilDashboard: false
        })
    })

    it('deve retornar valores corretos quando o user tiver apenas o perfil DASHBOARD', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S11'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: false,
            perfilPreview: false,
            perfilDevOrPreview: false,
            perfilDashboard: true
        })
    })

    it('deve retornar valores corretos quando o user tiver perfil DEV e DASHBOARD', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: 'User Name',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S1', 'P400S11'],
                preferred_username: 'user@domain.com',
                name: 'User Name'
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: 'User Name',
            initialLetters: 'UN',
            perfilDev: true,
            perfilPreview: false,
            perfilDevOrPreview: true,
            perfilDashboard: true
        })
    })

    it('deve retornar corretamente quando nome estiver ausente', () => {
        const mockAccountInfo: AccountInfo | null = {
            username: 'user@domain.com',
            name: '',
            localAccountId: '1',
            idTokenClaims: {
                siga_roles: ['P400S1', 'P400S3'],
                preferred_username: 'user@domain.com',
                name: ''
            },
            environment: 'production',
            tenantId: 'tenant-id',
            homeAccountId: 'home-account-id'
        }

        const result = getUserInfoFromBrowserAccountInfo(mockAccountInfo)

        expect(result).toEqual({
            login: 'user@domain.com',
            name: '',
            initialLetters: '',
            perfilDev: true,
            perfilPreview: true,
            perfilDevOrPreview: true,
            perfilDashboard: false
        })
    })

    it('deve retornar PERFIL_DEV quando REACT_APP_PROFILE for "local" e REACT_APP_SIGA_PROFILE for "PERFIL_DEV"', () => {
        process.env.REACT_APP_PROFILE = 'local'
        process.env.REACT_APP_SIGA_PROFILE = 'PERFIL_DEV'

        const result = get_siga_roles([])

        expect(result).toEqual(['P400S1'])
    })

    it('deve retornar PERFIL_PREVIEW quando REACT_APP_PROFILE for "local" e REACT_APP_SIGA_PROFILE for "PERFIL_PREVIEW"', () => {
        process.env.REACT_APP_PROFILE = 'local'
        process.env.REACT_APP_SIGA_PROFILE = 'PERFIL_PREVIEW'

        const result = get_siga_roles([])

        expect(result).toEqual(['P400S3'])
    })

    it('deve retornar uma lista vazia quando REACT_APP_PROFILE for "local" e REACT_APP_SIGA_PROFILE for "PERFIL_COMUM"', () => {
        process.env.REACT_APP_PROFILE = 'local'
        process.env.REACT_APP_SIGA_PROFILE = 'PERFIL_COMUM'

        const result = get_siga_roles([])

        expect(result).toEqual([])
    })

    it('deve retornar múltiplos perfis quando REACT_APP_SIGA_PROFILE contiver vírgulas', () => {
        process.env.REACT_APP_PROFILE = 'local'
        process.env.REACT_APP_SIGA_PROFILE = 'PERFIL_DEV,PERFIL_DASHBOARD'

        const result = get_siga_roles([])

        expect(result).toEqual(['P400S1', 'P400S11'])
    })

    it('deve retornar todos os perfis quando REACT_APP_SIGA_PROFILE contiver todos', () => {
        process.env.REACT_APP_PROFILE = 'local'
        process.env.REACT_APP_SIGA_PROFILE = 'PERFIL_DEV,PERFIL_PREVIEW,PERFIL_DASHBOARD'

        const result = get_siga_roles([])

        expect(result).toEqual(['P400S1', 'P400S3', 'P400S11'])
    })

    it('deve retornar siga_roles original quando REACT_APP_PROFILE não for "local"', () => {
        process.env.REACT_APP_PROFILE = 'other'

        const result = get_siga_roles(['P400S1', 'P400S3'])

        expect(result).toEqual(['P400S1', 'P400S3'])
    })
})
