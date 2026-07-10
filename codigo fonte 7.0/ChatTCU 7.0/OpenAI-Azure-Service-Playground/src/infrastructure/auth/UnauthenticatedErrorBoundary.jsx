import Snackbar from '@mui/material/Snackbar'
import PropTypes from 'prop-types'
import React from 'react'
import { linkLogin } from '../../infrastructure/api'
import { Environment, InTeamsContext } from '../../context/AppContext'

class UnauthenticatedErrorBoundary extends React.Component {
    constructor(props) {
        super(props)
        this.state = { error: null }
    }

    static getDerivedStateFromError(error) {
        return { error: error?.response?.status }
    }

    componentDidCatch(error, errorInfo) {
        console.error(error)
        console.error(errorInfo)
    }

    gerarLinkLogin() {
        linkLogin(window.location.origin, encodeURIComponent(window.location.pathname)).then(
            linkLogin => (window.location.href = linkLogin)
        )
    }

    render() {
        const { env } = this.context
        const inTeams = env === Environment.Teams ? true : false

        if (inTeams === true) {
            window.location.reload()
            return null
        } else {
            const errorCode = Number(this.state.error)

            if (errorCode === 401) {
                this.gerarLinkLogin()
                return (
                    <Snackbar
                        open={true}
                        message='Usuário não autenticado. Redirecionando para tela de login...'
                    />
                )
            } else if (errorCode === 403) {
                return (
                    <Snackbar
                        open={true}
                        message='Usuário Sem permissão para realizar operação'
                    />
                )
            } else {
                return this.props.children
            }
        }
    }
}

UnauthenticatedErrorBoundary.contextType = InTeamsContext

UnauthenticatedErrorBoundary.propTypes = {
    children: PropTypes.node
}

export default UnauthenticatedErrorBoundary
