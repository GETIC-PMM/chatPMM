import React, { useEffect, useRef, useState } from 'react'
import { Box } from '@mui/material'

import './NovidadesPage.scss'
import { SECTIONS } from './Novidades.constants'
import FeaturesSection from './FeaturesSection'
import AgentsSection from './AgentsSection'
import VersionSection from './VersionSection'
import HeroSection from './HeroSection'
import FloatingNav from './FloatingNav'

const CLICK_SCROLL_LOCK_MS = 800
const SCROLL_SECTION_OFFSET = 160
const NEAR_BOTTOM_THRESHOLD = 100

const NovidadesPage: React.FC = () => {
    const [activeSection, setActiveSection] = useState<string>('recursos')
    const containerRef = useRef<HTMLDivElement>(null)
    const isClickScrolling = useRef(false)
    const clickScrollTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

    useEffect(() => {
        document.body.classList.add('novidades-page-active')
        return () => {
            document.body.classList.remove('novidades-page-active')
            if (clickScrollTimer.current) clearTimeout(clickScrollTimer.current)
        }
    }, [])

    useEffect(() => {
        const observer = new IntersectionObserver(
            entries => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) entry.target.classList.add('animated')
                })
            },
            {
                root: containerRef.current,
                threshold: 0.1,
                rootMargin: '0px 0px -50px 0px'
            }
        )

        document.querySelectorAll('.animate-on-scroll').forEach(el => observer.observe(el))
        return () => observer.disconnect()
    })

    useEffect(() => {
        const container = containerRef.current
        if (!container) return

        const handleScroll = () => {
            if (isClickScrolling.current) return

            const { scrollHeight, scrollTop, clientHeight } = container
            const isNearBottom = scrollHeight - scrollTop - clientHeight < NEAR_BOTTOM_THRESHOLD

            if (isNearBottom) {
                setActiveSection(SECTIONS[SECTIONS.length - 1])
                return
            }

            const threshold = scrollTop + SCROLL_SECTION_OFFSET
            const containerTop = container.getBoundingClientRect().top
            let current: string = SECTIONS[0]

            SECTIONS.forEach(id => {
                const el = document.getElementById(id)
                if (el) {
                    const elTop = scrollTop + (el.getBoundingClientRect().top - containerTop)
                    if (elTop <= threshold) current = id
                }
            })

            setActiveSection(current)
        }

        container.addEventListener('scroll', handleScroll)
        handleScroll()
        return () => container.removeEventListener('scroll', handleScroll)
    }, [])

    const scrollToSection = (sectionId: string) => {
        const element = document.getElementById(sectionId)
        const container = containerRef.current

        isClickScrolling.current = true
        if (clickScrollTimer.current) clearTimeout(clickScrollTimer.current)
        clickScrollTimer.current = setTimeout(() => {
            isClickScrolling.current = false
        }, CLICK_SCROLL_LOCK_MS)
        setActiveSection(sectionId)

        if (element && container) {
            const containerTop = container.getBoundingClientRect().top
            const scrollPosition = container.scrollTop + (element.getBoundingClientRect().top - containerTop) - 100

            container.scrollTo({ top: scrollPosition, behavior: 'smooth' })
        }
    }

    return (
        <Box
            ref={containerRef}
            className='novidades-page'>
            <HeroSection />
            <FloatingNav
                activeSection={activeSection}
                onNavigate={scrollToSection}
            />
            <FeaturesSection />
            <AgentsSection />
            <VersionSection />
        </Box>
    )
}

export default NovidadesPage
