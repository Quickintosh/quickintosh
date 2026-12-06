.pragma library
// Persistent summaries must not consume the slot needed by a new local alert.
function choose(items) {
 const list=Array.isArray(items) ? items.filter(Boolean):[];
 const alert=list.find(item=>String(item.id || '').startsWith('stock-alert-') || String(item.id || '').startsWith('sale-event-'));
 return alert || list.find(item=>!['stock-ticker','sales-ticker'].includes(item.id)) || list[0] || null;
}
