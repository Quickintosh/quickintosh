#include "FramePacer.h"
#include <QGuiApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <QDateTime>
#include <QElapsedTimer>
#include <QDebug>
#include <QChronoTimer>
#include <QQuickWindow>
#include <algorithm>
#include <cstdio>
#include <cstdlib>

// Compare the optimized receiver against its previous implementation. No
// sockets, compositor, user windows or clocks of the user's session are used.
struct FramePacerGeometryTest {
 static void reference(FramePacer& p,const QByteArray& bytes,bool fromFrame){
  if(!fromFrame && p.frameSynchronized())return;
  const auto object=QJsonDocument::fromJson(bytes).object();
  const bool valid=object.value("supported").toBool() && object.value("windows").isObject();
  if(!valid && fromFrame)return;
  const auto now=QDateTime::currentMSecsSinceEpoch();
  const bool wasSynchronized=p.frameSynchronized();if(valid && fromFrame)p.lastFramePacket=now;
  p.nativeAnimating=valid && object.value("animating").toBool();if(valid)p.reportedRefresh=object.value("refreshHz").toDouble();p.updateGeometryTimer();
  if(fromFrame && p.nativeAnimating && p.geometryLimit>0 && now-p.lastGeometryDelivery<1000.0/p.geometryLimit-.5)return;
  const auto next=valid ? object.value("windows").toObject().toVariantMap():QVariantMap{};
  if(p.hasGeometry!=valid || next!=p.renderedGeometry || wasSynchronized!=p.frameSynchronized()){
   p.hasGeometry=valid;p.renderedGeometry=next;p.lastGeometryDelivery=now;emit p.geometryChanged();
  }
  if(!valid)p.nextGeometryAttempt=now+2000;
 }
 static QByteArray packet(int x=0,bool animating=false,int count=3){
  QJsonObject windows;
  for(int i=0;i<count;++i)windows.insert(QString::number(i),QJsonObject{{"x",x+i*300},{"y",32},{"w",300},{"h",700},{"opacity",1.0},{"workspace",1},{"hidden",false}});
  return QJsonDocument(QJsonObject{{"supported",true},{"windows",windows},{"animating",animating},{"refreshHz",60.0}}).toJson(QJsonDocument::Compact);
 }
 static void require(bool value,const char* what){if(!value){std::fprintf(stderr,"%s\n",what);std::exit(1);}}
 static void run(){
  FramePacer referencePacer,candidate;int referenceSignals=0,candidateSignals=0;
  QObject::connect(&referencePacer,&FramePacer::geometryChanged,[&]{++referenceSignals;});
  QObject::connect(&candidate,&FramePacer::geometryChanged,[&]{++candidateSignals;});
  int events=0;
  auto compare=[&]{
   require(referencePacer.geometry()==candidate.geometry(),"geometry differs");
   require(referencePacer.geometryAvailable()==candidate.geometryAvailable(),"availability differs");
   require(referencePacer.frameSynchronized()==candidate.frameSynchronized(),"heartbeat differs");
   require(referencePacer.nativeAnimating==candidate.nativeAnimating,"animation policy differs");
   require(referencePacer.reportedRefresh==candidate.reportedRefresh,"refresh policy differs");
   require(referencePacer.motionTimer->isActive()==candidate.motionTimer->isActive(),"timer state differs");
   require(referenceSignals==candidateSignals,"notification count differs");
  };
  auto deliver=[&](const QByteArray& bytes,bool frame=true){reference(referencePacer,bytes,frame);candidate.consumeGeometry(bytes,frame);compare();++events;};
  auto stale=[&]{referencePacer.lastFramePacket=candidate.lastFramePacket=QDateTime::currentMSecsSinceEpoch()-2000;};
  const auto still=packet();deliver(still);
  for(int i=0;i<10000;++i)deliver(still);
  // Identical heartbeats renew liveness, including after a stalled source.
  stale();deliver(still);
  require(candidate.frameSynchronized(),"same frame did not restore liveness");
  for(int i=1;i<=180;++i){deliver(packet(i,true));deliver(packet(i,true));}
  deliver(packet(180,false));
  deliver("bad JSON");deliver("{\"supported\":false,\"windows\":{}}");deliver(packet(180,false));
  // Socket replies cannot supersede an active frame stream.
  deliver(packet(300),false);
  stale();deliver(packet(400),false);deliver(still);
  stale();deliver("{\"supported\":false,\"windows\":{}}",false);deliver(still);
  deliver("{\"supported\":true,\"windows\":{},\"animating\":false,\"refreshHz\":144}");deliver(still);
  // A capped different frame updates policy but not geometry. Returning to
  // a previous packet must parse it, rather than reuse its old cached policy.
  referencePacer.geometryLimit=candidate.geometryLimit=1;
  referencePacer.lastGeometryDelivery=candidate.lastGeometryDelivery=QDateTime::currentMSecsSinceEpoch();
  deliver(packet(500,true));deliver(still);
  referencePacer.lastGeometryDelivery=candidate.lastGeometryDelivery=QDateTime::currentMSecsSinceEpoch()-2000;
  deliver(packet(500,true));deliver(packet(500,true));deliver(packet(500,false));
  referencePacer.setGeometryMotion(true,60);candidate.setGeometryMotion(true,60);compare();
  deliver(packet(500,false));
  referencePacer.setGeometryMotion(false,0);candidate.setGeometryMotion(false,0);compare();
  deliver(packet(500,false));
  qInfo()<<"Equivalent geometry, policy, liveness and notifications for"<<events<<"packets";
 }
 static void ownership(){
  struct Window : QQuickWindow {
   int beginConnections()const{return receivers(SIGNAL(beforeFrameBegin()));}
   int swappedConnections()const{return receivers(SIGNAL(frameSwapped()));}
  } window;
  const int begins=window.beginConnections(),swaps=window.swappedConnections();
  for(int i=0;i<100;++i){
   {
    FramePacer pacer;pacer.attach(&window);pacer.attach(&window);
    require(window.beginConnections()==begins+1,"duplicate frame pacer attachment");
    require(window.swappedConnections()==swaps+1,"duplicate frame statistics attachment");
   }
   require(window.beginConnections()==begins,"destroyed pacer left a frame callback on a reused window");
   require(window.swappedConnections()==swaps,"destroyed pacer left a statistics callback on a reused window");
  }
 }
 static void benchmark(){
  const auto bytes=packet();constexpr int count=100000;FramePacer a,b;
  reference(a,bytes,true);b.consumeGeometry(bytes,true);
  for(int trial=0;trial<4;++trial){
   QElapsedTimer timer;timer.start();
   for(int i=0;i<count;++i)reference(a,bytes,true);
   const auto before=timer.nsecsElapsed();timer.restart();
   for(int i=0;i<count;++i)b.consumeGeometry(bytes,true);
   const auto after=timer.nsecsElapsed();
   printf("{\"packets\":%d,\"bytes\":%lld,\"baselineNs\":%lld,\"candidateNs\":%lld}\n",count,(long long)bytes.size(),(long long)before,(long long)after);
  }
 }
};
int main(int argc,char** argv){qputenv("QT_QPA_PLATFORM","offscreen");QGuiApplication app(argc,argv);FramePacerGeometryTest::run();FramePacerGeometryTest::ownership();if(app.arguments().contains("--benchmark"))FramePacerGeometryTest::benchmark();return 0;}
