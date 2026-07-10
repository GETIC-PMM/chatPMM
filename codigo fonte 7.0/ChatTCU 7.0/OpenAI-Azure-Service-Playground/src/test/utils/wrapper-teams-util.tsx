import React from 'react'
import { EnvironmentContext, Environment } from '../../context/AppContext'

export const withEnvironment =
    (inTeams = false) =>
    ({ children }: { children: React.ReactNode }) =>
        (
            <EnvironmentContext.Provider value={inTeams ? Environment.Teams : Environment.Browser}>
                {children}
            </EnvironmentContext.Provider>
        )
