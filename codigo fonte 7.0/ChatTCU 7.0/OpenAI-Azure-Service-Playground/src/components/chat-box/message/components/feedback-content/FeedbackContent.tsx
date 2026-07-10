import If from 'src/components/operator/if'
import { ButtonUnio, TextFieldUnio } from 'src/design-system'
import React, { useCallback, useEffect, useRef } from 'react'
import { Box, DialogContentText, Divider, FormControlLabel, Radio, RadioGroup } from '@mui/material'
import './FeedbackContent.scss'

const FeedbackContent: React.FC<{
    reacao: 'LIKED' | 'DISLIKED' | undefined
    comentario: string
    selectedReason: string | null
    desabilitaInput: boolean
    desabilitaButtons: boolean
    onComentarioChange: (e: React.ChangeEvent<HTMLInputElement>) => void
    onReasonSelect: (reason: string) => void
    reasonError?: string
    setReasonError?: (msg: string) => void
    autorizaAcesso?: boolean | null
    onAutorizaAcessoChange?: (value: boolean) => void
}> = ({
    reacao,
    comentario,
    selectedReason,
    desabilitaInput,
    desabilitaButtons,
    onComentarioChange,
    onReasonSelect,
    reasonError,
    setReasonError,
    autorizaAcesso,
    onAutorizaAcessoChange
}) => {
    const textFieldRef = useRef<HTMLTextAreaElement | HTMLInputElement | null>(null)

    const handleReasonSelect = useCallback(
        (reason: string) => {
            onReasonSelect(reason)
            setTimeout(() => textFieldRef.current?.focus(), 0)
        },
        [onReasonSelect]
    )

    useEffect(() => {
        if (selectedReason === 'outra' && comentario.trim() !== '' && reasonError && setReasonError) {
            setReasonError('')
        }
    }, [comentario, selectedReason, reasonError, setReasonError])

    return (
        <Box className='feedback'>
            <Box className='feedback__main'>
                <If test={reacao === 'DISLIKED'}>
                    <Box className='feedback__button-main'>
                        <DialogContentText className='feedback__subtitle'>
                            Escolha uma opção de resposta e insira um comentário
                        </DialogContentText>
                        <Box className='feedback__button-group'>
                            <ButtonUnio
                                variant={selectedReason === 'inveridico' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => handleReasonSelect('inveridico')}>
                                Resposta incorreta/ incompleta
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'desatualizado' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => handleReasonSelect('desatualizado')}>
                                Informação desatualizada
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'nao_ajudou' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => handleReasonSelect('nao_ajudou')}>
                                Não entendi a explicação
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'ofensivo' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => handleReasonSelect('ofensivo')}>
                                Resposta ofensiva/inapropriada
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'outra' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => handleReasonSelect('outra')}>
                                Outra
                            </ButtonUnio>
                        </Box>
                    </Box>
                </If>
                <If test={reacao === 'LIKED'}>
                    <Box className='feedback__button-main'>
                        <DialogContentText className='feedback__subtitle'>
                            Escolha uma opção de resposta e/ou insira um comentário
                        </DialogContentText>
                        <Box className='feedback__button-group'>
                            <ButtonUnio
                                variant={selectedReason === 'ajudou' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => onReasonSelect('ajudou')}>
                                Ajudou a resolver meu problema
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'clara' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => onReasonSelect('clara')}>
                                Foi clara e fácil de entender
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'exata' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => onReasonSelect('exata')}>
                                Respondeu exatamente ao que eu perguntei
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'atualizada' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => onReasonSelect('atualizada')}>
                                Informação atualizada e precisa
                            </ButtonUnio>
                            <ButtonUnio
                                variant={selectedReason === 'outra' ? 'contained' : 'outlined'}
                                disabled={desabilitaButtons}
                                onClick={() => onReasonSelect('outra')}>
                                Outro
                            </ButtonUnio>
                        </Box>
                    </Box>
                </If>
                <Box className='feedback__input'>
                    <DialogContentText className='feedback__label'>
                        Descreva o ocorrido <span>{reacao === 'LIKED' ? '' : '*'}</span>
                    </DialogContentText>
                    <TextFieldUnio
                        fullWidth
                        placeholder={
                            reacao === 'LIKED'
                                ? 'Descreva como nós te ajudamos detalhadamente'
                                : 'Informe os passos para reproduzir o erro.'
                        }
                        multiline
                        disabled={desabilitaInput}
                        className='feedback__textfield'
                        inputRef={textFieldRef}
                        rows={4}
                        size='small'
                        value={comentario}
                        onChange={onComentarioChange}
                        required={reacao === 'DISLIKED'}
                    />
                    <Divider />
                    {reasonError && (
                        <div style={{ color: 'red', marginTop: 4, fontSize: 13, fontWeight: 'bold' }}>
                            {reasonError}
                        </div>
                    )}
                </Box>

                <Box className='feedback__button-group'>
                    <DialogContentText className='feedback__text'>
                        Para analisarmos melhor seu feedback, podemos acessar sua última interação com o ChatTCU (a
                        pergunta feita e a resposta recebida)?
                    </DialogContentText>
                    <RadioGroup
                        value={autorizaAcesso === null ? '' : String(autorizaAcesso)}
                        onChange={e => onAutorizaAcessoChange?.(e.target.value === 'true')}>
                        <FormControlLabel
                            value='true'
                            control={<Radio size='small' />}
                            label='Sim, autorizo o acesso a essas informações'
                        />
                        <FormControlLabel
                            value='false'
                            control={<Radio size='small' />}
                            label='Não, essa interação pode conter dados sigilosos ou sensíveis'
                        />
                    </RadioGroup>
                </Box>
            </Box>
        </Box>
    )
}

export default FeedbackContent
