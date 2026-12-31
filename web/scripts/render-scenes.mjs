// Generate only the four bundled scenes. User-supplied video has its own manifest.
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { scene, W, H } from './landscapes.mjs';

process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const out = 'public/assets/scenes';
const cache = 'src/.cache';
const fps = 24, frames = fps*12;
const names = ['home','daily','weekly','monthly'];
const hash = data => createHash('sha256').update(data).digest('hex').slice(0,16);
fs.mkdirSync(out,{recursive:true});
fs.mkdirSync(cache,{recursive:true});

async function encode(name,id) {
  const render=scene(id);
  const first=hash(render(0).data());
  if (first!==hash(render(1).data())) throw Error('Loop mismatch: '+name);
  const poster=render(0).toBuffer('image/webp',86);
  const outputs = ['desktop','mobile'];
  const files=outputs.map(kind => out+'/'+name+'-'+kind+'.tmp.mp4');
  const flags=['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
    '-video_size',W+'x'+H,'-framerate',String(fps),'-i','pipe:0'];
  for (const [idx,file] of files.entries()) {
    flags.push('-an','-vf',idx?'scale=960:540:flags=lanczos,format=yuv420p':'format=yuv420p',
      '-c:v','libx264','-preset','veryfast','-threads','2','-crf',idx?'22':'19',
      '-g','48','-movflags','+faststart','-map_metadata','-1',file);
  }
  const ff=spawn(process.env.FFMPEG || 'ffmpeg',flags,{stdio:['pipe','inherit','inherit']});
  const done=once(ff,'close');
  for(let k=0;k<frames;k++){
    // Sample [0,1), never encode a duplicate of frame zero at the tail.
    const bytes=Buffer.from(render(k/frames).data());
    if (!ff.stdin.write(bytes)) await once(ff.stdin,'drain');
  }
  ff.stdin.end();
  const [exit]=await done;
  if(exit!==0)throw Error('Encoding failed for '+name);
  const item={name};
  for(const [idx,kind] of outputs.entries()){
    const file=files[idx];
    item[kind]='/assets/scenes/'+name+'-'+kind+'-'+hash(fs.readFileSync(file))+'.mp4';
    fs.renameSync(file,'public'+item[kind]);
  }
  item.poster='/assets/scenes/'+name+'-poster-'+hash(poster)+'.webp';
  fs.writeFileSync('public'+item.poster,poster);
  console.log(name+' complete ('+frames+' frames, matching start and end phase)');
  return item;
}

const scenes=[];
for(const [id,name] of names.entries()) scenes.push(await encode(name,id));
fs.writeFileSync(cache+'/bundled-scenes.json',JSON.stringify({scenes},null,2)+'\n');
