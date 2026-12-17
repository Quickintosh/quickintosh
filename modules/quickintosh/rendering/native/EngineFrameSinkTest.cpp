// The engine mailbox must cost nothing while no glass surface shows it.
#include "EngineFrameSink.h"
#include "VideoFrameRelay.h"
#include <QDir>
#include <QElapsedTimer>
#include <QGuiApplication>
#include <QTemporaryDir>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
#include <sys/file.h>

namespace {
struct Mailbox {
 QFile file;int width,height;quint64 frame=0;
 Mailbox(const QString& path,int w,int h):file(path),width(w),height(h){
  if(!file.open(QIODevice::ReadWrite|QIODevice::Truncate)||!file.resize(64+3*bytes()))qFatal("mailbox");
  const quint32 header[6]={0x4d46574c,1,quint32(w),quint32(h),quint32(4*w),3};
  put(header,sizeof header,0);
 }
 qint64 bytes()const{return 4ll*width*height;}
 void put(const void* data,qint64 size,qint64 at){if(pwrite(file.handle(),data,size,at)!=size)qFatal("write");}
 static quint32 pixel(int x,int y,quint64 seed){return 0xff000000u|((x*2654435761u)^(y*40503u)^(quint32(seed)*7919u));}
 QImage picture(quint64 seed)const{
  QImage image(width,height,QImage::Format_RGB32);
  for(int y=0;y<height;++y){auto* line=reinterpret_cast<quint32*>(image.scanLine(y));for(int x=0;x<width;++x)line[x]=pixel(x,y,seed);}
  return image;
 }
 void publish(){const auto image=picture(++frame);put(image.constBits(),bytes(),64+(frame%3)*bytes());put(&frame,sizeof frame,24);}
 // The picture the glass showed before: the whole frame, then Qt's fast scaling.
 QImage expected()const{
  auto image=picture(frame);
  return width>960||height>960 ? image.scaled(960,960,Qt::KeepAspectRatio,Qt::FastTransformation):image;
 }
};
qint64 bytesRead(){
 QFile io("/proc/self/io");if(!io.open(QIODevice::ReadOnly))qFatal("io");
 return io.readLine().split(':').at(1).trimmed().toLongLong();
}
void spin(int ms){QElapsedTimer t;t.start();while(t.elapsed()<ms)QCoreApplication::processEvents(QEventLoop::AllEvents,5);}
template<class F> bool until(F done,int ms=2000){QElapsedTimer t;t.start();while(!done()){if(t.elapsed()>ms)return false;QCoreApplication::processEvents(QEventLoop::AllEvents,5);}return true;}
// What the wallpaper engine asks before copying a frame.
bool wanted(const QString& path){
 QFile file(path);if(!file.open(QIODevice::ReadWrite))qFatal("demand");
 return flock(file.handle(),LOCK_EX|LOCK_NB)!=0;
}
bool shows(QVideoSink& sink,const Mailbox& box){
 const auto got=sink.videoFrame().toImage().convertToFormat(QImage::Format_RGB32),want=box.expected();
 if(got.size()!=want.size())return false;
 for(int y=0;y<want.height();++y)if(memcmp(got.constScanLine(y),want.constScanLine(y),4*want.width()))return false;
 return true;
}
}
#define CHECK(code,condition) if(!(condition)){fprintf(stderr,"failed: %s\n",#condition);return code;}

int main(int argc,char** argv){
 qputenv("QT_QPA_PLATFORM","offscreen");
 QTemporaryDir runtime;qputenv("XDG_RUNTIME_DIR",runtime.path().toUtf8());
 QDir(runtime.path()).mkdir("quickintosh-engine");
 const auto path=[&](const char* name){return runtime.path()+"/quickintosh-engine/"+name+".lwfm";};
 QGuiApplication app(argc,argv);
 Mailbox box(path("DP-1"),1920,1080);box.publish();

 EngineFrameSink sink;sink.setOutput("DP-1");
 spin(60);auto before=bytesRead();
 for(int i=0;i<10;++i){box.publish();spin(20);}
 CHECK(1,bytesRead()-before<64*1024)
 CHECK(2,!sink.videoFrame().isValid())

 // Opening glass: the newest picture is there before the first frame is drawn.
 QVideoSink target;auto relay=std::make_unique<VideoFrameRelay>();
 relay->setDestination(&target);relay->setSource(&sink);
 CHECK(3,relay->hasFrame())
 CHECK(4,shows(target,box))
 for(int i=0;i<5;++i){box.publish();CHECK(5,until([&]{return shows(target,box);}))}

 // Several panels share one reader; closing one must not stop the others.
 QVideoSink otherTarget;auto other=std::make_unique<VideoFrameRelay>();
 other->setDestination(&otherTarget);other->setSource(&sink);
 CHECK(6,shows(otherTarget,box))
 relay.reset();box.publish();
 CHECK(7,until([&]{return shows(otherTarget,box);}))

 other.reset();spin(80);before=bytesRead();
 for(int i=0;i<10;++i){box.publish();spin(20);}
 CHECK(8,bytesRead()-before<64*1024)
 CHECK(9,!sink.videoFrame().isValid())

 // A paused wallpaper publishes nothing, yet reopened glass shows its last picture.
 QVideoSink again;VideoFrameRelay reopened;reopened.setDestination(&again);reopened.setSource(&sink);
 CHECK(10,shows(again,box))

 // Same pixels as before for every geometry, including ones that are not 2:1.
 const std::vector<QSize> sizes={{1920,1200},{2560,1440},{3840,2160},{1366,768},{1080,1920},{1707,1067},{960,540},{640,360}};
 for(const auto& size:sizes){
  const auto name=QStringLiteral("S%1x%2").arg(size.width()).arg(size.height()).toLatin1();
  Mailbox other(path(name),size.width(),size.height());other.publish();
  sink.setOutput(QString::fromLatin1(name));
  if(!until([&]{return shows(again,other);})){fprintf(stderr,"pixels differ at %s\n",name.constData());return 11;}
 }
 // Only the rows that survive scaling are worth copying.
 Mailbox large(path("L"),1920,1200);large.publish();sink.setOutput("L");
 CHECK(12,until([&]{return shows(again,large);}))
 before=bytesRead();large.publish();
 CHECK(13,until([&]{return shows(again,large);}))
 CHECK(14,bytesRead()-before<large.bytes()*6/10)
 sink.setOutput("");
 CHECK(15,!again.videoFrame().isValid())

 // The engine copies frames only while glass asks for them.
 const auto folder=runtime.path()+"/quickintosh-engine/";
 const auto demand=folder+"D.demand",neighbour=folder+"E.demand";
 for(const auto& file:{demand,neighbour}){QFile made(file);CHECK(16,made.open(QIODevice::WriteOnly))}
 Mailbox live(path("D"),1920,1080),next(path("E"),1920,1080);live.publish();next.publish();
 EngineFrameSink source;source.setOutput("D");spin(60);
 CHECK(17,!wanted(demand))
 QVideoSink glass;auto user=std::make_unique<VideoFrameRelay>();user->setDestination(&glass);user->setSource(&source);
 CHECK(18,wanted(demand))
 CHECK(19,shows(glass,live))
 source.setOutput("E");
 CHECK(20,!wanted(demand)&&wanted(neighbour))
 // A restarted player replaces the file.
 CHECK(21,QFile::remove(neighbour))
 {QFile made(neighbour);CHECK(22,made.open(QIODevice::WriteOnly))}
 CHECK(23,until([&]{return wanted(neighbour);}))
 user.reset();
 CHECK(24,until([&]{return !wanted(neighbour);}))
 // Engines without the option have no such file.
 source.setOutput("D");CHECK(25,QFile::remove(demand))
 user=std::make_unique<VideoFrameRelay>();user->setDestination(&glass);user->setSource(&source);live.publish();
 CHECK(26,until([&]{return shows(glass,live);}))
 return 0;
}
