// jest-dom adds custom jest matchers for asserting on DOM nodes.
// allows you to do things like:
// expect(element).toHaveTextContent(/react/i)
// learn more: https://github.com/testing-library/jest-dom
import 'whatwg-fetch'
import '@testing-library/jest-dom'
import { webcrypto } from 'crypto'
import { TextDecoder, TextEncoder } from 'util'
import React from 'react'

Object.defineProperty(global, 'crypto', {
    value: {
        subtle: webcrypto.subtle,
        getRandomValues: (arr: Uint8Array) => {
            if (arr === null) {
                throw new TypeError("The provided value is not of type '(ArrayBufferView or null)'")
            }
            return webcrypto.getRandomValues(arr)
        }
    },
    configurable: true
})

// Garante compatibilidade com Node (Jest) que não possui TextDecoder nativo
global.TextDecoder = TextDecoder as any
global.TextEncoder = TextEncoder as any

// Mock do lottie-react para evitar erros de Canvas no ambiente de teste
jest.mock('lottie-react', () => {
    return function Lottie() {
        return React.createElement('div', { 'data-testid': 'lottie-animation' })
    }
})
