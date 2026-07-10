import React from 'react'
import { Box } from '@mui/material'
import { AGENTS } from './Novidades.constants'

const AgentsSection: React.FC = () => (
    <Box className='novidades-page__agents'>
        <Box
            id='agentes'
            className='novidades-page__container'>
            <Box className='novidades-page__section-header'>
                <span className='novidades-page__section-tag'>Automação</span>
                <h2 className='novidades-page__section-title'>Novos agentes especializados</h2>
                <p className='novidades-page__section-description'>
                    Agentes de IA treinados para tarefas jurídicas específicas do TCU
                </p>
            </Box>

            <Box className='novidades-page__agents-showcase'>
                {AGENTS.map(agent => (
                    <Box
                        key={agent.title}
                        className='novidades-page__agent-card animate-on-scroll'>
                        <Box className='novidades-page__agent-visual' />
                        <Box className='novidades-page__agent-content'>
                            <h3>
                                {agent.title}
                                {agent.titleSuffix && <em>{agent.titleSuffix}</em>}
                            </h3>
                            <p>{agent.description}</p>
                            <ul className='novidades-page__agent-features'>
                                {agent.features.map(feature => (
                                    <li key={`${agent.title}-${feature}`}>
                                        <span className='icon-check novidades-page__feature-check-icon' />
                                        {feature}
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

export default AgentsSection
