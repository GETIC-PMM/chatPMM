import { Box, Chip } from '@mui/material'

import If from '../../operator/if'

import './MessageHeader.scss'

interface IMessageHeader {
    arrayFileSearch?: string[]
    codigo: string | undefined
    nome_personalizado?: string
    modelo_utilizado: string | undefined
    showModel?: boolean
    internet?: boolean
}

const MessageHeader: React.FC<IMessageHeader> = ({
    arrayFileSearch,
    codigo,
    modelo_utilizado,
    nome_personalizado,
    showModel = true,
    internet
}) => {
    return (
        <Box className='message-header'>
            <Box className='message-header__chips'>
                <If test={nome_personalizado}>
                    <Chip
                        key={`nome_personalizado-${codigo}-${nome_personalizado}`}
                        className='message-header__base'
                        label={nome_personalizado}
                        size='small'
                    />
                </If>
                <If test={modelo_utilizado && showModel}>
                    <Chip
                        key={`modelo-utilizado-${codigo}-${modelo_utilizado}`}
                        className='message-header__modelo'
                        label={modelo_utilizado}
                        size='small'
                    />
                </If>
                <If test={internet}>
                    <Chip
                        key={`internet-${codigo}`}
                        className='message-header__internet'
                        label='Internet'
                        size='small'
                    />
                </If>
                {arrayFileSearch?.map(filename => (
                    <Chip
                        key={`chip-chat-msg-${codigo}-${filename}`}
                        className='message-header__base'
                        label={filename}
                        size='small'
                    />
                ))}
            </Box>
        </Box>
    )
}

export default MessageHeader
