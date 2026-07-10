import _ from 'lodash'
import PropTypes from 'prop-types'

function Separator(props) {
    return (
        <div
            style={{
                position: 'absolute',
                height: '100%',
                transform: `rotate(${props.turns}turn)`
            }}>
            <div style={props.style} />
        </div>
    )
}

Separator.propTypes = {
    turns: PropTypes.number.isRequired,
    style: PropTypes.object
}

function RadialSeparators(props) {
    const turns = 1 / props.count
    return _.range(props.count).map(index => (
        // eslint-disable-next-line react/jsx-key
        <Separator
            key={`separator-${index}`}
            turns={index * turns}
            style={props.style}
        />
    ))
}

RadialSeparators.propTypes = {
    count: PropTypes.number.isRequired,
    style: PropTypes.object
}

export default RadialSeparators
