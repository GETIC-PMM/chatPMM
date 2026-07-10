import { createContext } from 'react'

export enum Environment {
    Undefined,
    Browser,
    Teams
}

export const EnvironmentContext = createContext(Environment.Undefined)
