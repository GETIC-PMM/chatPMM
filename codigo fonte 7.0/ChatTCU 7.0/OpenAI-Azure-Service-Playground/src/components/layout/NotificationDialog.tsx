import React from 'react'
import { ButtonUnio } from 'src/design-system'

import { Backdrop, Box, Divider, Fade, Modal } from '@mui/material'

import './NotificationDialog.scss'

interface INotificationDialogProps {
    open: boolean
    onClose: () => void
}

const NotificationDialog: React.FC<INotificationDialogProps> = ({ open, onClose }) => {
    return (
        <Modal
            open={open}
            onClose={onClose}
            closeAfterTransition
            slots={{ backdrop: Backdrop }}
            slotProps={{
                backdrop: { timeout: 500 }
            }}>
            <Fade in={open}>
                <Box className='notification-dialog'>
                    <Box>
                        <Box className='notification-dialog__container'>
                            <h3 className='notification-dialog__versão'> Versão 6.0 - 12/05/2025</h3>
                            <Box className='notification-dialog__subtitulo'>
                                Novos recursos de Personalização e Transparência:
                            </Box>
                            <Box className='notification-dialog__conteudo'>
                                <Box className='notification-dialog__teste'>
                                    <Box>
                                        <h5 className='notification-dialog__titulo-box'>Personalize suas respostas:</h5>
                                        <p className='notification-dialog__paragrafo'>
                                            ajuste facilmente o prompt de sistema, a temperatura (criatividade das
                                            respostas) e defina quantas fontes (arquivos e bases de conhecimento) serão
                                            utilizadas.
                                        </p>
                                    </Box>

                                    <Box>
                                        <h5 className='notification-dialog__titulo-box'> Exibição do raciocínio:</h5>
                                        <p className='notification-dialog__paragrafo'>
                                            veja claramente como os modelos (LLMs e Agentes) chegam às suas respostas.
                                        </p>
                                    </Box>
                                </Box>
                            </Box>
                            <h3 className='notification-dialog__subtitulo'>Modelos</h3>
                            <h5 className='notification-dialog__titulo-box'>Novos:</h5>
                            <Box className='notification-dialog__lista'>
                                <ul>
                                    <li>
                                        OpenAI GPT-4.1:Melhor capacidade de reconhecer padrões, traçar conexões e gerar
                                        insights criativos sem raciocínio.
                                    </li>
                                    <li>OpenAI GPT-4o: Combina inteligência e velocidade para todos os cenários.</li>
                                    <li>
                                        OpenAI o4-mini: Econômico, com inteligência textual excepcional e capacidades
                                        avançadas de raciocínio multimodal
                                    </li>
                                    <li>
                                        OpenAI o3: Sistema de raciocínio multimodal capaz de “pensar com imagens”,
                                        fornecendo excelente soluções para cenários complexos que exigem análise
                                        profunda.
                                    </li>
                                    <li>
                                        Google Gemini 2.5 Flash: Leve e eficiente, otimizado para respostas em tempo
                                        real, ideal para aplicações exigem rápido processamento e cenários sensíveis a
                                        latência, oferecendo o melhor equilíbrio entre velocidade e custo para tarefas
                                        diárias de IA.
                                    </li>
                                    <li>
                                        Google Gemini 2.5 Pro: Resolução de problemas complexos, compreensão de conteúdo
                                        multimodal e programação avançada.
                                    </li>

                                    <li>
                                        Anthropic Claude 3.7 Sonnet Thinking: Excelente em raciocínio, programação e
                                        desenvolvimento web.
                                    </li>
                                    <li>
                                        Anthropic Claude 4 Opus: Excelente em raciocínio, programação e desenvolvimento
                                        web.
                                    </li>
                                    <li>
                                        Anthropic Claude 4 Sonnet: Excelente em raciocínio, programação e
                                        desenvolvimento web.
                                    </li>

                                    <li>
                                        DeepSeek R1: Raciocínio lógico avançado, resolução de problemas matemáticos e
                                        tomada de decisões em tempo real.
                                    </li>
                                </ul>
                            </Box>

                            <h5 className='notification-dialog__titulo-box'>Descontinuados:</h5>
                            <Box className='notification-dialog__lista'>
                                <ul>
                                    <li>OpenAI GPT-4-Turbo</li>
                                    <li>OpenAI GPT-4o-mini</li>
                                    <li>OpenAI o1-mini</li>
                                    <li>Claude 3.5 Sonnet</li>
                                </ul>
                            </Box>

                            <Box className='notification-dialog__subtitulo'>Novos Agentes Especializados:</Box>
                            <Box className='notification-dialog__conteudo'>
                                <Box>
                                    <Box className='notification-dialog__teste'>
                                        <Box>
                                            <h5 className='notification-dialog__titulo-box'>
                                                Agente para Minutas de Votos
                                            </h5>
                                            <Box>
                                                Gera a minuta de voto de ministro a partir do processo e das peças
                                                informadas.
                                            </Box>
                                        </Box>
                                        <Box>
                                            <h5 className='notification-dialog__titulo-box'>Agente Gabi </h5>
                                            <p>
                                                Gera atas de reuniões automaticamente a partir de vídeos (uploads ou
                                                links do YouTube) e permite interação por perguntas e respostas sobre o
                                                conteúdo.
                                            </p>
                                        </Box>
                                    </Box>
                                    <Box className='notification-dialog__teste'>
                                        <Box>
                                            <h5 className='notification-dialog__titulo-box'>Agente AEQ : </h5>
                                            <p>
                                                Reconhece certificados e diplomas automaticamente para Averiguação de
                                                Equivalência de Qualificação.
                                            </p>
                                        </Box>
                                        <Box>
                                            <h5 className='notification-dialog__titulo-box'>ChatTCU Multimodal </h5>
                                            <p className='notification-dialog__paragrafo'>
                                                Agora você pode fazer perguntas utilizando imagens, ampliando suas
                                                opções de interação com o ChatTCU.
                                            </p>
                                        </Box>
                                    </Box>
                                </Box>
                            </Box>

                            <Box className='notification-dialog__subtitulo'>Integrações futuras:</Box>
                            <Box className='notification-dialog__lista'>
                                <ul>
                                    <li>Parecer Assistido – MPTCU</li>
                                    <li>eTCU Administrativo</li>
                                    <li>LIA (Leitora Inteligente de Anexos – Atos de Pessoal) – Segecex</li>
                                    <li>Alice 360º – Segecex</li>
                                    <li>Instrução Assistida</li>
                                    <li>SisLegis</li>
                                </ul>
                            </Box>
                            <Divider />

                            <h3 className='notification-dialog__versão'> Versão 5.0 - 31/10/2024</h3>
                            <Box className='notification-dialog__subtitulo'>Especialistas:</Box>
                            <Box>
                                Conheça nossos Especialistas! Agora você tem respostas precisas e instantâneas para
                                dúvidas sobre Conhecimento Geral, Jurisprudência Selecionada, Sistema Casa, Processos
                                e-TCU e Normativos do TCU. Além disso, o seletor automático identifica o especialista
                                mais qualificado para responder sua pergunta, considerando a complexidade e o contexto
                                da consulta. Você também pode mencionar nossos especialistas diretamente nas suas
                                perguntas usando{' '}
                                <code className='notification-dialog__especialista'>@nome_do_especialista.</code>
                            </Box>
                            <Box className='notification-dialog__subtitulo'>Escolha a IA ideal para você:</Box>
                            <Box className='notification-dialog__lista'>
                                <ul>
                                    <li>GPT-4-Turbo: modelo anterior, para garantir compatibilidade;</li>
                                    <li>GPT-4o: novo padrão polivalente;</li>
                                    <li>
                                        o1-preview: máximo de reflexão avançada para problemas complexos, extremamente
                                        lento;
                                    </li>
                                    <li>
                                        o1-mini: reflexão intermediária, relativamente lento. Excelente para
                                        programação;
                                    </li>
                                    <li>
                                        Claude 3.5 Sonnet (beta): Criativo e expressivo, ideal para gerar textos
                                        criativos.
                                    </li>
                                </ul>
                            </Box>
                            <Box className='notification-dialog__subtitulo'>Compartilhamento de conversas:</Box>
                            <Box className='notification-dialog__lista'>
                                <ul>
                                    <li>
                                        Compartilhamento de conversas: você pode gerar um link personalizado para
                                        qualquer conversa e cancela-lo quando quiser.
                                    </li>
                                    <li>
                                        Arquivamento de chats: organize suas conversas com mais facilidade! Agora você
                                        pode arquivar os chats que deseja guardar, mas que não precisa acessar com
                                        frequência. Mantenha seu histórico de conversas organizado.
                                    </li>
                                </ul>
                            </Box>
                        </Box>
                    </Box>
                    <Divider />
                    <Box className='notification-dialog__button'>
                        <ButtonUnio
                            variant='contained'
                            size='large'
                            disableElevation
                            color='primary'
                            onClick={onClose}>
                            Fechar
                        </ButtonUnio>
                    </Box>
                </Box>
            </Fade>
        </Modal>
    )
}

export default NotificationDialog
