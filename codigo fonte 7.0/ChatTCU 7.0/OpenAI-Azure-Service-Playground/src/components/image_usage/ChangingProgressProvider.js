import React from 'react'
import PropTypes from 'prop-types'

class ChangingProgressProvider extends React.Component {
    constructor(props) {
        super(props)
        this.state = {
            valuesIndex: 0
        }
    }

    componentDidMount() {
        setInterval(() => {
            this.setState(prevState => ({
                valuesIndex: (prevState.valuesIndex + 1) % this.props.values.length
            }))
        }, this.props.interval)
    }

    render() {
        return this.props.children(this.props.values[this.state.valuesIndex])
    }
}

ChangingProgressProvider.defaultProps = {
    interval: 1000
}

ChangingProgressProvider.propTypes = {
    values: PropTypes.array.isRequired,
    children: PropTypes.func.isRequired,
    interval: PropTypes.number
}

export default ChangingProgressProvider
