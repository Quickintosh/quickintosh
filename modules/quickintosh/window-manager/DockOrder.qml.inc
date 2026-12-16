    function stableOrder(previous, current) {
        return previous.filter(key => current.includes(key)).concat(current.filter(key => !previous.includes(key)))
    }
