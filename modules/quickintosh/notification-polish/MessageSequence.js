// Idempotent rendering preserves intentional repeated messages in the source.
function tail(messages, fallback) {
    return (messages && messages.length ? Array.from(messages) : [fallback || '']).slice(-3);
}
function unchanged(current, next) {
    return current.length === next.length && current.every((value, index) => value === next[index]);
}
function merge(messages, body, replacement) {
    const next = Array.from(messages || []);
    if (replacement && next.length) next[next.length - 1] = body;
    else next.push(body);
    return next.slice(-3);
}
