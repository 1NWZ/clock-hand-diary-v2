// Deterministic export from the same Canvas used by the offline player.
// Usage: node export.mjs diary.html output-dir [ffmpeg-binary]
// Requires @napi-rs/canvas and FFmpeg. CANVAS_PATH can identify a bundled package.
import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';import {spawn,spawnSync} from 'node:child_process';import vm from 'node:vm';import {once} from 'node:events';
const require=createRequire(import.meta.url);
const [html,out,ffmpeg='ffmpeg']=process.argv.slice(2);if(!html||!out)throw Error('Usage: node export.mjs diary.html output-dir [ffmpeg]');fs.mkdirSync(out,{recursive:true});
// Native Canvas shares the exact player drawing code, without requiring a browser process.
let canvas;
const candidates=[process.env.CANVAS_PATH,'@napi-rs/canvas',path.resolve(path.dirname(process.execPath),'../node_modules/@napi-rs/canvas')].filter(Boolean);
for(const candidate of candidates){try{canvas=require(candidate);break;}catch{}}
if(!canvas)throw Error('视频导出缺少 @napi-rs/canvas。diary.html 和 animation.js 仍可使用；安装该包或设置 CANVAS_PATH 后重试。');
const {createCanvas,Image}=canvas;
const probe=spawnSync(ffmpeg,['-version'],{encoding:'utf8'});
if(probe.error||probe.status!==0)throw Error('视频导出找不到可用 FFmpeg：'+ffmpeg+'。HTML/JS 已保留，请通过第三个参数提供 FFmpeg 路径。');
const markup=fs.readFileSync(html,'utf8'),scene=markup.match(/<script id="scene" type="application\/json">([\s\S]*?)<\/script>/)[1];
const elements={art:createCanvas(2,2),scene:{textContent:scene},seek:{},toggle:{},stamp:{}};
const context=vm.createContext({Image,console,document:{getElementById:id=>elements[id],fonts:{ready:Promise.resolve()}},requestAnimationFrame:()=>{},window:{}});
vm.runInContext(markup.match(/<script>([\s\S]*?)<\/script>/)[1],context);await context.window.ready;
const page={evaluate:async(fn,arg)=>vm.runInContext('('+fn.toString()+')('+JSON.stringify(arg)+')',context)};
const s=JSON.parse(scene),count=Math.round(s.duration*s.fps);
const enc=spawn(ffmpeg,['-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','png','-r',String(s.fps),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-movflags','+faststart',path.join(out,'diary.mp4')]);
let encError='';enc.stderr.on('data',b=>encError+=b);const done=new Promise((ok,no)=>{enc.on('error',no);enc.on('close',code=>code===0?ok():no(Error(encError||'ffmpeg exit '+code)))});done.catch(()=>{});enc.stdin.on('error',()=>{});
for(let i=0;i<count;i++){let data=await page.evaluate(t=>window.renderFrame(t),i/s.fps),b=Buffer.from(data.split(',')[1],'base64');if(i%Math.max(1,Math.floor(count/8))===0)fs.writeFileSync(path.join(out,`check-${String(i).padStart(4,'0')}.png`),b);if(!enc.stdin.write(b))await once(enc.stdin,'drain');}
enc.stdin.end();await done;let cover=await page.evaluate(t=>window.renderFrame(t),s.lead+s.sweep+s.hold*.5);fs.writeFileSync(path.join(out,'cover.png'),Buffer.from(cover.split(',')[1],'base64'));fs.writeFileSync(path.join(out,'render-report.json'),JSON.stringify({width:s.width,height:s.height,fps:s.fps,frames:count,duration:count/s.fps,photos:s.photos.length},null,2));console.log('Exported',count,'frames');

