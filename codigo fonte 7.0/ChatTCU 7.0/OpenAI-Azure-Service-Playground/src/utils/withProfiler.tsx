import { Profiler } from 'react'

const withProfiler = WrappedComponent => {
    const renderCount = {
        [WrappedComponent.name]: 0
    }

    return props => {
        const onRenderCallback = (id: string | number, phase: string) => {
            if (phase === 'update' || phase === 'render') {
                renderCount[id] = (renderCount[id] ?? 0) + 1
            }
        }

        return (
            <Profiler
                id={WrappedComponent.name}
                onRender={onRenderCallback}>
                <WrappedComponent {...props} />
            </Profiler>
        )
    }
}

export default withProfiler
