import { createTheme } from '@mui/material'

const Roboto = 'Roboto'

// Design Tokens extraídos do Figma
const designTokens = {
    colors: {
        // Cores primitivas - Cinza
        gray: {
            0: '#ffffff',
            50: '#fefefe',
            100: '#f2f2f2',
            200: '#ebebeb',
            300: '#b6b6b7',
            400: '#949495',
            500: '#717172',
            600: '#49494b',
            700: '#2d2d2f'
        },
        // Cores primitivas - Azul
        blue: {
            50: '#4460F1',
            100: '#f2f7ff',
            200: '#e0ebff',
            300: '#8eb6ff',
            400: '#5a93f8',
            500: '#3a71c7',
            600: '#1c519b',
            700: '#0d264a'
        },
        // Cores primitivas - Verde
        green: {
            100: '#ebfaf3',
            200: '#cff4e2',
            300: '#68c99a',
            400: '#55a37d',
            500: '#407c5f',
            600: '#2a513e',
            700: '#172b21'
        },
        // Cores primitivas - Amarelo
        yellow: {
            100: '#fff7da',
            200: '#ffeba3',
            300: '#ffc72e',
            400: '#eaac00',
            500: '#b78f00',
            600: '#5c4700',
            700: '#302600'
        },
        // Cores primitivas - Vermelho
        red: {
            100: '#fcf6f6',
            200: '#f7e7e7',
            300: '#e0a8a8',
            400: '#d17d7d',
            500: '#c04b4b',
            600: '#950f0f',
            700: '#530808'
        },
        // Cores primitivas - Roxo
        purple: {
            100: '#fbf4ff',
            200: '#f4e5fe',
            300: '#d7a0fb',
            400: '#c372f0',
            500: '#ac44c3',
            600: '#880080',
            700: '#4d0047'
        },
        // Cores TCU
        tcu: {
            green: '#008237',
            yellow: '#ffcc00',
            blue: '#2b2171'
        },
        // Alpha colors
        alpha: {
            gray10: '#2d2d2f1a',
            gray20: '#2d2d2f33',
            gray40: '#2d2d2f66',
            gray64: '#2d2d2fa3'
        }
    },
    shadows: {
        elevation1: '0px 4px 8px rgba(45, 45, 47, 0.1)',
        elevation2: '0px 8px 24px rgba(45, 45, 47, 0.2)',
        elevation3: '0px 16px 32px rgba(45, 45, 47, 0.2)',
        elevation4: '0px 0px 48px rgba(45, 45, 47, 0.4)'
    },
    typography: {
        fontFamily: 'Roboto',
        fontSize: {
            nano: 10,
            xxs: 12,
            xs: 14,
            sm: 16,
            md: 18,
            lg: 20,
            xl: 24,
            xxl: 32,
            xxxl: 40
        },
        fontWeight: {
            light: 300,
            regular: 400,
            medium: 500,
            semibold: 600,
            bold: 700
        },
        lineHeight: {
            xxs: 14,
            xs: 16,
            sm: 18,
            md: 20,
            lg: 24,
            xl: 28,
            xxl: 32
        }
    },
    spacing: {
        quarck: 2,
        nano: 4,
        micro: 8,
        xxxs: 12,
        xxs: 16,
        xs: 24,
        sm: 32,
        md: 40,
        lg: 48
    },
    borderRadius: {
        none: 0,
        xxs: 4,
        xs: 6,
        sm: 8,
        md: 16,
        lg: 24,
        rounded: 100
    }
}

export const theme = createTheme({
    palette: {
        primary: {
            main: designTokens.colors.blue[50], // #4460F1
            light: designTokens.colors.blue[300], // #8eb6ff
            dark: designTokens.colors.blue[600] // #1c519b
        },
        secondary: {
            main: designTokens.colors.gray[700], // #2d2d2f
            light: designTokens.colors.gray[400], // #949495
            dark: designTokens.colors.gray[700] // #2d2d2f
        },
        error: {
            main: designTokens.colors.red[600], // #950f0f
            light: designTokens.colors.red[200], // #f7e7e7
            dark: designTokens.colors.red[700] // #530808
        },
        warning: {
            main: designTokens.colors.yellow[500], // #b78f00
            light: designTokens.colors.yellow[200], // #ffeba3
            dark: designTokens.colors.yellow[600] // #5c4700
        },
        info: {
            main: designTokens.colors.blue[500], // #3a71c7
            light: designTokens.colors.blue[200], // #e0ebff
            dark: designTokens.colors.blue[600] // #1c519b
        },
        success: {
            main: designTokens.colors.green[600], // #2a513e
            light: designTokens.colors.green[200], // #cff4e2
            dark: designTokens.colors.green[700] // #172b21
        },
        grey: designTokens.colors.gray,
        tonalOffset: 0.2,
        text: {
            primary: designTokens.colors.gray[700], // #2d2d2f
            secondary: designTokens.colors.gray[600], // #49494b
            disabled: designTokens.colors.gray[400] // #949495
        },
        common: { black: '#000', white: '#FFF' },
        contrastThreshold: 3,
        divider: designTokens.colors.gray[200], // #ebebeb
        background: {
            paper: designTokens.colors.gray[50], // #fefefe
            default: designTokens.colors.gray[0] // #ffffff
        },
        action: {
            active: designTokens.colors.gray[600],
            hover: designTokens.colors.blue[200],
            hoverOpacity: 0.04,
            selected: designTokens.colors.blue[200],
            selectedOpacity: 0.08,
            disabled: designTokens.colors.gray[400],
            disabledBackground: designTokens.colors.alpha.gray10,
            disabledOpacity: 0.38,
            focus: designTokens.colors.alpha.gray20,
            focusOpacity: 0.12,
            activatedOpacity: 0.12
        }
    },
    shape: { borderRadius: designTokens.borderRadius.xs }, // 6px
    shadows: [
        'none',
        designTokens.shadows.elevation1,
        designTokens.shadows.elevation2,
        designTokens.shadows.elevation3,
        designTokens.shadows.elevation4,
        '0px 3px 5px -1px rgba(0, 0, 0, 0.2), 0px 5px 8px 0px rgba(0, 0, 0, 0.14), 0px 1px 14px 0px rgba(0, 0, 0, 0.12)',
        '0px 3px 5px -1px rgba(0, 0, 0, 0.2), 0px 6px 10px 0px rgba(0, 0, 0, 0.14), 0px 1px 18px 0px rgba(0, 0, 0, 0.12)',
        '0px 4px 5px -2px rgba(0, 0, 0, 0.2), 0px 7px 10px 1px rgba(0, 0, 0, 0.14), 0px 2px 16px 1px rgba(0, 0, 0, 0.12)',
        '0px 5px 5px -3px rgba(0, 0, 0, 0.2), 0px 8px 10px 1px rgba(0, 0, 0, 0.14), 0px 3px 14px 2px rgba(0, 0, 0, 0.12)',
        '0px 5px 6px -3px rgba(0, 0, 0, 0.2), 0px 9px 12px 1px rgba(0, 0, 0, 0.14), 0px 3px 16px 2px rgba(0, 0, 0, 0.12)',
        '0px 6px 6px -3px rgba(0, 0, 0, 0.2), 0px 10px 14px 1px rgba(0, 0, 0, 0.14), 0px 4px 18px 3px rgba(0, 0, 0, 0.12)',
        '0px 6px 7px -4px rgba(0, 0, 0, 0.2), 0px 11px 15px 1px rgba(0, 0, 0, 0.14), 0px 4px 20px 3px rgba(0, 0, 0, 0.12)',
        '0px 7px 8px -4px rgba(0, 0, 0, 0.2), 0px 12px 17px 2px rgba(0, 0, 0, 0.14), 0px 5px 22px 4px rgba(0, 0, 0, 0.12)',
        '0px 7px 8px -4px rgba(0, 0, 0, 0.2), 0px 13px 19px 2px rgba(0, 0, 0, 0.14), 0px 5px 24px 4px rgba(0, 0, 0, 0.12)',
        '0px 7px 9px -4px rgba(0, 0, 0, 0.2), 0px 14px 21px 2px rgba(0, 0, 0, 0.14), 0px 5px 26px 4px rgba(0, 0, 0, 0.12)',
        '0px 8px 9px -5px rgba(0, 0, 0, 0.2), 0px 15px 22px 2px rgba(0, 0, 0, 0.14), 0px 6px 28px 5px rgba(0, 0, 0, 0.12)',
        '0px 8px 10px -5px rgba(0, 0, 0, 0.2), 0px 16px 24px 2px rgba(0, 0, 0, 0.14), 0px 6px 30px 5px rgba(0, 0, 0, 0.12)',
        '0px 8px 11px -5px rgba(0, 0, 0, 0.2), 0px 17px 26px 2px rgba(0, 0, 0, 0.14), 0px 6px 32px 5px rgba(0, 0, 0, 0.12)',
        '0px 9px 11px -5px rgba(0, 0, 0, 0.2), 0px 18px 28px 2px rgba(0, 0, 0, 0.14), 0px 7px 34px 6px rgba(0, 0, 0, 0.12)',
        '0px 9px 12px -6px rgba(0, 0, 0, 0.2), 0px 19px 29px 2px rgba(0, 0, 0, 0.14), 0px 7px 36px 6px rgba(0, 0, 0, 0.12)',
        '0px 10px 13px -6px rgba(0, 0, 0, 0.2), 0px 20px 31px 3px rgba(0, 0, 0, 0.14), 0px 8px 38px 7px rgba(0, 0, 0, 0.12)',
        '0px 10px 13px -6px rgba(0, 0, 0, 0.2), 0px 21px 33px 3px rgba(0, 0, 0, 0.14), 0px 8px 40px 7px rgba(0, 0, 0, 0.12)',
        '0px 10px 14px -6px rgba(0, 0, 0, 0.2), 0px 22px 35px 3px rgba(0, 0, 0, 0.14), 0px 8px 42px 7px rgba(0, 0, 0, 0.12)',
        '0px 11px 14px -7px rgba(0, 0, 0, 0.2), 0px 23px 36px 3px rgba(0, 0, 0, 0.14), 0px 9px 44px 8px rgba(0, 0, 0, 0.12)',
        '0px 11px 15px -7px rgba(0, 0, 0, 0.2), 0px 24px 38px 3px rgba(0, 0, 0, 0.14), 0px 9px 46px 8px rgba(0, 0, 0, 0.12)'
    ],
    typography: {
        htmlFontSize: 16,
        fontFamily: `"${Roboto}", sans-serif`,
        fontSize: designTokens.typography.fontSize.xs, // 14px
        fontWeightLight: designTokens.typography.fontWeight.light,
        fontWeightRegular: designTokens.typography.fontWeight.regular,
        fontWeightMedium: designTokens.typography.fontWeight.medium,
        fontWeightBold: designTokens.typography.fontWeight.bold,
        h1: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.semibold,
            fontSize: `${designTokens.typography.fontSize.xxxl}px`, // 40px
            lineHeight: designTokens.typography.lineHeight.xxl / designTokens.typography.fontSize.xxxl,
            letterSpacing: '0em'
        },
        h2: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.semibold,
            fontSize: `${designTokens.typography.fontSize.xxl}px`, // 32px
            lineHeight: designTokens.typography.lineHeight.xl / designTokens.typography.fontSize.xxl,
            letterSpacing: '0em'
        },
        h3: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.xl}px`, // 24px
            lineHeight: designTokens.typography.lineHeight.lg / designTokens.typography.fontSize.xl,
            letterSpacing: '0em'
        },
        h4: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.lg}px`, // 20px
            lineHeight: designTokens.typography.lineHeight.md / designTokens.typography.fontSize.lg,
            letterSpacing: '0em'
        },
        h5: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.md}px`, // 18px
            lineHeight: designTokens.typography.lineHeight.sm / designTokens.typography.fontSize.md,
            letterSpacing: '0em'
        },
        h6: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.sm}px`, // 16px
            lineHeight: designTokens.typography.lineHeight.sm / designTokens.typography.fontSize.sm,
            letterSpacing: '0em'
        },
        subtitle1: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.regular,
            fontSize: `${designTokens.typography.fontSize.sm}px`, // 16px
            lineHeight: 1.75,
            letterSpacing: '0em'
        },
        subtitle2: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.xs}px`, // 14px
            lineHeight: 1.57,
            letterSpacing: '0em'
        },
        body1: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.regular,
            fontSize: `${designTokens.typography.fontSize.xs}px`, // 14px
            lineHeight: designTokens.typography.lineHeight.md / designTokens.typography.fontSize.xs,
            letterSpacing: '0em'
        },
        body2: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.regular,
            fontSize: `${designTokens.typography.fontSize.xxs}px`, // 12px
            lineHeight: designTokens.typography.lineHeight.xs / designTokens.typography.fontSize.xxs,
            letterSpacing: '0em'
        },
        button: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.medium,
            fontSize: `${designTokens.typography.fontSize.xs}px`, // 14px
            lineHeight: designTokens.typography.lineHeight.sm / designTokens.typography.fontSize.xs,
            letterSpacing: '0em',
            textTransform: 'none'
        },
        caption: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.regular,
            fontSize: `${designTokens.typography.fontSize.xxs}px`, // 12px
            lineHeight: designTokens.typography.lineHeight.xs / designTokens.typography.fontSize.xxs,
            letterSpacing: '0em'
        },
        overline: {
            fontFamily: `"${Roboto}", sans-serif`,
            fontWeight: designTokens.typography.fontWeight.regular,
            fontSize: `${designTokens.typography.fontSize.xxs}px`, // 12px
            lineHeight: 2.66,
            letterSpacing: '0.08333em',
            textTransform: 'uppercase'
        }
    },
    transitions: {
        duration: {
            complex: 375,
            enteringScreen: 225,
            leavingScreen: 195,
            short: 250,
            shorter: 200,
            shortest: 150,
            standard: 300
        },
        easing: {
            easeIn: 'cubic-bezier(0.4,0, 1, 1)',
            easeInOut: 'cubic-bezier(0.4, 0, 0.2, 1)',
            easeOut: 'cubic-bezier(0.0, 0, 0.2, 1)',
            sharp: 'cubic-bezier(0.4, 0, 0.6, 1)'
        }
    },
    components: {
        MuiButton: {
            styleOverrides: {
                root: {
                    borderRadius: designTokens.borderRadius.sm, // 8px
                    textTransform: 'none',
                    fontWeight: designTokens.typography.fontWeight.medium,
                    fontSize: `${designTokens.typography.fontSize.xs}px`
                },
                sizeLarge: {
                    padding: `${designTokens.spacing.xxxs}px ${designTokens.spacing.xs}px`, // 12px 24px
                    fontSize: `${designTokens.typography.fontSize.md}px` // 18px
                },
                sizeMedium: {
                    padding: `${designTokens.spacing.micro}px ${designTokens.spacing.xxxs}px`, // 8px 12px
                    fontSize: `${designTokens.typography.fontSize.xs}px` // 14px
                },
                sizeSmall: {
                    padding: `${designTokens.spacing.nano}px ${designTokens.spacing.micro}px`, // 4px 8px
                    fontSize: `${designTokens.typography.fontSize.xxs}px` // 12px
                }
            }
        },
        MuiTextField: {
            styleOverrides: {
                root: {
                    '& .MuiOutlinedInput-root': {
                        borderRadius: designTokens.borderRadius.sm, // 8px
                        '& input': {
                            fontSize: `${designTokens.typography.fontSize.xs}px` // 14px
                        }
                    }
                }
            }
        },
        MuiCard: {
            styleOverrides: {
                root: {
                    borderRadius: designTokens.borderRadius.sm, // 8px
                    boxShadow: designTokens.shadows.elevation1
                }
            }
        },
        MuiPaper: {
            styleOverrides: {
                root: {
                    borderRadius: designTokens.borderRadius.sm // 8px
                }
            }
        },
        MuiInputLabel: {
            styleOverrides: {
                root: {
                    '&:not(.MuiInputLabel-shrink)': {
                        top: '50%',
                        transform: 'translate(14px, -50%) scale(1)',
                        lineHeight: 1
                    }
                }
            }
        }
    }
})

// Tema escuro baseado nos tokens dark do Figma
export const darkTheme = createTheme({
    ...theme,
    palette: {
        mode: 'dark',
        primary: {
            main: '#4460F1', // Azul 500 dark
            light: '#deecff', // Azul 600 dark
            dark: '#0044a5' // Azul 200 dark
        },
        secondary: {
            main: '#f9f9f9', // Cinza 700 dark
            light: '#8f8f8f', // Cinza 500 dark
            dark: '#525252' // Cinza 300 dark
        },
        background: {
            default: '#242424', // Cinza 50 dark
            paper: '#2e2e2e' // Cinza 100 dark
        },
        text: {
            primary: '#f9f9f9', // Cinza 700 dark
            secondary: '#c2c2c2', // Cinza 600 dark
            disabled: '#6c6c6c' // Cinza 400 dark
        },
        error: {
            main: '#ff5050', // Vermelho 600 dark
            light: '#ffadad', // Vermelho 700 dark
            dark: '#aa0000' // Vermelho 400 dark
        },
        warning: {
            main: '#b88700', // Amarelo 600 dark
            light: '#fab700', // Amarelo 700 dark
            dark: '#6a4e00' // Amarelo 400 dark
        },
        success: {
            main: '#00a555', // Verde 600 dark
            light: '#00df74', // Verde 700 dark
            dark: '#007d41' // Verde 500 dark
        },
        divider: '#303030' // Cinza 200 dark
    }
})

// Exporta os tokens para uso direto nos componentes
export { designTokens }
