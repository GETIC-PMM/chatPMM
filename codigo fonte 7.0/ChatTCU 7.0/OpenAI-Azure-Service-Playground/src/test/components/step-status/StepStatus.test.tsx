import { render, screen } from '@testing-library/react'
import StepStatus from '../../../components/step-status/StepStatus'
import { EChunkStatusType } from '../../../shared/enums/AgentPageEnums'

describe('StepStatus Component', () => {
    test('renders correctly when streamRunning is true and steps has elements', () => {
        const steps = [
            { type_msg: 'info', content: 'Step 1', status_node: EChunkStatusType.SUCCESS },
            { type_msg: 'info', content: 'Step 2', status_node: EChunkStatusType.SUCCESS }
        ]
        render(
            <StepStatus
                streamRunning={true}
                steps={steps}
            />
        )

        expect(screen.getByText('Step 2')).toBeInTheDocument()
    })

    test('does not render spinner or content when streamRunning is false', () => {
        const steps = [{ type_msg: 'info', content: 'Step 1', status_node: EChunkStatusType.SUCCESS }]
        render(
            <StepStatus
                streamRunning={false}
                steps={steps}
            />
        )

        expect(screen.queryByText('Step 1')).not.toBeInTheDocument()
        expect(screen.queryByRole('img', { hidden: true })).not.toBeInTheDocument()
    })

    test('does not render spinner or content when steps is empty', () => {
        render(
            <StepStatus
                streamRunning={true}
                steps={[]}
            />
        )

        expect(screen.queryByText(/Step/)).not.toBeInTheDocument()
        expect(screen.queryByRole('img', { hidden: true })).not.toBeInTheDocument()
    })
})
