import React from 'react'
import { Box } from '@mui/material'
import { VERSION_HISTORY } from './Novidades.constants'

const VersionSection: React.FC = () => (
    <Box className='novidades-page__version'>
        <Box
            id='historico'
            className='novidades-page__container'>
            <Box className='novidades-page__section-header'>
                <span className='novidades-page__section-tag'>Histórico</span>
                <h2 className='novidades-page__section-title'>Evolução do ChatTCU</h2>
            </Box>

            <Box className='novidades-page__version-timeline'>
                {VERSION_HISTORY.map(version => (
                    <Box
                        key={version.version}
                        className='novidades-page__version-block animate-on-scroll'>
                        <Box className='novidades-page__version-label'>
                            <Box className='novidades-page__version-number'>{version.version}</Box>
                            <Box className='novidades-page__version-date'>{version.date}</Box>
                        </Box>
                        <Box className='novidades-page__version-content'>
                            <h3>{version.title}</h3>
                            <ul className='novidades-page__version-highlights'>
                                {version.highlights.map(highlight => (
                                    <li key={`${version.version}-${highlight}`}>
                                        <span className='icon-check novidades-page__version-check-icon' />
                                        <span>{highlight}</span>
                                    </li>
                                ))}
                            </ul>
                        </Box>
                    </Box>
                ))}
            </Box>
        </Box>
    </Box>
)

export default VersionSection
