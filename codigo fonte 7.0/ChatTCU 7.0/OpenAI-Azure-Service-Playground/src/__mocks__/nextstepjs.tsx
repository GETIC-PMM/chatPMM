// Mock do nextstepjs para testes
// Arquivo: src/__mocks__/nextstepjs.tsx

import React from 'react'

export const NextStepProvider = ({ children }: { children: React.ReactNode }) => {
    return <>{children}</>
}

export const NextStepReact = ({ children }: { children: React.ReactNode }) => {
    return <>{children}</>
}

export const useNextStep = () => ({
    startNextStep: jest.fn(),
    closeNextStep: jest.fn(),
    currentTour: null,
    currentStep: 0,
    setCurrentStep: jest.fn(),
    isNextStepVisible: false,
    nextStep: jest.fn(),
    prevStep: jest.fn(),
    skipTour: jest.fn()
})

export const useReactRouterAdapter = () => jest.fn()

export default {
    NextStepProvider,
    NextStepReact,
    useNextStep,
    useReactRouterAdapter
}
