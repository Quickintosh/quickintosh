// Runs the cap against a modelled display: a frame may begin after the previous vblank, wakes up
// slightly late from every sleep, and reaches the screen at the first vblank after it is drawn.
#include "FrameDeadline.h"
#include <cstdio>
#include <cstdlib>
using namespace std::chrono;
using Point=FrameDeadline::Point;using Span=FrameDeadline::Span;
#define CHECK(x) do{if(!(x)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#x);return EXIT_FAILURE;}}while(0)
struct Previous {Point next{};Point wait{};
 Point begin(Point now,Span period,bool restart){if(restart || next<now-4*period)next=now;return next;}
 void woke(Point at,Span period){next=at+period;}
};
struct Current:FrameDeadline {void woke(Point,Span){}};
template<class Pacer> int missed(Span refresh,Span period,Span oversleep,Span draw,int frames){
 Pacer pacer;const Point origin{hours(1)};long vblank=0;int misses=0;bool first=true;
 for(int i=0;i<frames;i++){
  Point now=origin+vblank*refresh+microseconds(100+(i*37)%90);
  const Point wait=pacer.begin(now,period,first);first=false;
  if(wait>now)now=wait+oversleep;
  pacer.woke(now,period);
  const long shown=(now+draw-origin)/refresh+1;
  if(i && shown-vblank>1)misses+=int(shown-vblank-1);
  vblank=shown;
 }
 return misses;
}
int main(){
 const auto hz60=nanoseconds(1000000000LL/60),hz120=nanoseconds(1000000000LL/120);
 // Ten minutes at 60 Hz, the balanced preset on a 60 Hz panel, 60 us timer slack, 6 ms of drawing.
 const int before=missed<Previous>(hz60,hz60,microseconds(60),milliseconds(6),36000);
 const int after=missed<Current>(hz60,hz60,microseconds(60),milliseconds(6),36000);
 std::printf("missed vblanks in 36000 frames: from wake-up %d, on the grid %d\n",before,after);
 CHECK(before>100);CHECK(after==0);
 CHECK(missed<Current>(hz120,hz120,microseconds(60),milliseconds(3),36000)==0);
 // The cap still holds: with nothing else limiting it, the average rate is the requested one.
 {FrameDeadline pacer;const Point start{hours(1)};Point now=start;
  for(int i=0;i<=6000;i++){const Point wait=pacer.begin(now,hz60,i==0);if(wait>now)now=wait+microseconds(60);}
  const double fps=6000/duration<double>(now-start).count();CHECK(fps>59.9 && fps<60.1);}
 // A stall does not become a burst: the frame after it starts at once, the next waits a full period.
 {FrameDeadline pacer;Point now{hours(1)};pacer.begin(now,hz60,true);now+=milliseconds(500);
  CHECK(pacer.begin(now,hz60,false)==now);CHECK(pacer.begin(now,hz60,false)==now+hz60);}
 // Changing the limit restarts the grid.
 {FrameDeadline pacer;Point now{hours(1)};pacer.begin(now,seconds(1),true);CHECK(pacer.begin(now,hz60,true)==now);}
 return EXIT_SUCCESS;
}
