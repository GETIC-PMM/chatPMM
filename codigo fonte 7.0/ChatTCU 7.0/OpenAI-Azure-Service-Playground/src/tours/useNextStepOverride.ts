import { useEffect } from 'react'

export function useNextStepOverride() {
    useEffect(() => {
        const interval = setInterval(() => {
            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
            let node
            while ((node = walker.nextNode())) {
                if (node.textContent?.includes(' of ')) {
                    node.textContent = node.textContent.replace(/ of /g, ' de ')
                }
            }
        }, 100)

        return () => clearInterval(interval)
    }, [])
}
