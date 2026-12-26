.pragma library

// Higher binding powers consume their operands first. Juxtaposition binds
// more tightly than division, so 1/2(3+4) is interpreted as 1/(2*7).
const power = { "+": 1, "-": 1, "*": 2, "/": 2, "^": 4 }
const symbols = new Map([["pi", Math.PI], ["tau", 2 * Math.PI],
                         ["phi", (1 + Math.sqrt(5)) / 2], ["e", Math.E]])
const functions = new Map()
for (const name of "sqrt cbrt abs sin cos tan asin acos atan sinh cosh tanh log2 exp floor ceil round sign min max pow atan2 hypot".split(" "))
    functions.set(name, Math[name])
functions.set("ln", Math.log)
functions.set("log", Math.log10)

function product(n) {
    if (n < 0 || Math.floor(n) !== n)
        throw new Error("La factorielle n'est définie que pour les entiers positifs")
    if (n > 170) throw new Error("Nombre trop grand pour la factorielle")
    let total = 1
    for (let factor = 2; factor <= n; ++factor) total *= factor
    return total
}

function scan(source) {
    const parts = source.match(/[\d.]+(?:[eE][+-]?\d+|[eE][+-])?|[A-Za-z_]\w*|[^ \t]/g) || []
    for (let i = 0; i < parts.length; ++i) {
        const token = parts[i]
        if (/^[\d.]/.test(token)) {
            if (token.indexOf(".") !== token.lastIndexOf("."))
                throw new Error("Nombre invalide : " + token)
            parts[i] = parseFloat(token)
        } else if (/^[A-Za-z_]/.test(token)) parts[i] = token.toLowerCase()
        else if (token === "×") parts[i] = "*"
        else if (token === "÷") parts[i] = "/"
        else if (!"+-*/^%!(),".includes(token))
            throw new Error("Caractère non reconnu : '" + token + "'")
    }
    return parts
}

function compute(parts) {
    let cursor = 0
    function close() {
        if (parts[cursor++] !== ")") throw new Error("Parenthèse fermante manquante")
    }
    function atom() {
        const head = parts[cursor++]
        if (head === undefined) throw new Error("Expression incomplète")
        if (typeof head === "number") return head
        if (head === "-" || head === "+") return (head === "-" ? -1 : 1) * expression(4)
        if (head === "(") {
            const grouped = expression(1)
            close()
            return grouped
        }
        if (!/^[a-z_]/.test(head)) throw new Error("Expression invalide près de '" + head + "'")
        const fn = functions.get(head)
        if (parts[cursor] !== "(") {
            if (symbols.has(head)) return symbols.get(head)
            if (fn) throw new Error("'" + head + "' est une fonction, utilisez " + head + "(...)")
            throw new Error("Symbole inconnu : '" + head + "'")
        }
        const args = []
        do {
            ++cursor
            args.push(expression(1))
        } while (parts[cursor] === ",")
        close()
        if (!fn) throw new Error("Fonction inconnue : " + head)
        return fn.apply(null, args)
    }

    function expression(minimum) {
        let value = atom()
        while (cursor < parts.length) {
            const op = parts[cursor]
            if (op === "," || op === ")") break
            if (op === "!" || op === "%") {
                ++cursor
                value = op === "!" ? product(value) : value / 100
                continue
            }
            const implicit = typeof op === "number" || op === "(" || /^[a-z_]/.test(op)
            const rank = implicit ? 3 : power[op]
            if (rank < minimum) break
            if (!implicit) ++cursor
            const next = expression(op === "^" ? rank : rank + 1)
            switch (op) {
            case "+": value += next; break
            case "-": value -= next; break
            case "^": value = Math.pow(value, next); break
            case "/":
                if (next === 0) throw new Error("Division par zéro")
                value /= next
                break
            default: value *= next
            }
        }
        return value
    }

    if (!parts.length) throw new Error("Expression vide")
    const value = expression(1)
    if (cursor !== parts.length)
        throw new Error("Caractères inattendus après l'expression : '" + parts[cursor] + "'")
    return value
}

function evaluate(source) {
    try {
        const value = compute(scan(source))
        if (Number.isNaN(value)) throw new Error("Résultat indéfini")
        let display
        if (!Number.isFinite(value)) display = value < 0 ? "-∞" : "∞"
        else if (Number.isInteger(value) && Math.abs(value) < 1e15) display = String(value)
        else display = value.toPrecision(12).replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "")
        return {ok: true, value, display}
    } catch (error) {
        return {ok: false, error: error.message}
    }
}
