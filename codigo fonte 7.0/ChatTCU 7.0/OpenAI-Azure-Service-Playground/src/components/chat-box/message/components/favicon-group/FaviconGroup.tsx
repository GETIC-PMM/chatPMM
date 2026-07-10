import React from 'react'

import { Tooltip } from '@mui/material'

import './FaviconGroup.scss'

type Props = {
    links: string[] | undefined
    max?: number
    onClick?: () => void
}

function normalizeUrl(url: string): string {
    let normalized = url.trim()
    if (!/^https?:\/\//i.test(normalized)) {
        normalized = `https://${normalized}`
    }
    return normalized
}

function getDomain(url: string): string {
    try {
        const { hostname } = new URL(normalizeUrl(url))
        return hostname.replace(/^www\./i, '')
    } catch {
        return ''
    }
}

function uniqueByDomain(links: string[]): string[] {
    const seen = new Set<string>()
    return links.filter(link => {
        const domain = getDomain(link)
        if (!domain || seen.has(domain)) return false
        seen.add(domain)
        return true
    })
}

export default function FaviconGroup({ links, max = 3, onClick }: Readonly<Props>) {
    const uniqueLinks = uniqueByDomain(links ?? [])
    const visibleLinks = uniqueLinks.slice(0, max)
    const extra = uniqueLinks.length - max

    return (
        // eslint-disable-next-line jsx-a11y/click-events-have-key-events,jsx-a11y/no-static-element-interactions
        <div
            className='favicon-group'
            onClick={onClick}>
            {visibleLinks.map((link, index) => {
                const domain = getDomain(link)
                return (
                    <Tooltip
                        key={domain}
                        title={domain}>
                        <img
                            className='favicon-group__img'
                            src={`https://www.google.com/s2/favicons?domain=${domain}&sz=64`}
                            alt={domain}
                            style={{ marginLeft: index === 0 ? 0 : -8, zIndex: max - index }}
                        />
                    </Tooltip>
                )
            })}

            {extra > 0 && <div className='favicon-group__badge'>+{extra}</div>}
        </div>
    )
}
