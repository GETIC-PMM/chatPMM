import {
    Box,
    Dialog,
    Divider,
    FormControlLabel,
    IconButton,
    Radio,
    RadioGroup,
    TextField,
    Tooltip,
    Typography
} from '@mui/material'
import React, { useEffect, useState } from 'react'
import { ButtonUnio } from 'src/design-system'
import { IComentario, ISolicitacao } from 'src/infrastructure/utils/types'

import { getSituacaoFromItem, getSituacaoLabel, SituacaoType } from '../situacao-select/SituacaoSelect'

import './SituacaoModal.scss'

interface SituacaoModalProps<T extends ISolicitacao | IComentario = ISolicitacao | IComentario> {
    open: boolean
    item: T
    onClose: () => void
    onSave: (item: T, situacao: SituacaoType, nota: string) => Promise<void>
    showResolvido?: boolean
}

const isSolicitacaoModal = (item: ISolicitacao | IComentario): item is ISolicitacao => {
    if (!item) return false
    return 'usuario_id' in item
}

const getObservacao = (item: ISolicitacao | IComentario): string => {
    if (!item) return ''
    if (isSolicitacaoModal(item)) {
        return item.observacoes_equipe ?? ''
    }
    const comentario = item
    return comentario.observacoesPontoCritico ?? comentario.observacoes_equipe ?? ''
}

const SituacaoModal = <T extends ISolicitacao | IComentario = ISolicitacao | IComentario>({
    open,
    item,
    onClose,
    onSave,
    showResolvido = true
}: SituacaoModalProps<T>) => {
    const [selectedSituacao, setSelectedSituacao] = useState<SituacaoType>('pendente')
    const [nota, setNota] = useState('')
    const [isSaving, setIsSaving] = useState(false)
    const [initialSituacao, setInitialSituacao] = useState<SituacaoType>('pendente')
    const [initialNota, setInitialNota] = useState('')

    useEffect(() => {
        if (open && item) {
            const situacaoInicial = getSituacaoFromItem(item, showResolvido)
            const notaInicial = getObservacao(item)
            setSelectedSituacao(situacaoInicial)
            setNota(notaInicial)
            setInitialSituacao(situacaoInicial)
            setInitialNota(notaInicial)
        }
    }, [open, item, showResolvido])

    const hasChanges = selectedSituacao !== initialSituacao || nota !== initialNota

    const handleSave = async () => {
        if (!item) return
        setIsSaving(true)
        try {
            await onSave(item, selectedSituacao, nota)
            onClose()
        } catch (error) {
            console.error('Erro ao salvar situação:', error)
        } finally {
            setIsSaving(false)
        }
    }

    if (!item) return null

    return (
        <Dialog
            open={open}
            onClose={onClose}
            maxWidth='sm'
            fullWidth
            className='situacao-modal'
            PaperProps={{ sx: { borderRadius: '8px', boxShadow: '0px 4px 20px rgba(0, 0, 0, 0.15)' } }}
            slotProps={{ backdrop: { sx: { backgroundColor: 'rgba(0, 0, 0, 0.5)' } } }}>
            <Box className='situacao-modal__container'>
                <Box className='situacao-modal__header'>
                    <Box className='situacao-modal__header-top'>
                        <Box className='situacao-modal__title'>Situação</Box>
                        <IconButton
                            onClick={onClose}
                            size='small'
                            className='situacao-modal__close-btn'
                            disabled={isSaving}>
                            <span className='icon-x' />
                        </IconButton>
                    </Box>
                    <Box className='situacao-modal__description'>
                        Escreva um texto para explicar o que está acontecendo.
                    </Box>
                </Box>

                <Divider />

                <Box className='situacao-modal__content'>
                    <RadioGroup
                        row
                        value={selectedSituacao}
                        onChange={e => setSelectedSituacao(e.target.value as SituacaoType)}
                        className='situacao-modal__radio-group'>
                        <FormControlLabel
                            value='pendente'
                            control={<Radio size='small' />}
                            label={getSituacaoLabel('pendente')}
                            className='situacao-modal__radio-option'
                            disabled={isSaving}
                        />
                        <FormControlLabel
                            value='verificado'
                            control={<Radio size='small' />}
                            label={getSituacaoLabel('verificado')}
                            className='situacao-modal__radio-option'
                            disabled={isSaving}
                        />
                        <FormControlLabel
                            value='bug'
                            control={<Radio size='small' />}
                            label={getSituacaoLabel('bug')}
                            className='situacao-modal__radio-option'
                            disabled={isSaving}
                        />
                        <FormControlLabel
                            value='melhoria'
                            control={<Radio size='small' />}
                            label={getSituacaoLabel('melhoria')}
                            className='situacao-modal__radio-option'
                            disabled={isSaving}
                        />
                        {showResolvido && (
                            <Tooltip
                                title={initialSituacao === 'pendente' ? 'Disponível após a primeira análise' : ''}
                                placement='left'
                                arrow>
                                <span>
                                    <FormControlLabel
                                        value='arquivado'
                                        control={<Radio size='small' />}
                                        label='Arquivar'
                                        className='situacao-modal__radio-option'
                                        disabled={isSaving || initialSituacao === 'pendente'}
                                    />
                                </span>
                            </Tooltip>
                        )}
                    </RadioGroup>

                    <Box className='situacao-modal__nota-section'>
                        <Typography
                            variant='body2'
                            className='situacao-modal__nota-label'>
                            Nota de análise (opcional)
                        </Typography>
                        <TextField
                            multiline
                            rows={4}
                            fullWidth
                            placeholder='Adicione sua nota aqui'
                            value={nota}
                            onChange={e => setNota(e.target.value)}
                            className='situacao-modal__nota-input'
                            disabled={selectedSituacao === 'pendente' || isSaving}
                        />
                    </Box>
                </Box>

                <Divider />

                <Box className='situacao-modal__actions'>
                    <ButtonUnio
                        variant='outlined'
                        onClick={onClose}
                        disabled={isSaving}>
                        Cancelar
                    </ButtonUnio>
                    <ButtonUnio
                        variant='contained'
                        onClick={handleSave}
                        disabled={!hasChanges || isSaving}>
                        {isSaving ? 'Salvando...' : 'Salvar'}
                    </ButtonUnio>
                </Box>
            </Box>
        </Dialog>
    )
}

export default SituacaoModal
