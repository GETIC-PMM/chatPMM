import { msalInstance } from '../../browser-auth'
import * as microsoftTeams from '@microsoft/teams-js'

async function getTokenFromTeams() {
    try {
        return await microsoftTeams.authentication.getAuthToken()
    } catch (error) {
        throw new Error(`Erro ao adquirir token do Teams: ${error}`)
    }
}

export async function inTeamsFn() {
    try {
        await microsoftTeams.app.initialize()
        const context = await microsoftTeams.app.getContext()
        if (context) {
            return true
        }
        return false
    } catch {
        return false
    }
}

export default async function getAccesToken(inTeams = inTeamsFn) {
    if (await inTeams()) {
        return await getTokenFromTeams()
    }
    const account = msalInstance.getActiveAccount()
    if (!account) {
        throw Error('Nenhuma conta ativa!')
    }
    const response = await msalInstance.acquireTokenSilent({
        scopes: process.env.REACT_APP_BROWSER_OAUTH_SCOPES?.split(', ') || [''],
        account: account
    })
    return response.accessToken
}
