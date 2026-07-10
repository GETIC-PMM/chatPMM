import React from 'react'
import { Box } from '@mui/material'
import { HERO_STATS } from './Novidades.constants'

const HeroSection: React.FC = () => (
    <Box className='novidades-page__hero'>
        <Box className='novidades-page__hero-background'>
            <Box className='novidades-page__hero-gradient' />
            <Box className='novidades-page__hero-grid' />
        </Box>
        <Box className='novidades-page__container'>
            <Box className='novidades-page__hero-content'>
                <Box className='novidades-page__hero-badge'>Versão 7.0 - Lançamento em 09/04/2026</Box>
                <h1 className='novidades-page__hero-title'>
                    Novidades do <span className='novidades-page__gradient-text'>ChatTCU</span>
                </h1>
                <p className='novidades-page__hero-description'>
                    Veja as atualizações e evoluções recentes da plataforma.
                </p>
                <Box className='novidades-page__hero-stats'>
                    {HERO_STATS.map(stat => (
                        <Box
                            key={stat.label}
                            className='novidades-page__stat-item'>
                            <Box className='novidades-page__stat-number'>{stat.value}</Box>
                            <Box className='novidades-page__stat-label'>{stat.label}</Box>
                        </Box>
                    ))}
                </Box>
            </Box>
        </Box>
    </Box>
)

export default HeroSection
