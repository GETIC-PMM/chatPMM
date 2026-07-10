import React from 'react'
import { TextFieldUnio } from 'src/design-system'

import { Box, Divider, IconButton, InputAdornment, Typography } from '@mui/material'

import { IDocumentoVotePartProcess } from '../../../shared/interfaces/AgentPageInterfaces'

import './DialogInsertPartContent.scss'

export const DialogInsertPartContent = React.memo(
    ({
        numberNewPart,
        setNumberNewPart,
        inputRefNumberNewPart,
        sendCommandToGetPartProcess,
        newPartSearched,
        setNewPartSearched,
        mensagemExibicao
    }: {
        numberNewPart: string
        setNumberNewPart: React.Dispatch<React.SetStateAction<string>>
        inputRefNumberNewPart: React.RefObject<HTMLInputElement>
        sendCommandToGetPartProcess: (_numero_ordem_peca_str: string) => any
        newPartSearched: IDocumentoVotePartProcess
        setNewPartSearched: React.Dispatch<React.SetStateAction<IDocumentoVotePartProcess>>
        mensagemExibicao: string
    }) => {
        return (
            <Box>
                <TextFieldUnio
                    fullWidth
                    // className='collapse-parts-process__textfield'
                    id='autocomplete-position'
                    placeholder='Digite o número da peça para incluir na lista'
                    value={numberNewPart}
                    inputRef={inputRefNumberNewPart}
                    onChange={e => setNumberNewPart(e.target.value)}
                    size='medium'
                    type='number'
                    InputProps={{
                        endAdornment: (
                            <InputAdornment position='start'>
                                <IconButton
                                    size='small'
                                    onClick={() => sendCommandToGetPartProcess(numberNewPart)}>
                                    <span className='icon-search' />
                                </IconButton>
                            </InputAdornment>
                        )
                    }}
                />
                {newPartSearched?.assunto && (
                    <Box className='dialog-insert-part-content__box-dialog'>
                        <Divider />
                        <Box className='dialog-insert-part-content__box-dialog'>
                            <Box className='dialog-insert-part-content__titulo-dialog'>
                                Esta é a peça que você deseja adicionar?
                            </Box>
                            <Box className='dialog-insert-part-content__box-data-dialog'>
                                <Box
                                    component='div'
                                    className='dialog-insert-part-content__peca-dialog'>
                                    {`${newPartSearched.numero_ordem_peca} - ${
                                        newPartSearched.assunto.length > 80
                                            ? `${newPartSearched.assunto.substring(0, 80)}...`
                                            : newPartSearched.assunto
                                    }`}
                                    <IconButton
                                        aria-label='close-button'
                                        onClick={() => {
                                            setNewPartSearched({} as IDocumentoVotePartProcess)
                                            setNumberNewPart('')
                                        }}>
                                        <span className='icon-x' />
                                    </IconButton>
                                </Box>
                                <Box className='dialog-insert-part-content__data-dialog'>
                                    {new Date(newPartSearched.data_hora_juntada).toLocaleString('pt-BR', {
                                        day: '2-digit',
                                        month: '2-digit',
                                        year: '2-digit'
                                    }) +
                                        ' - ' +
                                        newPartSearched.tipo_documento?.substring(0, 45) || ''}
                                </Box>
                            </Box>
                        </Box>
                    </Box>
                )}
                <Box>
                    <Typography className='dialog-insert-part-content__data'>{mensagemExibicao}</Typography>
                </Box>
            </Box>
        )
    }
)
