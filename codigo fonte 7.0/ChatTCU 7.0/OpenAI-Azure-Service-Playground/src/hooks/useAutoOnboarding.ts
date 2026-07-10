import { useCallback, useEffect, useRef } from 'react'
import { useNextStep } from 'nextstepjs'
import { usePreferences } from './usePreferences'

const ONBOARDING_SESSION_KEY = 'onboarding_triggered_this_session'

export const useAutoOnboarding = () => {
    const { preferences, updatePreferences, isLoading } = usePreferences()
    const { startNextStep } = useNextStep()
    const hasTriggeredRef = useRef(false)

    const triggerOnboarding = useCallback(() => {
        startNextStep('welcomeTour')
        updatePreferences({ viu_onboarding: true }).catch(err => {
            console.error('Erro ao marcar onboarding:', err)
        })
    }, [startNextStep, updatePreferences])

    useEffect(() => {
        if (isLoading || !preferences || hasTriggeredRef.current) return

        const alreadyTriggered = sessionStorage.getItem(ONBOARDING_SESSION_KEY)
        if (alreadyTriggered) return

        if (preferences.viu_onboarding !== true) {
            hasTriggeredRef.current = true
            sessionStorage.setItem(ONBOARDING_SESSION_KEY, 'true')
            requestAnimationFrame(() => requestAnimationFrame(triggerOnboarding))
        }
    }, [preferences, isLoading, triggerOnboarding])
}
