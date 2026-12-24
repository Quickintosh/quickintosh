#pragma once
#include <chrono>
// When a capped frame may begin. Deadlines advance on a fixed grid: measuring the next one from
// the moment the thread woke up would add every late wake-up to the frame phase, until a frame
// misses its vblank and the cycle restarts as a regular stutter.
struct FrameDeadline {
 using Point=std::chrono::steady_clock::time_point;
 using Span=std::chrono::steady_clock::duration;
 Point next{};
 // Returns the time to wait for, and reserves the following slot.
 Point begin(Point now,Span period,bool restart){
  // More than a frame behind (idle or stalled) starts a new grid instead of a catch-up burst.
  if(restart || next+period<=now)next=now;
  const Point wait=next;
  next+=period;
  return wait;
 }
};
