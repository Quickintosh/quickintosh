#pragma once
#include <QImage>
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
        int left=image.width(), top=image.height(), right=-1, bottom=-1;
        for (int y=0; y<image.height(); ++y) {
            const auto *line = reinterpret_cast<const QRgb *>(image.constScanLine(y));
            for (int x=0; x<image.width(); ++x) {
                if (qAlpha(line[x]) < 96) continue;
                left=qMin(left,x);
                right=qMax(right,x);
                top=qMin(top,y);
                bottom=y;
            }
        }
        if (right<left || bottom<top) return {0,0,1,1};
        return {qreal(left)/image.width(), qreal(top)/image.height(),
                qreal(right-left+1)/image.width(), qreal(bottom-top+1)/image.height()};
    }
};
