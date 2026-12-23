// Desktop input is exposed only where no ordinary window is visible beneath
// an active special workspace. Coordinates are Hyprland logical coordinates.
function keys(value){if(!value)return [];if(typeof value!=='object')value={name:String(value)};return [value.id,value.name,value.address].filter(v=>v!==undefined && v!==null && !['','0','0x0'].includes(String(v))).map(String)}
function same(a,b){const values=keys(a);return keys(b).some(key=>values.includes(key))}
function occlusions(monitor,clients){
 if(!monitor || !keys(monitor.specialWorkspace).length && !keys(monitor.activeSpecialWorkspace).length)return [];
 const bounds={x:monitor.x || 0,y:monitor.y || 0,w:monitor.width/(monitor.scale || 1),h:monitor.height/(monitor.scale || 1)};
 const result=[];
 for(const window of clients || []){
  if(!window || window.hidden || window.minimized || window.mapped===false || !window.at || !window.size)continue;
  if(!window.pinned && !same(window.workspace,monitor.activeWorkspace))continue;
  const left=Math.max(bounds.x,window.at[0]),top=Math.max(bounds.y,window.at[1]);
  const right=Math.min(bounds.x+bounds.w,window.at[0]+window.size[0]),bottom=Math.min(bounds.y+bounds.h,window.at[1]+window.size[1]);
  if(right>left && bottom>top)result.push({x:Math.floor(left-bounds.x),y:Math.floor(top-bounds.y),width:Math.ceil(right-bounds.x)-Math.floor(left-bounds.x),height:Math.ceil(bottom-bounds.y)-Math.floor(top-bounds.y)});
 }
 return result;
}
