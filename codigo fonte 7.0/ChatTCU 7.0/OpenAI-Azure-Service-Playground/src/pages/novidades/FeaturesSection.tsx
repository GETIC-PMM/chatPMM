import React from 'react'
import { Box } from '@mui/material'
import AutoAwesomeTwoToneIcon from '@mui/icons-material/AutoAwesomeTwoTone'
import { FEATURES } from './Novidades.constants'

const MUI_ICONS: Record<string, React.ReactElement> = {
    AutoAwesomeTwoTone: <AutoAwesomeTwoToneIcon />
}

const FeaturesSection: React.FC = () => (
    <Box className='novidades-page__features'>
        <Box
            id='recursos'
            className='novidades-page__container'>
            <Box className='novidades-page__section-header'>
                <span className='novidades-page__section-tag'>Recursos</span>
                <h2 className='novidades-page__section-title'>Novos recursos e funcionalidades</h2>
                <p className='novidades-page__section-description'>Conheça as novidades que chegam com a nova versão</p>
            </Box>

            <Box className='novidades-page__features-grid'>
                {FEATURES.map(feature => (
                    <Box
                        key={feature.title}
                        className='novidades-page__feature-card animate-on-scroll'>
                        <Box
                            className={`novidades-page__feature-icon novidades-page__feature-icon--${feature.variant}`}>
                            {feature.muiIcon ? (
                                MUI_ICONS[feature.muiIcon] ?? <span className={feature.icon} />
                            ) : (
                                <span className={feature.icon} />
                            )}
                        </Box>
                        <h3>{feature.title}</h3>
                        <p dangerouslySetInnerHTML={{ __html: feature.description }} />
                    </Box>
                ))}
            </Box>
        </Box>
    </Box>
)

export default FeaturesSection
