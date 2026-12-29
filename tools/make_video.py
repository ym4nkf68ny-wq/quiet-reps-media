"""Render a QUIET REPS vertical promo video.
usage: python3 make_video.py spec.json out.mp4   (spec: hook[list], mid, product, seed)"""
import numpy as np, subprocess, math, wave, json, sys, os, re, tempfile
from PIL import Image, ImageDraw, ImageFont
spec=json.load(open(sys.argv[1])); OUT=sys.argv[2]
W,H,FPS=1080,1920,30
PRODUCTS={ # page-order indices: front, side, back, side ; turn = degrees of rotation (ends on hero side)
 '2027-365-reps-tee':([1,2,4,3],360),
 'nobody-claps-tee-black':([1,3,6,4],360),
 'done-in-silence-tee-black':([1,3,5,4],540),
 'done-in-silence-hoodie-black':([1,4,6,5],540),
}
prod=spec['product']; idx,TURN=PRODUCTS[prod]
tmp=tempfile.mkdtemp()
html=subprocess.run(['curl','-s','--compressed','--max-time','30',f'https://quiet-reps-shop.fourthwall.com/products/{prod}'],capture_output=True,text=True).stdout
urls=list(dict.fromkeys(re.findall(r"https://imgproxy\.fourthwall\.dev/[^\"' ]*w:1920[^\"' ]*\.webp",html)))
def img(i):
    p=f'{tmp}/{i}.webp'; subprocess.run(['curl','-s','--max-time','60',urls[i-1],'-o',p]); return Image.open(p).convert('RGBA').resize((1000,1000),Image.LANCZOS)
VIEWS=[img(i) for i in idx]
F='/usr/share/fonts/opentype/inter/'
def fnt(n,s): return ImageFont.truetype(F+n,s)
black=fnt('InterDisplay-Black.otf',118); bold=fnt('InterDisplay-Bold.otf',64); light=fnt('InterDisplay-Light.otf',44); small=fnt('InterDisplay-Medium.otf',38)
rng=np.random.default_rng(spec.get('seed',1))
grain=[(rng.random((H//4,W//4))*18).astype(np.uint8) for _ in range(6)]
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def fit(s,font,maxw=900):
    f=font
    while ImageDraw.Draw(Image.new('L',(1,1))).textlength(s,font=f)+4*len(s)>maxw and f.size>60: f=fnt(os.path.basename(f.path),f.size-6)
    return f
def text(d,y,s,font,a,col=242,track=0):
    if a<=0: return
    w=d.textlength(s,font=font)+track*(len(s)-1); x=(W-w)/2
    for ch in s: d.text((x,y),ch,font=font,fill=(int(8+(col-8)*min(1,a)),)*3+(255,)); x+=d.textlength(ch,font=font)+track
def tally(d,cx,cy,h,sw,n,a,sl):
    w=h*1.33; xs=[cx-w*0.375,cx-w*0.125,cx+w*0.125,cx+w*0.375]; v=int(8+234*max(0,min(1,a))); c=(v,v,v,255)
    for i in range(n): d.line([(xs[i],cy-h/2),(xs[i],cy+h/2)],fill=c,width=sw)
    if sl>0:
        x0,y0,x1,y1=cx-w*0.55,cy+h*0.33,cx+w*0.55,cy-h*0.33; d.line([(x0,y0),(x0+(x1-x0)*sl,y0+(y1-y0)*sl)],fill=c,width=sw)
yy,xx=np.mgrid[0:H,0:W]; CY=1090
_r=np.sqrt(((xx-W/2)/600)**2+((yy-CY)/700)**2); _g=(np.clip(1-_r,0,1)**1.3*120).astype(np.uint8)
GLOW=Image.fromarray(np.dstack([_g,_g,_g,np.full((H,W),255,np.uint8)]),'RGBA')
def _view(k,rel):
    sx=max(0.2,abs(math.cos(rel))); w=max(2,int(1000*sx)); return VIEWS[k%4].resize((w,1000),Image.LANCZOS)
def tee_frame(theta):
    im=GLOW.copy(); th=theta%360; k=int(((th+45)%360)//90); relD=((th-k*90+180)%360)-180
    a=_view(k,math.radians(relD)); bw=max(0,(abs(relD)-30)/15)*0.5
    al=Image.new('RGBA',(W,H),(0,0,0,0)); al.alpha_composite(a,(int(W/2-a.width/2),CY-500))
    if bw>0:
        kn=k+(1 if relD>0 else -1); b=_view(kn,math.radians(relD-(90 if relD>0 else -90)))
        bl=Image.new('RGBA',(W,H),(0,0,0,0)); bl.alpha_composite(b,(int(W/2-b.width/2),CY-500)); al=Image.blend(al,bl,bw)
    im.alpha_composite(al); return im
STORY=spec.get('type')=='story'
hook=spec.get('hook',['']); mid=spec.get('mid','DO IT ANYWAY.')
CTA=spec.get('cta','COMMENT YOUR REPS TODAY')
DAY=spec.get('day')
if STORY:
    title=spec['title']; items=spec['items']; PER=1.9
    T0=2.2; TE=T0+PER*len(items); DUR=TE+3.2
    tf=fit(title,bold,900)
    hero=VIEWS[2 if TURN==540 else 0].resize((760,760),Image.LANCZOS)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p',f'{tmp}/v.mp4'],stdin=subprocess.PIPE)
    for f in range(int(DUR*FPS)):
        t=f/FPS; im=Image.new('RGBA',(W,H),(8,8,8,255)); d=ImageDraw.Draw(im)
        if t<TE:
            ty=360 if t>=T0 else 820
            if t<T0: text(d,ty,title,fit(title,black,900),1,track=4)
            else:
                text(d,ty,title,tf,1-0*t,col=150,track=6)
                k=min(len(items)-1,int((t-T0)/PER)); lt=t-T0-k*PER
                tally(d,W/2,760,170,14,min(4,k+1),1,1 if k>=4 else 0)
                fi=fit(items[k],black,900)
                text(d,960,items[k],fi,min(1,ease(lt/0.25))*(1-ease((lt-PER+0.2)/0.2)),track=4)
        else:
            tt=t-TE; a=ease(tt/0.4); im=Image.blend(im,GLOW,a*0.8); d=ImageDraw.Draw(im)
            h2=hero.copy(); h2.putalpha(h2.getchannel('A').point(lambda v:int(v*a))); im.alpha_composite(h2,(160,700))
            text(d,330,'QUIET REPS',black,ease((tt-0.1)/0.4),track=14)
            text(d,470,'DONE IN SILENCE.',light,ease((tt-0.3)/0.4),col=170,track=12)
            text(d,1560,'-15% CODE FIRSTREP',small,ease((tt-0.6)/0.4),col=230,track=6)
            text(d,1630,'link in bio',small,ease((tt-0.8)/0.4),col=170,track=6)
        g=Image.fromarray(grain[f%6]).resize((W,H)).convert('L')
        rgb=np.array(im.convert('RGB'),dtype=np.int16)+np.array(g,dtype=np.int16)[...,None]-9
        p.stdin.write(np.clip(rgb,0,255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    T1=T0; T2=TE
else:
    T1=2.8; T2=T1+3.6; DUR=T2+8.4
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p',f'{tmp}/v.mp4'],stdin=subprocess.PIPE)
    hf=[fit(l,black) for l in hook]; y0=900-70*len(hook)
    for f in range(int(DUR*FPS)):
        t=f/FPS; im=Image.new('RGBA',(W,H),(8,8,8,255)); d=ImageDraw.Draw(im)
        if t<T1:
            out=1-ease((t-(T1-0.2))/0.2); z=1+0.04*(1-ease(t/0.5))
            for i,l in enumerate(hook): text(d,y0+i*140,l,hf[i],out,track=4)
            if z>1.001:
                c=im.resize((int(W*z),int(H*z))); im=c.crop(((c.width-W)//2,(c.height-H)//2,(c.width-W)//2+W,(c.height-H)//2+H)); d=ImageDraw.Draw(im)
        elif t<T2:
            tt=t-T1; a=1-ease((tt-3.2)/0.4); n=min(4,int(tt/0.45)+1); sl=ease((tt-1.9)/0.35) if tt>1.9 else 0
            if DAY:
                full=DAY//5; rem=DAY%5; shown=min(73,int(full*ease(tt/1.8))+1)
                for g in range(73):
                    cx=150+(g%8)*111; cy=520+(g//8)*72
                    if g<shown and g<full: tally(d,cx,cy,44,5,4,a,1)
                    elif g==full and tt>1.8: tally(d,cx,cy,44,5,rem,a,0)
                    else: tally(d,cx,cy,44,3,4,a*0.12,1)
                text(d,1260,mid,fit(mid,bold),ease((tt-2.3)/0.5)*a,track=10)
            else:
                tally(d,W/2,860,380,30,n,a,sl); text(d,1180,mid,fit(mid,bold),ease((tt-2.3)/0.5)*a,track=10)
        else:
            tt=t-T2; a=ease(tt/0.6); x=max(0,min(1,(tt-0.9)/5.0)); rot=(0.5-0.5*math.cos(math.pi*x))*TURN
            im=Image.blend(im,tee_frame(rot),a); d=ImageDraw.Draw(im)
            text(d,330,'QUIET REPS',black,ease((tt-0.2)/0.4),track=14)
            text(d,470,'DONE IN SILENCE.',light,ease((tt-0.5)/0.4),col=170,track=12)
            text(d,1580,CTA,small,ease((tt-5.6)/0.5),col=255,track=6)
            text(d,1650,'-15% CODE FIRSTREP',small,ease((tt-6.0)/0.5),col=230,track=6)
            text(d,1720,'link in bio',small,ease((tt-6.2)/0.5),col=170,track=6)
        g=Image.fromarray(grain[f%6]).resize((W,H)).convert('L')
        rgb=np.array(im.convert('RGB'),dtype=np.int16)+np.array(g,dtype=np.int16)[...,None]-9
        p.stdin.write(np.clip(rgb,0,255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
sr=44100; n=int(sr*DUR); ts=np.arange(n)/sr; bpm=spec.get('beat',0.85)
aud=(0.10*np.sin(2*np.pi*55*ts)*(0.6+0.4*np.sin(2*np.pi*0.25*ts))+0.05*np.sin(2*np.pi*82.4*ts))*np.minimum(1,ts/1.5)
def hit(at,freq=48,dec=6,amp=0.8):
    i=int(at*sr); L=int(sr*0.6); x=np.arange(L)/sr; s=amp*np.sin(2*np.pi*(freq+60*np.exp(-x*30))*x)*np.exp(-x*dec); m=max(0,min(L,n-i)); aud[i:i+m]+=s[:m]
for b in np.arange(0.2,T2,bpm): hit(b,amp=0.35,dec=9); hit(b+0.22,amp=0.25,dec=10)
if STORY:
    for k in range(len(items)): hit(T1+k*PER,freq=60,amp=0.7,dec=6)
    hit(T2,freq=36,amp=1.0,dec=2.5)
else:
    for k in range(4): hit(T1+k*0.45,freq=70,amp=0.5,dec=12)
    hit(T1+1.9,freq=40,amp=0.9,dec=4); hit(T2,freq=36,amp=1.0,dec=2.5)
aud*=np.minimum(1,(DUR-ts)/1.0); aud=np.clip(aud/np.max(np.abs(aud))*0.85,-1,1)
with wave.open(f'{tmp}/a.wav','w') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((aud*32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{tmp}/v.mp4','-i',f'{tmp}/a.wav','-c:v','copy','-c:a','aac','-b:a','160k','-shortest',OUT],check=True)
print('ok',OUT,round(DUR,1))
