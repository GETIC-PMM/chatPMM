import React from 'react'
import { render, screen } from '@testing-library/react'
import DotsLoader from '../../../components/dots-loader/DotsLoader'
import '@testing-library/jest-dom/extend-expect'

describe('<DotsLoader />', () => {
    it('renders the loader correctly', () => {
        render(<DotsLoader />)

        const loaderContainer = document.querySelector('.dots-loader')
        expect(loaderContainer).toBeInTheDocument()

        const lottieAnimation = screen.getByTestId('lottie-animation')
        expect(lottieAnimation).toBeInTheDocument()
    })
})
