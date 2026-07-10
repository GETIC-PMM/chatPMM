import React from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useCitation } from 'src/context/CitationContext'

import { Box } from '@mui/material'

import { IMessageHistory } from '../../../infrastructure/utils/types'
import CitationInner, { ICitation } from '../../citation-inner/CitationInner'

import './CitationButton.scss'

interface ICitationButton {
    message: IMessageHistory
    parte: any
    i: number
    getCitations: () => any[]
    setCitations: React.Dispatch<React.SetStateAction<any[]>>
    disabled?: boolean
}

const WS_CITATION_MARKER = '__ws_'

const CitationButton: React.FC<ICitationButton> = ({ message, parte, i, getCitations, setCitations, disabled }) => {
    const { trechos, codigo, papel } = message
    const { toggle, isOpen } = useCitation()

    let citationOccurrenceCounter = 0

    const webSearchCitationsMap = React.useMemo(() => {
        const map = new Map<string, { title: string; url: string }>()
        const wsCitations = (message as any)?.web_search_metadados?.citations
        if (!Array.isArray(wsCitations)) return map

        wsCitations.forEach((cit: { title: string; url: string }, idx: number) => {
            map.set(`${WS_CITATION_MARKER}${idx}__`, cit)
        })
        return map
    }, [message])

    const parteProcessado = React.useMemo(() => {
        const wsCitations = (message as any)?.web_search_metadados?.citations
        if (!Array.isArray(wsCitations) || wsCitations.length === 0) return parte

        // Ordena de trás para frente para substituir sem deslocar índices anteriores
        const sorted = [...wsCitations]
            .map((cit, idx) => ({ ...cit, idx }))
            .sort((a, b) => b.start_index - a.start_index)

        let texto: string = parte
        for (const cit of sorted) {
            const { start_index, end_index, idx } = cit
            if (typeof start_index !== 'number' || typeof end_index !== 'number') continue

            const trecho = texto.slice(start_index, end_index)

            const isMdLink = /^\[.+\]\(https?:\/\/.+\)$/.test(trecho.trim())
            if (isMdLink) continue

            const marcador = `[${WS_CITATION_MARKER}${idx}__]`
            texto = texto.slice(0, start_index) + marcador + texto.slice(end_index)
        }

        // Remove parênteses que possam envolver qualquer marcador de web search
        texto = texto.replace(/\(\s*(\[__ws_\d+__\])\s*\)/g, '$1')

        return texto
    }, [parte, message])

    // ─── Citations normais (trechos) ─────────────────────────────────────────

    const findIndexByCriteria = (source: string, trechos: any[] = []) => {
        const cleanSource = source.replace(/(^\[)|(\]$)/g, '').trim()
        const index = trechos.findIndex(trecho => trecho.id_registro === cleanSource)
        return index
    }

    const returnSourceByCitation = (source: string) => {
        let index: number | undefined = undefined
        let trecho: any = undefined
        const citations = getCitations()

        // Tenta converter diretamente para número
        if (!isNaN(Number(source.replace('^', '')))) {
            index = parseInt(source.replace('^', '')) - 1
        } else {
            index = findIndexByCriteria(source, trechos)
        }

        if (index >= 0) {
            trecho = trechos![index]
            const citationIndex = citations.findIndex(cit => cit.id_registro === trecho.id_registro)

            if (citationIndex === -1) {
                citations.push(trecho)
                setCitations(() => Array.from(new Set(citations)))
                index = citations.length
            } else {
                index = citationIndex + 1
            }
        }

        return { trecho, index }
    }

    const toggleIndex = (index: number, occurrenceId: string) => {
        const messageId = String(codigo)
        toggle(messageId, index, occurrenceId)
    }

    const renderCitationButtonInnerChat = (index: number, occurrenceId: string) => {
        const messageId = String(codigo)
        return (
            <Box
                className={`citation-button__box-referencia ${disabled ? 'disabled' : ''}`}
                onClick={() => !disabled && toggleIndex(index, occurrenceId)}>
                <sup
                    className={`citation-button__referencia ${
                        isOpen(messageId, index, occurrenceId) ? 'toggled' : ''
                    }`}>
                    {index}
                </sup>
            </Box>
        )
    }

    // Renderiza link externo para citações de web search
    const renderWebSearchLink = (markerKey: string, partIndex: number) => {
        const cit = webSearchCitationsMap.get(markerKey)
        if (!cit) return null

        return (
            <a
                key={`ws-link-${i}-${partIndex}`}
                href={cit.url}
                title={cit.title}
                target='_blank'
                rel='noopener noreferrer'
                className='citation-button__web-search-link'>
                {new URL(cit.url).hostname.replace(/^www\./, '')}
            </a>
        )
    }

    const citationsGroup: Set<ICitation> = new Set<ICitation>()

    //não mudar por causa de code smell
    const parts = parteProcessado.match(/(?:\[[^\]]+\])|(?:[^[]+)/g)?.filter(Boolean) ?? [parteProcessado]

    const processPart = (text: string, partIndex: number) => {
        if (papel === 'ASSISTANT' && text.startsWith('[') && text.endsWith(']')) {
            const innerKey = text.slice(1, -1) // remove os colchetes

            // Verifica se é um marcador de web search [__ws_N__]
            if (innerKey.startsWith(WS_CITATION_MARKER)) {
                return renderWebSearchLink(innerKey, partIndex)
            }

            // Citation normal via trechos
            const { trecho, index } = returnSourceByCitation(text)

            if (trecho) {
                citationOccurrenceCounter++
                const occurrenceId = `occ-${i}-${partIndex}-${citationOccurrenceCounter}`

                const citation: ICitation = {
                    key: `cit-${codigo}-${trecho.id_registro ?? index}-${occurrenceId}`,
                    isFile:
                        message?.arquivos_busca === 'Arquivos' ||
                        message?.arquivos_busca === 'Agp RUDI' ||
                        message?.arquivos_busca === 'Agp Conecta',
                    trecho,
                    disabled,
                    index,
                    messageCodigo: String(codigo),
                    occurrenceId
                }
                citationsGroup.add(citation)
                const keyAuxFragment = `f-${codigo}-idx-${partIndex}`
                return (
                    <React.Fragment key={keyAuxFragment}>
                        {renderCitationButtonInnerChat(index, occurrenceId)}
                    </React.Fragment>
                )
            }
        }

        // renderiza o texto normal ou citações que falharam na busca
        return (
            <Markdown
                key={`md-${i}-${partIndex}`}
                remarkPlugins={[remarkGfm]}>
                {text}
            </Markdown>
        )
    }

    const tipoBusca = message?.arquivos_busca ?? ''

    return (
        <Box className='message'>
            <Box sx={{ display: 'inline' }}>{parts.map((part, idx) => processPart(part, idx))}</Box>

            <Box className='message__espaco-paragrafo'>
                {Array.from(citationsGroup).map(cit => {
                    if (cit.occurrenceId && isOpen(String(codigo), cit.index, cit.occurrenceId)) {
                        return (
                            <CitationInner
                                key={cit.key}
                                citation={cit}
                                tipoBusca={tipoBusca}
                            />
                        )
                    }
                    return null
                })}
            </Box>
        </Box>
    )
}

export default CitationButton
