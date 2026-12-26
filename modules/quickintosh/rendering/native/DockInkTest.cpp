#include "DockInk.h"
#include <QPainter>

int main() {
    DockInk ink;
    QImage image(128,128,QImage::Format_RGBA8888);
    image.fill(Qt::transparent);
    if (ink.bounds(image)!=QRectF(0,0,1,1)) return 1;
    QPainter p(&image);
    p.fillRect(0,0,128,128,QColor(0,0,0,40));
    p.fillRect(8,8,112,112,Qt::white);
    p.fillRect(3,40,122,2,Qt::white);
    p.end();
    if (ink.bounds(image)!=QRectF(8./128,8./128,112./128,112./128)) return 2;
    image.fill(Qt::transparent);
    p.begin(&image);
    p.fillRect(30,23,72,46,Qt::white);
    p.end();
    if (ink.bounds(image)!=QRectF(30./128,23./128,72./128,46./128)) return 3;
    // Same fixture with a translucent plate behind the opaque content.
    p.begin(&image);
    p.setCompositionMode(QPainter::CompositionMode_DestinationOver);
    p.fillRect(8,8,112,112,QColor(0,0,0,76));
    p.end();
    if (ink.bounds(image,true)!=QRectF(8./128,8./128,112./128,112./128)) return 4;
    if (ink.bounds(image,false)!=QRectF(30./128,23./128,72./128,46./128)) return 5;
}
