/// <reference types="vite/client" />

interface ImportMetaEnv {
    readonly VITE_APP_TITLE: string
    readonly REACT_APP_START_LOGIN_PAGE_URL: string
    readonly REACT_APP_CLIENT_ID: string
    readonly REACT_APP_FUNC_ENDPOINT: string
    readonly REACT_APP_FUNC_NAME: string
    readonly REACT_APP_PROFILE: string
    readonly REACT_APP_SIGA_PROFILE: string
    readonly REACT_APP_BACK_ENDPOINT: string
    readonly REACT_APP_OAUTH_AUTHORITY: string
    readonly REACT_APP_BROWSER_CLIENT_ID: string
    readonly REACT_APP_BROWSER_OAUTH_SCOPES: string
}

interface ImportMeta {
    readonly env: ImportMetaEnv
}

// Make process.env available in TypeScript
interface Process {
    env: {
        REACT_APP_START_LOGIN_PAGE_URL: string
        REACT_APP_CLIENT_ID: string
        REACT_APP_FUNC_ENDPOINT: string
        REACT_APP_FUNC_NAME: string
        REACT_APP_PROFILE: string
        REACT_APP_SIGA_PROFILE: string
        REACT_APP_BACK_ENDPOINT: string
        REACT_APP_OAUTH_AUTHORITY: string
        REACT_APP_BROWSER_CLIENT_ID: string
        REACT_APP_BROWSER_OAUTH_SCOPES: string
        [key: string]: string | undefined
    }
}

declare const process: Process
