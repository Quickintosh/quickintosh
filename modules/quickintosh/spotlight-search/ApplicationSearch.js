// Qt's sort may reorder ties. Keep the exact candidate sequence and comparator,
// and compute each match's name, position and usage only once per query.
function matches(entries, needle, usage, limit) {
    const found = [];
    for (let i = 0; i < entries.length; ++i) {
        const entry = entries[i];
        const name = entry.name;
        const offset = name.toLowerCase().indexOf(needle);
        if (offset >= 0)
            found.push({entry, name, offset, count: usage ? usage[name] || 0 : 0});
    }
    found.sort(function(a, b) {
        if (a.count !== b.count) return b.count - a.count;
        return a.offset !== b.offset ? a.offset - b.offset : a.name.localeCompare(b.name);
    });
    return found.slice(0, limit).map(item => item.entry);
}
