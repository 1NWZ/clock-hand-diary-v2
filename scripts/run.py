#!/usr/bin/env python3
"""Build usable HTML/JS first; optionally export MP4 with explicit dependency reporting."""
import argparse,os,shutil,subprocess,sys,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('scene');p.add_argument('--out',required=True);p.add_argument('--video',action='store_true');p.add_argument('--node');p.add_argument('--canvas');p.add_argument('--ffmpeg');a=p.parse_args()
 scripts=Path(__file__).resolve().parent;out=Path(a.out).resolve()
 subprocess.run([sys.executable,str(scripts/'build.py'),a.scene,'--out',str(out)],check=True)
 status={'code':'complete','html':str(out/'diary.html'),'javascript':str(out/'animation.js'),'video':'not_requested'}
 if a.video:
  node=a.node or shutil.which('node');ffmpeg=a.ffmpeg or os.environ.get('FFMPEG_PATH') or shutil.which('ffmpeg')
  if not ffmpeg:
   try:
    import imageio_ffmpeg
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
   except ImportError:pass
  if not node or not ffmpeg:
   status.update(video='blocked',error='缺少 '+', '.join(k for k,v in [('Node.js',node),('FFmpeg',ffmpeg)] if not v)+'；动态HTML/JS已生成。用 --node / --ffmpeg 指定运行时。')
  else:
   env=os.environ.copy()
   if a.canvas:env['CANVAS_PATH']=a.canvas
   result=subprocess.run([node,str(scripts/'export.mjs'),str(out/'diary.html'),str(out),ffmpeg],env=env,capture_output=True,text=True)
   status.update(video='complete' if result.returncode==0 else 'blocked')
   if result.returncode:status['error']=result.stderr[-4000:]
 (out/'build-status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2));print(json.dumps(status,ensure_ascii=False))
 return 2 if status['video']=='blocked' else 0
if __name__=='__main__':sys.exit(main())
