import React from 'react'

interface CounterWordsProps {
    count: number
    total: number
    modelName?: string
    onNewChat?: () => void
}

const CounterWords: React.FC<CounterWordsProps> = ({ count, total, modelName, onNewChat }) => {
    const handleClick = (e: React.MouseEvent) => {
        e.preventDefault()
        e.stopPropagation()

        const newChatButton = document.querySelector('[data-testid="new-chat"]') as HTMLElement
        const messageInput = document.querySelector('[data-testid="chat-input"]') as HTMLInputElement

        if (newChatButton) newChatButton.click()
        if (messageInput) messageInput.value = ''
        if (onNewChat) onNewChat()
    }

    const isClaudeModel = modelName?.includes('Claude')
    const isHighCapacityModel = modelName?.includes('Gemini 2.5 Pro') || modelName?.includes('GPT 4.1')

    return (
        <>
            {count < total ? (
                <label
                    htmlFor='contador-input'
                    className='chat-box__contador'
                    data-testid='contador-input'>
                    {count} / {total}
                </label>
            ) : (
                <label
                    htmlFor='contador-input-max'
                    className='chat-box__contador chat-blocked'
                    data-testid='contador-input-max'>
                    {isClaudeModel || isHighCapacityModel ? (
                        <>
                            {'Esse chat atingiu o limite de processamento. '}
                            <button
                                type='button'
                                onClick={handleClick}
                                className='chat-box__dica-link'>
                                Crie um novo chat
                            </button>
                            {' para continuar'}
                        </>
                    ) : (
                        <>
                            {'Limite de processamento atingido. Para continuar, troque a '}
                            <strong>versão da IA</strong>
                            {' por uma com mais limite disponível ou '}
                            <button
                                type='button'
                                onClick={handleClick}
                                className='chat-box__dica-link'>
                                <b>
                                    <u>crie um novo chat</u>
                                </b>
                            </button>
                        </>
                    )}
                </label>
            )}
        </>
    )
}

export default CounterWords
