.pragma library

function seconds(minutes, value) {
    return Number(minutes) * 60 + Number(value);
}

function parseLrc(value) {
    var result = [];
    String(value || '').split(/\r?\n/).forEach(function(row) {
        var stamps = [], match, pattern = /\[(\d+):(\d+(?:\.\d+)?)\]/g;
        while ((match = pattern.exec(row)) !== null) stamps.push(seconds(match[1], match[2]));
        if (!stamps.length) return;
        var body = row.replace(/\[[^\]]*\]/g, '').trim();
        var words = [], previous = null, cursor = 0;
        pattern = /<(\d+):(\d+(?:\.\d+)?)>/g;
        while ((match = pattern.exec(body)) !== null) {
            var chunk = body.slice(cursor, match.index);
            if (chunk) words.push({t: previous === null ? stamps[0] : previous, text: chunk});
            previous = seconds(match[1], match[2]);
            cursor = pattern.lastIndex;
        }
        if (previous !== null && body.slice(cursor)) words.push({t: previous, text: body.slice(cursor)});
        var text = body.replace(/<\d+:\d+(?:\.\d+)?>/g, '');
        var ordered = words.every(function(word, index) {
            return isFinite(word.t) && (index === 0 || word.t >= words[index - 1].t);
        });
        stamps.forEach(function(stamp) {
            var line = {t: stamp, text: text};
            // Plain LRC has no known word timing: retain whole-line highlighting.
            if (previous !== null && ordered && words.length) {
                line.words = words.map(function(word) {return {t: word.t + stamp - stamps[0], text: word.text};});
            }
            result.push(line);
        });
    });
    result.sort(function(a, b) {return a.t - b.t;});
    return result;
}

function escaped(text) {
    return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function markup(line, position) {
    if (!line || !line.words || !line.words.length) return escaped(line ? line.text : '');
    return line.words.map(function(word) {
        return '<span style="color:' + (Number(position) + 0.02 >= word.t ? '#ffffff' : '#88888e') + '">' + escaped(word.text) + '</span>';
    }).join('');
}
