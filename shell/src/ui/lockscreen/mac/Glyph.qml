import QtQuick

Canvas {
    id: gl
    property string kind: ""
    property color color: "white"
    width: 18; height: 18
    antialiasing: true
    onKindChanged: requestPaint()
    onColorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaint: {
        var ctx = getContext("2d");
        ctx.reset();
        var s = Math.min(width, height) / 18;
        ctx.scale(s, s);
        ctx.strokeStyle = color;
        ctx.fillStyle = color;
        ctx.lineWidth = 1.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        var PI = Math.PI;
        function circ(x, y, r) { ctx.beginPath(); ctx.arc(x, y, r, 0, PI * 2); }
        function line(x1, y1, x2, y2) { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); }
        function rpoly(p, r) {
            var n = p.length / 2;
            ctx.beginPath();
            ctx.moveTo((p[0] + p[2 * (n - 1)]) / 2, (p[1] + p[2 * (n - 1) + 1]) / 2);
            for (var q = 0; q < n; q++) {
                var x = p[2 * q], y = p[2 * q + 1];
                var nx = p[2 * ((q + 1) % n)], ny = p[2 * ((q + 1) % n) + 1];
                ctx.arcTo(x, y, (x + nx) / 2, (y + ny) / 2, r);
            }
            ctx.closePath(); ctx.fill();
        }
        function rrect(x, y, w, h, r) {
            ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.arcTo(x + w, y, x + w, y + r, r);
            ctx.lineTo(x + w, y + h - r); ctx.arcTo(x + w, y + h, x + w - r, y + h, r);
            ctx.lineTo(x + r, y + h); ctx.arcTo(x, y + h, x, y + h - r, r);
            ctx.lineTo(x, y + r); ctx.arcTo(x, y, x + r, y, r); ctx.closePath();
        }
        if (kind === "play") {
            rpoly([5, 3.2, 15, 9, 5, 14.8], 0.8);
        } else if (kind === "pause") {
            rrect(4.2, 3.4, 3.4, 11.2, 0.7); ctx.fill();
            rrect(10.4, 3.4, 3.4, 11.2, 0.7); ctx.fill();
        } else if (kind === "next") {
            rpoly([1.8, 4, 8.6, 9, 1.8, 14], 0.6);
            rpoly([9.4, 4, 16.2, 9, 9.4, 14], 0.6);
        } else if (kind === "prev") {
            rpoly([16.2, 4, 9.4, 9, 16.2, 14], 0.6);
            rpoly([8.6, 4, 1.8, 9, 8.6, 14], 0.6);
        } else if (kind === "note") {
            line(7, 12.5, 7, 3.5); line(7, 3.5, 14, 2.2); line(14, 2.2, 14, 11);
            circ(5.2, 13, 2); ctx.fill();
            circ(12.2, 11.6, 2); ctx.fill();
        }
    }
}
