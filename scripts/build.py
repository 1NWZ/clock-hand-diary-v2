#!/usr/bin/env python3
"""Build a portable offline clock diary from a reviewed scene JSON. Requires Pillow."""
import argparse,base64,io,json,math,re
from pathlib import Path
from PIL import Image,ImageOps

def encode(path):
    with Image.open(path) as raw:
        im=ImageOps.exif_transpose(raw).convert('RGB');im.thumbnail((1800,1800))
        out=io.BytesIO();im.save(out,format='JPEG',quality=94)
    return 'data:image/jpeg;base64,'+base64.b64encode(out.getvalue()).decode()

def main():
    p=argparse.ArgumentParser();p.add_argument('scene');p.add_argument('--out',required=True);a=p.parse_args()
    source=Path(a.scene).resolve();s=json.loads(source.read_text());n=len(s.get('photos',[]))
    if not 1<=n<=9:raise ValueError('需要 1–9 张照片')
    defaults=dict(width=1080,height=1440,fps=30,startAngle=15,lead=.35,sweep=max(5.4,n*.7),hold=1.2,fade=.5,reveal=.22,title='',subtitle='',decoration=True)
    for k,v in defaults.items():s.setdefault(k,v)
    for k in ['width','height','fps']:
        if not isinstance(s[k],int) or s[k]<=0:raise ValueError(k+' 必须为正整数')
    if s['width']%2 or s['height']%2:raise ValueError('视频宽高必须为偶数')
    for k in ['lead','sweep','hold','fade','reveal']:
        if not isinstance(s[k],(int,float)) or not math.isfinite(s[k]) or s[k]<=0:raise ValueError(k+' 必须大于零')
    if s['reveal']>s['sweep']/n:raise ValueError('reveal 不得长于单图间隔')
    s['duration']=round(s['lead']+s['sweep']+s['hold']+s['fade'],4)
    colors=[]
    for item in s['photos']:
        file=(source.parent/item['path']).resolve()
        with Image.open(file) as im:
            im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((64,64));colors.extend(list(im.getdata()))
        if item.get('fit','cover') not in ['cover','contain']:raise ValueError('fit 必须为 cover 或 contain')
        if any(not 0<=v<=1 for v in item.get('focus',[.5,.5])):raise ValueError('focus 应在 0–1 范围')
        item['src']=encode(file)
    # Equal-size thumbnails approximate joint palette. Model should override after visual review.
    swatch=Image.new('RGB',(len(colors),1));swatch.putdata(colors);q=swatch.quantize(colors=5);top=sorted(q.getcolors(),reverse=True)[0][1];rgb=q.getpalette()[top*3:top*3+3]
    bg=tuple(round(v*.45+95*.55) for v in rgb)
    s.setdefault('palette',{});s['palette'].setdefault('background','#%02x%02x%02x'%bg);s['palette'].setdefault('accent','#bda774')
    if s.get('background'):s['background']=encode((source.parent/s['background']).resolve())
    target=Path(a.out);target.mkdir(parents=True,exist_ok=True)
    template=(Path(__file__).resolve().parent.parent/'assets/player.html').read_text()
    payload=json.dumps(s,ensure_ascii=False).replace('<','\\u003c')
    (target/'diary.html').write_text(template.replace('__SCENE__',payload))
    # Deliver editable animation source in addition to a self-contained player.
    code=re.search(r'<script>([\s\S]*?)</script>',template).group(1)
    (target/'animation.js').write_text(code)
    (target/'index.html').write_text(template.replace('__SCENE__',payload).replace('<script>'+code+'</script>','<script src="animation.js"></script>'))
    # Portable resolved scene has original paths for provenance and embedded assets for replay.
    (target/'scene.resolved.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
    print(json.dumps({'html':str(target/'diary.html'),'duration':s['duration'],'photos':n},ensure_ascii=False))
if __name__=='__main__':main()
