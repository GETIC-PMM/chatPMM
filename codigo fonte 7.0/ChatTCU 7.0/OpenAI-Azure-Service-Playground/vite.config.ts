import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tsconfigPaths from 'vite-tsconfig-paths'
import { resolve } from 'path'
import EnvironmentPlugin from 'vite-plugin-environment'
import svgr from 'vite-plugin-svgr'

export default defineConfig({
    plugins: [
        react({ fastRefresh: false } as unknown as any),
        svgr({
            svgrOptions: {
                exportType: 'default',
                ref: true
            }
        }),
        tsconfigPaths(),
        EnvironmentPlugin('all', { prefix: 'REACT_APP_' })
    ],
    resolve: {
        alias: {
            src: resolve(__dirname, './src'),
            // Mock next/navigation para NextStep funcionar
            'next/navigation': resolve(__dirname, './src/__mocks__/next-navigation.ts')
        }
    },
    //  Configuração SSR para NextStep
    ssr: {
        noExternal: ['nextstepjs', 'motion']
    },
    server: {
        port: 3000,
        proxy: {
            '/api': {
                target: process.env.REACT_APP_BACK_ENDPOINT,
                changeOrigin: true
            }
        }
    },
    build: {
        outDir: 'build',
        sourcemap: false
    },
    publicDir: 'public',
    define: {
        define: { 'process.env.NODE_ENV': JSON.stringify(process.env.NODE_ENV) }
    }
})
