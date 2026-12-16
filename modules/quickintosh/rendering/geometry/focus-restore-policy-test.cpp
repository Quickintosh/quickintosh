#include "focus-restore-policy.hpp"
int main() {
 for(int bits=0;bits<32;++bits){
  const bool monitor=bits&1,exclusive=bits&2,window=bits&4,workspace=bits&8,visible=bits&16;
  const bool expected=monitor && !exclusive && window && workspace && !visible;
  if(shouldRefocusPointer(monitor,exclusive,window,workspace,visible)!=expected)return bits+1;
 }
 static_assert(shouldRefocusPointer(true,false,true,true,false));
 static_assert(!shouldRefocusPointer(true,false,true,true,true));
 static_assert(!shouldRefocusPointer(true,true,true,true,false));
 // Click-to-focus: pointer motion over the desktop never takes a window's keyboard.
 static_assert(keepsWindowKeyboard({.clickToFocus=true,.belowWindows=true,.onDemand=true,.visibleWindow=true,.pressed=false}));
 static_assert(!keepsWindowKeyboard({.clickToFocus=true,.belowWindows=true,.onDemand=true,.visibleWindow=true,.pressed=true}));
 static_assert(!keepsWindowKeyboard({.clickToFocus=false,.belowWindows=true,.onDemand=true,.visibleWindow=true,.pressed=false}));
 static_assert(!keepsWindowKeyboard({.clickToFocus=true,.belowWindows=false,.onDemand=true,.visibleWindow=true,.pressed=false}));
 static_assert(!keepsWindowKeyboard({.clickToFocus=true,.belowWindows=true,.onDemand=false,.visibleWindow=true,.pressed=false}));
 static_assert(!keepsWindowKeyboard({.clickToFocus=true,.belowWindows=true,.onDemand=true,.visibleWindow=false,.pressed=false}));
 static_assert(focusesOnClick(0) && focusesOnClick(2) && !focusesOnClick(1) && !focusesOnClick(3));
 return 0;
}
