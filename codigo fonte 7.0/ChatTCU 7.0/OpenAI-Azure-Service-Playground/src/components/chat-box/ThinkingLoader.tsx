/* eslint-disable no-irregular-whitespace */
import React, { useEffect, useState } from 'react'
import { v4 as uuidv4 } from 'uuid'

import Box from '@mui/material/Box'

import './ThinkingLoader.scss'

interface ThinkingLoaderProps {
    raciocinio?: string
    isLoading: boolean | undefined
    isAssistant: boolean
}

const ThinkingLoader: React.FC<ThinkingLoaderProps> = ({ raciocinio = '', isLoading, isAssistant }) => {
    const [isExpanded, setIsExpanded] = useState(() => {
        if (isLoading) return true
        return raciocinio.trim() !== ''
    })

    useEffect(() => {
        if (!isLoading && raciocinio.trim() !== '') {
            setIsExpanded(true)
        }
    }, [isLoading, raciocinio])

    const toggleExpand = () => {
        setIsExpanded(prev => !prev)
    }

    const handleKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>) => {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            toggleExpand()
        }
    }

    if (isLoading) {
        const hasRaciocinio = raciocinio.trim()
        if (!hasRaciocinio) {
            return (
                <Box className='thinking-loader'>
                    <Box className='thinking-loader__header'>
                        <span className='thinking-loader__title thinking-loader__title--loading'>Raciocinando</span>
                        <span className='thinking-loader__dots'>
                            <span>.</span>
                            <span>.</span>
                            <span>.</span>
                        </span>
                    </Box>
                </Box>
            )
        }

        return (
            <Box className='thinking-loader'>
                <button
                    type='button'
                    className='thinking-loader__header'
                    onClick={toggleExpand}>
                    <span className='thinking-loader__title thinking-loader__title--loading'>Raciocinando</span>
                    {isExpanded ? (
                        <span className='icon-chevron-up thinking-loader__chevron' />
                    ) : (
                        <span className='icon-chevron-down thinking-loader__chevron' />
                    )}
                </button>
                {isExpanded && (
                    <Box className='thinking-loader__reasoning-track'>
                        <span className='thinking-loader__reasoning-track-icon thinking-loader__reasoning-track-icon--start thinking-loader__reasoning-track-icon--dot' />
                        <Box className='thinking-loader__reasoning'>
                            {raciocinio.split('\n').map(paragrafo => (
                                <p key={uuidv4()}>{paragrafo}</p>
                            ))}
                        </Box>
                        <span className='icon-ok-chek-circle thinking-loader__reasoning-track-icon thinking-loader__reasoning-track-icon--end' />
                    </Box>
                )}
            </Box>
        )
    }

    if (!isLoading && isAssistant && raciocinio.trim()) {
        return (
            <Box className='thinking-loader'>
                <button
                    type='button'
                    className='thinking-loader__header'
                    onClick={toggleExpand}
                    onKeyDown={handleKeyDown}
                    aria-expanded={isExpanded}>
                    <span className='thinking-loader__title thinking-loader__title--expanded'>Raciocínio</span>
                    {isExpanded ? (
                        <span className='icon-chevron-up thinking-loader__chevron' />
                    ) : (
                        <span className='icon-chevron-down thinking-loader__chevron' />
                    )}
                </button>
                {isExpanded && (
                    <Box className='thinking-loader__reasoning-track'>
                        <span className='thinking-loader__reasoning-track-icon thinking-loader__reasoning-track-icon--start thinking-loader__reasoning-track-icon--dot' />
                        <Box className='thinking-loader__reasoning'>
                            {raciocinio.split('\n').map(paragrafo => (
                                <p key={uuidv4()}>{paragrafo}</p>
                            ))}
                        </Box>
                        <span className='icon-ok-chek-circle thinking-loader__reasoning-track-icon thinking-loader__reasoning-track-icon--end' />
                    </Box>
                )}
            </Box>
        )
    }

    return null
}

export default ThinkingLoader
