import {
    getBasesConhecimentosByValue,
    getBasesConhecimentosSelecionadoDoCache
} from '../sidebar/history/BasesConhecimentosAccordion'
import React, { useContext } from 'react'

import { Box } from '@mui/material'
import { useQueryClient } from '@tanstack/react-query'
// import { Chats, Lightning, Warning } from '@phosphor-icons/react'

import { IUserInfo } from '../../hooks/useUserInfo'
import If from '../operator/if'

import './Panel.scss'
import { formatUserName } from 'src/utils/FormatUserName'
import { Environment, EnvironmentContext } from 'src/context/AppContext'

interface PanelProps {
    profile: IUserInfo
}

const Panel: React.FC<PanelProps> = ({ profile }) => {
    const env = useContext(EnvironmentContext)
    const inTeams = env === Environment.Teams

    const queryClient = useQueryClient()
    let selectedAgent = getBasesConhecimentosSelecionadoDoCache(queryClient)
    selectedAgent ??= getBasesConhecimentosByValue(queryClient, null)
    const extrairPrimeiraNome = () => {
        const nomeDecodificado = inTeams ? formatUserName(profile.name) : decodeURIComponent(profile.name)

        const primeiraPalavra = nomeDecodificado.split(' ')[0]

        const nomeFormatado = primeiraPalavra.charAt(0).toUpperCase() + primeiraPalavra.slice(1).toLowerCase()

        return `Olá, ${nomeFormatado}`
    }

    return (
        <If test={selectedAgent}>
            <Box className='panel'>
                <Box key={`box-info-${selectedAgent?.valueAgente}`}>
                    <Box className='panel__container'>
                        <h1 className='panel__primeiro-nome'>{extrairPrimeiraNome()}</h1>
                        <span className='panel__subtitulo'>Como posso ajudar?</span>
                    </Box>
                </Box>
            </Box>
        </If>
    )
}

export default Panel
