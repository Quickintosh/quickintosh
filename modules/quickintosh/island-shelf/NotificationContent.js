.pragma library

function plain(value) {
    return String(value == null ? '' : value)
        .replace(/<br\s*\/?\s*>/gi, '\n')
        .replace(/<\/(?:p|div|li)>/gi, '\n')
        .replace(/<\/?[a-z][^>]*>/gi, '')
        .replace(/&(?:amp|lt|gt|quot|apos|nbsp);/g, function(entity) {
            return ({'&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&apos;':"'",'&nbsp;':' '})[entity];
        })
        .replace(/&#(x[0-9a-f]+|[0-9]+);/gi, function(entity, code) {
            const point = code[0].toLowerCase() === 'x' ? parseInt(code.slice(1),16) : parseInt(code,10);
            return point > 0 && point <= 0x10ffff ? String.fromCodePoint(point) : '';
        })
        .replace(/\r\n?/g, '\n').replace(/[\t ]+\n/g, '\n')
        .replace(/\n{3,}/g, '\n\n').trim();
}

function initials(value) {
    return String(value || '').split(/\s+/).map(function(word) {
        const match=word.match(/[0-9A-Za-z\u00c0-\u1fff\u2c00-\ud7ff\uf900-\ufaff]/);
        return match ? match[0] : '';
    }).filter(function(letter){return letter!==''}).slice(0,2).join('').toUpperCase();
}

function normalize(notice) {
    notice = notice || {};
    const app = plain(notice.appName || notice.app || '');
    const title = plain(notice.title || notice.summary || '') || app || 'Notification';
    const image = String(notice.image || '').trim();
    const role = String(notice.imageRole || '').toLowerCase();
    const explicitAttachment = notice.attachment || role === 'attachment' || role === 'image';
    // Notification image hints commonly carry contact portraits, including
    // web apps whose appName is the sender. Only explicit attachments expand.
    const messenger = !/^(files|finder|screenshot|camera)$/i.test(app);
    const avatar = String(notice.avatar || (!explicitAttachment && (role === 'avatar' || messenger) ? image : '')).trim();
    return {
        title:title, label:title, subtitle:plain(notice.body), appName:app,
        initials:initials(title) || initials(app) || 'N',
        avatar:avatar, image:String(notice.attachment || (explicitAttachment ? image : avatar === image ? '' : image)).trim(),
        count:Math.max(1,Number(notice.count) || 1),
        messages:(notice.messages || notice.msgs || []).map(plain).filter(Boolean).slice(-3),
        canReply:notice.canReply === true, time:plain(notice.time || '')
    };
}
