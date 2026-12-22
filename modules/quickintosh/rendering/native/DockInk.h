#pragma once
#include <QImage>
#include <QVector>
#include <QObject>
#include <QRectF>
#include <QtQml/qqmlregistration.h>

// Measure the rendered icon, including theme and image-provider results.
// Ignore soft shadows. Never crop the artwork or stretch a non-square logo.
class DockInk : public QObject {
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON
public:
    Q_INVOKABLE QRectF bounds(const QImage &source) const {
        const auto image = source.convertToFormat(QImage::Format_ARGB32_Premultiplied);
        QVector<int> columns(image.width()), rows(image.height());
        int left=image.width(), top=image.height(), right=-1, bottom=-1;
        for (int y=0; y<image.height(); ++y) {
            const auto *line = reinterpret_cast<const QRgb *>(image.constScanLine(y));
            for (int x=0; x<image.width(); ++x) {
                if (qAlpha(line[x]) < 96) continue;
                ++columns[x];
                ++rows[y];
                left=qMin(left,x);
                right=qMax(right,x);
                top=qMin(top,y);
                bottom=y;
            }
        }
        if (right<left || bottom<top) return {0,0,1,1};
        // Some square tiles have thin decorative elements outside the plate.
        // Align the plate only when the dense core is square and nearly full.
        const int span = qMax(right-left+1,bottom-top+1);
        int l=left, r=right, t=top, b=bottom;
        while (l<r && columns[l]*3<span) ++l;
        while (r>l && columns[r]*3<span) --r;
        while (t<b && rows[t]*3<span) ++t;
        while (b>t && rows[b]*3<span) --b;
        if (qAbs((r-l)-(b-t))<=2 && qMin(r-l+1,b-t+1)>=span*.9) {
            left=l; right=r; top=t; bottom=b;
        }
        return {qreal(left)/image.width(), qreal(top)/image.height(),
                qreal(right-left+1)/image.width(), qreal(bottom-top+1)/image.height()};
    }
};
