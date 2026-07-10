import React, { Suspense, useState, useMemo, useCallback, useRef } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import moment from 'moment-timezone'

import { Box } from '@mui/material'

import { IMessageHistory } from '../../../infrastructure/utils/types'
import linguagensDeProgramacao from '../../../shared/utils/Languages.json'
import { IUserInfo } from '../../../hooks/useUserInfo'
import LoadingMessage from '../loading-message/LoadingMessage'
import { markdownComponents } from './markdown-link/markdown-link'
import CitationButton from './CitationButton'

const SyntaxCodeHighlighter = React.lazy(() => import('./syntax-code-highlighter/SyntaxCodeHighlighter'))

const isTable = (texto: string): boolean => {
    const regex = /\|.*?\|/
    return regex.test(texto)
}

const isCode = (texto: string): boolean => {
    const regex = /^(\w+)/
    const match = regex.exec(texto)
    return match && match.length > 1 ? linguagensDeProgramacao.includes(match[1]) : false
}

const isPossiblyJson = (texto: string): boolean => {
    const trimmed = texto.trim()
    return trimmed.startsWith('json')
}

const isTableRow = (text: string) => typeof text === 'string' && text.startsWith('|') && text.endsWith('|')

const processTableContent = (prev: string[], curr: string) => {
    const lastLine = prev.pop()
    if (lastLine && isTableRow(lastLine) && isTableRow(curr)) {
        prev.push(lastLine + '\n' + curr)
    } else {
        if (lastLine) prev.push(lastLine)
        prev.push(curr)
    }
    return prev
}

const isMessageVersioned = (message: IMessageHistory): boolean => {
    return (message.versao ?? 0) > 0
}

const isEditedByFallbackRule = (message: IMessageHistory): boolean => {
    return !isMessageVersioned(message) && Boolean(message.editada && message.data_envio)
}

const shouldShowEditedNotice = (message: IMessageHistory): boolean => {
    return isMessageVersioned(message) || isEditedByFallbackRule(message)
}

interface IMessageContent {
    message: IMessageHistory
    isSharedChat: boolean
    profile?: IUserInfo
}

const MessageContent: React.FC<IMessageContent> = ({ message, isSharedChat, profile }) => {
    const { codigo, conteudo, papel } = message
    const [citations, setCitations] = useState<any[]>([])
    const citationCounterRef = useRef(0)

    const replaceContentWithCitation = useCallback(
        (text: string) => {
            const partes = text.split('\n')
            return partes.map(parte => {
                citationCounterRef.current++
                return (
                    <CitationButton
                        data-testid='cit-button-msg'
                        key={`cit-button-msg-${codigo}-${citationCounterRef.current}`}
                        message={message}
                        i={citationCounterRef.current}
                        parte={parte}
                        getCitations={() => citations}
                        setCitations={setCitations}
                        disabled={isSharedChat}
                        profile={profile}
                    />
                )
            })
        },
        [codigo, message, citations, isSharedChat, profile]
    )

    const renderedContent = useMemo(() => {
        citationCounterRef.current = 0

        const conteudoEmPartes = conteudo ? conteudo.split(/```/g) : []

        const processAssistantContent = (texto: string, lines: string[], textoEmPartes: string[], index: number) => {
            if (isCode(texto)) {
                return (
                    <Suspense
                        key={`highlighter-suspense-${codigo}-${index}`}
                        fallback={<Box className='message__code-placeholder' />}>
                        <SyntaxCodeHighlighter
                            data-testid='messagem_highlighter'
                            key={`highlighter-${codigo}-${index}`}
                            texto={texto}
                            index={index}
                            conteudoEmPartes={conteudoEmPartes}
                        />
                    </Suspense>
                )
            }

            if (isTable(texto)) {
                return (
                    <Box
                        data-testid='markdown-table'
                        key={`markdown-msg-${codigo}-${index}`}
                        className='message__markdown'>
                        {textoEmPartes.map((item, itemIdx) => {
                            return typeof item === 'string' && item.startsWith('|') && item.endsWith('|') ? (
                                <Box
                                    className='message__table'
                                    key={`table-row-${codigo}-${index}-${itemIdx}`}>
                                    <Markdown
                                        key={`markdown-table-${codigo}-${index}-${itemIdx}`}
                                        remarkPlugins={[remarkGfm]}
                                        components={markdownComponents}>
                                        {item}
                                    </Markdown>
                                </Box>
                            ) : (
                                <Markdown
                                    key={`markdown-${codigo}-${index}-${itemIdx}`}
                                    remarkPlugins={[remarkGfm]}
                                    components={markdownComponents}>
                                    {item}
                                </Markdown>
                            )
                        })}
                    </Box>
                )
            }

            if (isPossiblyJson(texto)) {
                return (
                    <Suspense
                        key={`highlighter-suspense-json-${codigo}-${index}`}
                        fallback={<Box className='message__code-placeholder' />}>
                        <SyntaxCodeHighlighter
                            data-testid='messagem_highlighter'
                            key={`highlighter-${codigo}-${index}`}
                            texto={texto}
                            index={index}
                            conteudoEmPartes={conteudoEmPartes}
                        />
                    </Suspense>
                )
            }

            if (texto.includes('[')) {
                const hasValidLink = /\[([^\]]+)]\((https?:\/\/[^\s)]+)\)/.test(texto)
                if (!hasValidLink) {
                    return replaceContentWithCitation(texto)
                }
            }

            return (
                <Box
                    key={`c-${codigo}-${index}`}
                    className='message__box-paragrafo-chattcu'>
                    <Markdown
                        key={`markdown-text-${codigo}-${index}`}
                        remarkPlugins={[remarkGfm]}
                        components={markdownComponents}>
                        {texto}
                    </Markdown>
                </Box>
            )
        }

        return conteudoEmPartes.map((texto, index) => {
            const lines = texto.split('\n')

            if (papel === 'ASSISTANT' || papel === 'SYSTEM') {
                const textoEmPartes = lines.reduce((prev: string[], curr: string) => {
                    if (isTableRow(curr)) {
                        return processTableContent(prev, curr)
                    }
                    prev.push(curr)
                    return prev
                }, [])

                return processAssistantContent(texto, lines, textoEmPartes, index)
            }

            return (
                <React.Fragment key={`msg-content-${codigo}-${index}`}>
                    <>
                        {lines.map((line, i) => {
                            const idtemp = `${codigo}-${index}-${i}`
                            return (
                                <React.Fragment key={`line-msg-${idtemp}`}>
                                    {line}
                                    {i < lines.length - 1 && (
                                        <span
                                            key={`box-par-line-msg-${idtemp}`}
                                            className='message__box-paragrafo-chattcu'
                                        />
                                    )}
                                </React.Fragment>
                            )
                        })}
                    </>
                </React.Fragment>
            )
        })
    }, [conteudo, codigo, papel, message, citations, isSharedChat, profile, setCitations, replaceContentWithCitation])

    const formattedDate = message.data_atualizacao_base_conhecimento
        ? moment(message.data_atualizacao_base_conhecimento).format('DD/MM/YYYY - HH:mm')
        : null

    return (
        <>
            {papel === 'USER' && <Box className='message__user-question'>{renderedContent}</Box>}
            {(papel === 'ASSISTANT' || papel === 'SYSTEM') && (
                <Box className='message__box-avatar-text-chattcu'>
                    <Box className='message__box-paragrafo-chattcu'>
                        {renderedContent}
                        {message.isStreamActive && <LoadingMessage />}

                        {/*  final da mensagem */}
                        {formattedDate && (
                            <Box className='message__info-footer'>
                                Última atualização da base de dados: {formattedDate}
                            </Box>
                        )}

                        {shouldShowEditedNotice(message) && (
                            <Box className='message__info-footer message__info-footer--edited'>
                                Resposta editada pelo usuário •{' '}
                                {moment(message.data_envio).format('DD/MM/YYYY - HH:mm')}
                            </Box>
                        )}
                    </Box>
                </Box>
            )}
        </>
    )
}

export default React.memo(MessageContent)
