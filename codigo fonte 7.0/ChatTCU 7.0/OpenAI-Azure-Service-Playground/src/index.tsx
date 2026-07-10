import React, { useEffect, useState } from 'react'
import ReactDOM from 'react-dom/client'
import './index.scss'
import App from './App'
import reportWebVitals from './reportWebVitals'
import './print.scss'
import { MsalProvider } from '@azure/msal-react'
import { msalInstance } from './browser-auth'
import { AlertProvider } from './context/AlertContext'
import { Environment, EnvironmentContext } from './context/AppContext'
import { app } from '@microsoft/teams-js'

function AppBoundary() {
    const [env, setEnv] = useState(Environment.Undefined)

    useEffect(() => {
        async function setEnvironmentState() {
            try {
                await app.initialize()
                const context = await app.getContext()
                const environment = context ? Environment.Teams : Environment.Browser
                setEnv(environment)
            } catch (error) {
                setEnv(Environment.Browser)
            }
        }
        setEnvironmentState()
    }, [env])

    if (env === Environment.Browser) {
        return (
            <EnvironmentContext.Provider value={env}>
                <MsalProvider instance={msalInstance}>
                    <App />
                </MsalProvider>
            </EnvironmentContext.Provider>
        )
    } else if (env === Environment.Teams) {
        return (
            <EnvironmentContext.Provider value={env}>
                <App />
            </EnvironmentContext.Provider>
        )
    }
    return <div>carregando...</div>
}

const root = ReactDOM.createRoot(document.getElementById('root') as HTMLElement)
root.render(
    <React.StrictMode>
        <div className='teste'>
            <AlertProvider>
                <AppBoundary />
            </AlertProvider>
        </div>
    </React.StrictMode>
)
reportWebVitals()
