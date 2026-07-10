import React from 'react'

import { AccordionSummary, IconButton } from '@mui/material'

import CounterAccordeon from '../counter-accordeon/CounterAccordeon'

interface AccordionSumaryProps {
    summaryClassName: string
    summaryTitle: string
    summaryClassNameTitle: string
    summaryAriaControls: string
    summaryId: string
    expanded: boolean
    handleClick: (event: any) => void
    counter: number
    hideMenuIcon?: boolean
    hideCounter?: boolean
    className?: string
    showChevron?: boolean
}

const AccordionSumary: React.FC<AccordionSumaryProps> = ({
    summaryClassName,
    summaryTitle,
    expanded,
    summaryAriaControls,
    summaryId,
    summaryClassNameTitle,
    handleClick,
    counter,
    hideMenuIcon = false,
    hideCounter = false,
    className = '',
    showChevron = true
}) => {
    const renderExpandIcon = () => {
        if (!showChevron) return null

        const iconClass = expanded ? 'icon-chevron-up' : 'icon-chevron-right'
        return (
            <span
                className={iconClass}
                style={{ fontSize: '14px' }}
            />
        )
    }

    const getParagraphClassName = () => {
        const expandedClass = expanded ? `${summaryClassNameTitle}--expanded` : ''
        return `${summaryClassNameTitle} ${expandedClass}`.trim()
    }

    return (
        <AccordionSummary
            className={`accordionSummary ${summaryClassName} ${className}`.trim()}
            expandIcon={renderExpandIcon()}
            aria-controls={summaryAriaControls}
            id={summaryId}>
            <p className={getParagraphClassName()}>{summaryTitle}</p>

            {!hideCounter && (
                <CounterAccordeon
                    chatCounter={counter}
                    totalChats={counter}
                />
            )}

            {!hideMenuIcon && (
                <IconButton
                    onClick={handleClick}
                    style={{ cursor: 'pointer', padding: '4px' }}>
                    <span
                        className='icon-more-vertical'
                        style={{ fontSize: '15px' }}
                    />
                </IconButton>
            )}
        </AccordionSummary>
    )
}

export default AccordionSumary
