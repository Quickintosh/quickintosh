import {createHash} from 'node:crypto';
import {readdirSync,readFileSync,writeFileSync} from 'node:fs';
const directory=new URL('../website/assets/',import.meta.url);
const versions=Object.fromEntries(readdirSync(directory).filter(name=>/\.(mp4|webp|gif|png)$/.test(name)).sort().map(name=>[name,createHash('sha256').update(readFileSync(new URL(name,directory))).digest('hex').slice(0,12)]));
writeFileSync(new URL('./src/data/media-versions.json',import.meta.url),JSON.stringify(versions,null,2)+'\n');
