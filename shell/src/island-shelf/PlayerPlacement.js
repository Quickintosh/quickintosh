.pragma library

// Convert the source island's Qt-local geometry to compositor logical units.
// This also handles application scaling independently of output buffer scaling.
function plan(anchor, monitor, preferredWidth, preferredHeight) {
    if (!monitor) return null;
    const outputScale = Number(monitor.scale) || 1;
    const rotated = Number(monitor.transform || 0) % 2 !== 0;
    const screenWidth = Number(rotated ? monitor.height : monitor.width) / outputScale;
    const screenHeight = Number(rotated ? monitor.width : monitor.height) / outputScale;
    const originX = Number(monitor.x) || 0, originY = Number(monitor.y) || 0;
    const reserved = monitor.reserved || [0, 0, 0, 0];
    const left = originX + (Number(reserved[0]) || 0), top = originY + (Number(reserved[1]) || 0);
    const right = originX + screenWidth - (Number(reserved[2]) || 0);
    const bottom = originY + screenHeight - (Number(reserved[3]) || 0);
    const source = anchor && anchor.screen === monitor.name ? anchor : null;
    const scale = source && source.screenWidth > 0 ? screenWidth / source.screenWidth : 1;
    const centre = source ? originX + (source.x + source.width / 2) * scale : (left + right) / 2;
    const islandBottom = source ? originY + source.bottom * scale : top + 30 * scale;
    const y = Math.ceil(Math.max(top, islandBottom + 16 * scale));
    const width = Math.max(1, Math.floor(Math.min(preferredWidth * scale, right - left)));
    const height = Math.floor(Math.min(preferredHeight * scale, bottom - y));
    return {x: Math.round(Math.max(left, Math.min(right - width, centre - width / 2))), y: y,
        width: width, height: Math.max(1, height), scale: scale, fits: height >= 1,
        islandBottom: islandBottom, gap: 16 * scale, usable: {left: left, top: top, right: right, bottom: bottom}};
}
