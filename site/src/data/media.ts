import versions from './media-versions.json';
export function mediaUrl(base:string, name:string):string {
 return `${base}/assets/${name}?v=${versions[name as keyof typeof versions] || '1'}`;
}
