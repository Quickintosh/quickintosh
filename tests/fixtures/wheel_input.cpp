// Test-only Qt input sender. It cannot deliver to the host session.
#include <QtCore/QCoreApplication>
#include <QtCore/QPointer>
#include <QtCore/QThread>
#include <QtGui/QInputMethodEvent>
#include <QtGui/QPointingDevice>
#include <QtGui/QWheelEvent>
#include <QtQml/QQmlExtensionPlugin>
#include <QtQml/qqml.h>
#include <QtQuick/QQuickItem>
#include <QtQuick/QQuickWindow>
class WheelInput : public QObject {
 Q_OBJECT
 QPointingDevice pad{"Private review touchpad", 99117, QInputDevice::DeviceType::TouchPad,
  QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position | QInputDevice::Capability::Scroll | QInputDevice::Capability::PixelScroll, 2, 0};
public:
 Q_INVOKABLE bool send(QQuickItem *item, double x, double y, int delta, bool control, bool touchpad) {
  if (!qEnvironmentVariable("XDG_RUNTIME_DIR").startsWith("/tmp/") || !item || !item->window()) return false;
  const QPointF position=item->mapToScene({x,y});
  const QPointF global=item->window()->mapToGlobal(position.toPoint());
  if (touchpad) {
   QWheelEvent begin(position,global,QPoint(),QPoint(),Qt::NoButton,control ? Qt::ControlModifier : Qt::NoModifier,
    Qt::ScrollBegin,false,Qt::MouseEventSynthesizedByApplication,&pad);
   QCoreApplication::sendEvent(item->window(),&begin);
  }
  QWheelEvent event(position, global, touchpad ? QPoint(0,delta) : QPoint(), touchpad ? QPoint() : QPoint(0,delta),
   Qt::NoButton, control ? Qt::ControlModifier : Qt::NoModifier, touchpad ? Qt::ScrollUpdate : Qt::NoScrollPhase,
   false, Qt::MouseEventSynthesizedByApplication, touchpad ? &pad : QPointingDevice::primaryPointingDevice());
  const bool sent=QCoreApplication::sendEvent(item->window(), &event);
  if (touchpad) {
   QWheelEvent end(position,global,QPoint(),QPoint(),Qt::NoButton,control ? Qt::ControlModifier : Qt::NoModifier,
    Qt::ScrollEnd,false,Qt::MouseEventSynthesizedByApplication,&pad);
   QCoreApplication::sendEvent(item->window(),&end);
  }
  return sent;
 }

 Q_INVOKABLE bool sendGesture(QQuickItem *item, double x, double y, int delta, int updates, int delayMs) {
  if (!qEnvironmentVariable("XDG_RUNTIME_DIR").startsWith("/tmp/") || !item || !item->window() || updates<1 || updates>8 || delayMs<0 || delayMs>200) return false;
  QPointer<QQuickWindow> window=item->window();
  const QPointF position=item->mapToScene({x,y}), global=window->mapToGlobal(position.toPoint());
  QWheelEvent begin(position,global,QPoint(),QPoint(),Qt::NoButton,Qt::NoModifier,Qt::ScrollBegin,false,Qt::MouseEventSynthesizedByApplication,&pad);
  QCoreApplication::sendEvent(window,&begin);
  for (int i=0;i<updates && window;++i) {
   if(i && delayMs) QThread::msleep(delayMs);
   QWheelEvent update(position,global,QPoint(0,delta),QPoint(),Qt::NoButton,Qt::NoModifier,Qt::ScrollUpdate,false,Qt::MouseEventSynthesizedByApplication,&pad);
   QCoreApplication::sendEvent(window,&update);
  }
  if(!window)return false;
  QWheelEvent end(position,global,QPoint(),QPoint(),Qt::NoButton,Qt::NoModifier,Qt::ScrollEnd,false,Qt::MouseEventSynthesizedByApplication,&pad);
  return QCoreApplication::sendEvent(window,&end);
 }

};
class TextInputEvents : public QObject {
 Q_OBJECT
public:
 Q_INVOKABLE void compose(QQuickItem *item, const QString &preedit, const QString &commit) {
  if (!qEnvironmentVariable("XDG_RUNTIME_DIR").startsWith("/tmp/") || !item || !item->hasActiveFocus()) return;
  QInputMethodEvent event(preedit, {});
  if (!commit.isEmpty()) event.setCommitString(commit);
  QCoreApplication::sendEvent(item, &event);
 }
};
class WheelInputPlugin : public QQmlExtensionPlugin {
 Q_OBJECT
 Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
 void registerTypes(const char *uri) override {
  qmlRegisterType<WheelInput>(uri,1,0,"WheelInput");
  qmlRegisterType<TextInputEvents>(uri,1,0,"TextInputEvents");
 }
};
#include "wheel-input.moc"
