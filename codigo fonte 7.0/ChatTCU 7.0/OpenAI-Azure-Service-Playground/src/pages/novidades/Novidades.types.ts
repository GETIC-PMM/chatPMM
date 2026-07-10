import React from 'react'

export interface NavItem {
    section: string
    title: string
    icon: string
}

export interface HeroStat {
    value: string
    label: string
}

export interface FeatureCard {
    icon: string
    muiIcon?: string
    iconComponent?: React.ReactNode
    variant: 'purple' | 'blue' | 'green'
    title: string
    description: string
}

export interface AgentCard {
    avatarVariant: 'purple' | 'blue' | 'green'
    icon: string
    title: string
    titleSuffix?: string
    description: string
    features: string[]
}

export interface VersionBlock {
    version: string
    date: string
    title: string
    highlights: string[]
}
