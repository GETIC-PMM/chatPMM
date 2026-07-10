import React from 'react'
import { render, screen } from '@testing-library/react'
import CustomRoutes from '../../../../src/infrastructure/routes/CustomRoutes'

jest.mock('react-markdown', () => {
    return jest.fn(() => <div>Mocked Markdown</div>)
})
jest.mock('remark-gfm', () => {
    return {}
})

describe('CustomRoutes Component', () => {
    test('should render NotFound page for unknown route', () => {
        window.history.pushState({}, 'Unknown Page', '/unknown-route')
        render(<CustomRoutes />)
        expect(screen.getByText(/404/i)).toBeInTheDocument()
    })
})
