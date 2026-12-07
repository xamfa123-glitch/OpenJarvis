import json, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
W,H=1080,1920; FPS=30
T=json.load(open('timing.json'))
END=T[-1]['start']+T[-1]['dur']+1.2
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FS='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def font(p,s): return ImageFont.truetype(p,s)
random.seed(3)
# paper background
rng=np.random.default_rng(1)
noise=rng.normal(0,7,(H,W,1))
def paper(col):
    a=np.ones((H,W,3))*np.array(col)+noise
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))
BG={'warm':paper((238,226,200)),'dark':paper((58,52,66)),'blue':paper((205,222,232)),'red':paper((232,200,180))}
def cutout(img,border=14):
    a=img.split()[-1]
    big=a.filter(ImageFilter.MaxFilter(border*2+1))
    out=Image.new('RGBA',img.size,(0,0,0,0))
    white=Image.new('RGBA',img.size,(250,248,240,255))
    out.paste(white,(0,0),big)
    out.alpha_composite(img)
    sh=Image.new('RGBA',img.size,(0,0,0,0)); sh.putalpha(big.point(lambda v:v*0.45).filter(ImageFilter.GaussianBlur(10)))
    res=Image.new('RGBA',(img.size[0]+40,img.size[1]+40),(0,0,0,0))
    res.alpha_composite(sh,(26,30)); res.alpha_composite(out,(14,14))
    return res
def canvas(w,h): 
    im=Image.new('RGBA',(w,h),(0,0,0,0)); return im,ImageDraw.Draw(im)
PAD=30
def pinocchio(dark=False):
    im,d=canvas(420,820); o=PAD
    skin=(222,170,110); 
    d.ellipse((110,40,290,220),fill=skin)                     # head
    d.polygon([(280,120),(410,105),(282,150)],fill=(205,150,90))  # long nose
    d.polygon([(95,60),(300,60),(250,-0+10),(150,0)],fill=(200,40,40)) # hat
    d.ellipse((165,95,190,120),fill=(30,30,30)); d.ellipse((220,95,245,120),fill=(30,30,30))
    d.arc((160,140,240,190),10,170,fill=(120,40,30),width=6)
    d.rectangle((120,225,280,500),fill=(200,50,45))            # body
    d.rectangle((120,330,280,360),fill=(240,200,60))
    d.rectangle((60,240,115,470),fill=skin); d.rectangle((285,240,340,470),fill=skin)  # arms
    d.rectangle((130,500,195,780),fill=(60,90,160)); d.rectangle((205,500,270,780),fill=(60,90,160))
    d.rectangle((115,770,200,810),fill=(90,60,40)); d.rectangle((200,770,290,810),fill=(90,60,40))
    return cutout(im)
def cricket():
    im,d=canvas(300,200)
    d.ellipse((60,70,230,150),fill=(80,150,60)); d.ellipse((200,55,270,115),fill=(95,170,70))
    d.ellipse((235,72,250,88),fill=(20,20,20))
    for x in (90,140,190): d.line((x,140,x-30,195),fill=(60,110,40),width=8)
    d.line((250,60,200,0),fill=(60,110,40),width=5); d.line((262,62,290,5),fill=(60,110,40),width=5)
    d.ellipse((170,40,215,60),fill=(30,30,30)) # tiny hat
    return cutout(im)
def hammer():
    im,d=canvas(300,520)
    d.rectangle((125,140,175,510),fill=(150,100,55)); d.rectangle((20,30,280,160),fill=(110,75,45))
    return cutout(im)
def newspaper():
    im,d=canvas(760,900)
    d.rectangle((0,0,760,900),fill=(245,240,225))
    d.text((380,70),'GIORNALE',font=font(FS,84),fill=(30,30,30),anchor='mm')
    d.text((380,150),'PER I BAMBINI',font=font(FS,60),fill=(30,30,30),anchor='mm')
    d.line((40,200,720,200),fill=(30,30,30),width=6)
    d.text((380,250),'ROMA  ·  7 LUGLIO 1881',font=font(FB,34),fill=(60,60,60),anchor='mm')
    d.text((380,350),'Storia di un burattino',font=font(FS,48),fill=(150,30,30),anchor='mm')
    for y in range(420,880,34):
        for x0 in (50,400):
            d.line((x0,y,x0+random.randint(220,310),y),fill=(120,120,120),width=10)
    return cutout(im)
def animal(kind):
    im,d=canvas(360,520)
    c=(215,110,40) if kind=='fox' else (90,90,100)
    d.ellipse((70,170,290,500),fill=c)
    d.ellipse((90,40,270,210),fill=c)
    if kind=='fox':
        d.polygon([(95,80),(110,-0+5),(160,60)],fill=c); d.polygon([(265,80),(250,5),(200,60)],fill=c)
        d.polygon([(130,150),(230,150),(180,230)],fill=(245,240,230))
        d.polygon([(280,380),(355,300),(330,470)],fill=c)
    else:
        d.polygon([(95,90),(105,15),(160,60)],fill=c); d.polygon([(265,90),(255,15),(200,60)],fill=c)
        for s in (-1,1): d.line((180,150,180+s*90,140),fill=(230,230,230),width=4)
        d.rectangle((110,95,250,135),fill=(20,20,20))  # sunglasses
    d.ellipse((135,100,160,125),fill=(250,230,80)); d.ellipse((200,100,225,125),fill=(250,230,80))
    return cutout(im)
def tree():
    im,d=canvas(900,1100)
    d.rectangle((400,500,520,1100),fill=(70,50,40))
    d.polygon([(460,620),(700,420),(720,450),(470,680)],fill=(70,50,40))
    for cx,cy,r in [(300,350,230),(600,300,260),(450,200,230),(750,420,170),(200,520,160)]:
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(40,75,50))
    return cutout(im)
def stamp(text,col=(190,30,30),size=120):
    f=font(FS,size); w=int(f.getlength(text))+80
    im,d=canvas(w,size+80)
    d.rounded_rectangle((6,6,w-6,size+74),radius=16,outline=col,width=12)
    d.text((w/2,(size+80)/2),text,font=f,fill=col,anchor='mm')
    return im
def letter():
    im,d=canvas(260,180)
    d.rectangle((0,0,260,180),fill=(250,245,235)); d.line((0,0,130,100,260,0),fill=(150,140,120),width=6)
    d.ellipse((115,85,145,115),fill=(190,40,40))
    return cutout(im,8)
def card(title,draw):
    im,d=canvas(300,380); d.rectangle((0,0,300,380),fill=(250,248,240))
    draw(d); d.text((150,340),title,font=font(FB,40),fill=(30,30,30),anchor='mm')
    return cutout(im,6)
def fairy(d): d.ellipse((90,60,210,180),fill=(80,150,230)); d.polygon([(150,170),(80,300),(220,300)],fill=(80,150,230))
def whale(d): d.ellipse((30,100,270,260),fill=(60,90,140)); d.polygon([(30,180),(0,110),(0,250)],fill=(60,90,140)); d.ellipse((200,150,220,170),fill=(250,250,250))
def boy(d): d.ellipse((100,40,200,140),fill=(222,170,110)); d.rectangle((95,145,205,300),fill=(200,50,45))
P=pinocchio(); C=cricket(); HM=hammer(); NP=newspaper(); FOX=animal('fox'); CAT=animal('cat'); TR=tree()
END_ST=stamp('THE END'); CH4=stamp('CH. 4',size=100); Y1881=stamp('1881',(40,40,40),110)
LET=letter(); CARDS=[card('FAIRY',fairy),card('WHALE',whale),card('REAL BOY',boy)]
E1=stamp('ENDING 1',(150,30,30),80); E2=stamp('ENDING 2',(30,80,150),80)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def place(fr,img,cx,cy,rot=0,scale=1.0,alpha=1.0):
    if scale!=1.0: img=img.resize((max(1,int(img.width*scale)),max(1,int(img.height*scale))),Image.BICUBIC)
    if rot: img=img.rotate(rot,resample=Image.BICUBIC,expand=True)
    if alpha<1: a=img.split()[-1].point(lambda v:int(v*alpha)); img=img.copy(); img.putalpha(a)
    fr.alpha_composite(img,(int(cx-img.width/2),int(cy-img.height/2)))
def wob(t,k=1): return 2.0*math.sin(t*3.1+k)
# captions: split each line into chunks of <=3 words timed by chars
caps=[]
for l in T:
    ws=l['text'].split(); chunks=[]; i=0
    while i<len(ws):
        n=3 if len(ws)-i!=4 else 2
        chunks.append(' '.join(ws[i:i+n])); i+=n
    tot=sum(len(c)+1 for c in chunks); t0=l['start']
    for c in chunks:
        d=l['dur']*(len(c)+1)/tot; caps.append((t0,t0+d,c)); t0+=d
CF=font(FB,92)
def caption(fr,t):
    for a,b,c in caps:
        if a<=t<b+(0.15):
            d=ImageDraw.Draw(fr); s=min(1,(t-a)/0.08)
            f=font(FB,int(92*(0.85+0.15*s)))
            d.text((W/2,1500),c.upper(),font=f,fill=(255,255,255),stroke_width=10,stroke_fill=(20,20,20),anchor='mm')
            return
def line_at(t):
    for i,l in enumerate(T):
        if t< l['start']+l['dur']+0.22: return i,t-l['start']
    return len(T)-1,t-T[-1]['start']
def frame(t):
    i,lt=line_at(t)
    bg={0:'warm',1:'warm',2:'warm',3:'red',4:'dark',5:'dark',6:'blue',7:'blue',8:'warm'}[i]
    fr=BG[bg].convert('RGBA').copy()
    if i==0:
        place(fr,P,430+wob(t)*2,830,rot=wob(t),scale=0.95)
        place(fr,C,800,1150+12*math.sin(t*9),scale=ease(lt/0.4))
    elif i==1:
        place(fr,P,330,830,rot=wob(t),scale=0.9)
        place(fr,C,780,1170,scale=1.0 if lt<0.5 else max(0.05,1-((lt-0.5)*6)))
        ang=-70+80*ease((lt-0.1)/0.4)
        place(fr,HM,760,900,rot=ang)
        if lt>0.6: place(fr,CH4,540,380,rot=-8,scale=1.6-0.6*ease((lt-0.6)/0.2))
    elif i==2:
        place(fr,NP,540,1700-900*ease(lt/0.6),rot=-3+wob(t)*0.5)
        if lt>1.2: place(fr,Y1881,820,330,rot=10,scale=1.6-0.6*ease((lt-1.2)/0.2))
    elif i==3:
        place(fr,P,540,820,rot=wob(t),scale=0.85)
        place(fr,FOX,-200+420*ease(lt/0.6),900,rot=wob(t,2)*2)
        place(fr,CAT,1280-420*ease(lt/0.6),920,rot=wob(t,3)*2)
    elif i==4:
        place(fr,TR,540,820,scale=0.95)
        sw=6*math.sin(t*2.2)
        y=420+500*ease(lt/0.8)
        d=ImageDraw.Draw(fr); d.line((700,480,700,y-150),fill=(230,230,230),width=5)
        place(fr,P,700,y+190,rot=sw,scale=0.45)
    elif i==5:
        place(fr,TR,540,820,scale=0.95,alpha=0.35)
        place(fr,END_ST,540,800,rot=-6,scale=1.6-0.5*ease(lt/0.25))
    elif i==6:
        for k in range(14):
            st=k*0.18; 
            if lt>st:
                random.seed(k); x=random.randint(120,960); r=random.randint(-30,30)
                y=-150+ease((lt-st)/0.7)*random.randint(700,1250)
                place(fr,LET,x,y,rot=r)
    elif i==7:
        for k,cd in enumerate(CARDS):
            st=k*0.7
            if lt>st: place(fr,cd,200+340*k,880+40*(k%2),rot=(-6+6*k)+wob(t,k),scale=ease((lt-st)/0.3))
    else:
        place(fr,E1,320,700,rot=-6,scale=ease(lt/0.3)); place(fr,E2,760,900,rot=6,scale=ease((lt-0.6)/0.3))
        if lt>2.5:
            d=ImageDraw.Draw(fr); d.text((540,1150),'Comment 1 or 2',font=font(FB,70),fill=(30,30,30),anchor='mm')
    # top title
    d=ImageDraw.Draw(fr)
    d.text((540,150),'THE ORIGINAL PINOCCHIO',font=font(FS,58),fill=(255,230,120) if bg=='dark' else (150,30,30),anchor='mm')
    caption(fr,t)
    return fr.convert('RGB')
import subprocess,sys
N=int(END*FPS)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','vo.wav',
  '-f','lavfi','-i',f'anoisesrc=d={END}:c=brown:a=0.02,lowpass=f=400',
  '-filter_complex','[1:a]apad,volume=1.6[v];[2:a]volume=0.5[n];[v][n]amix=inputs=2:duration=first:normalize=0,atrim=0:'+f'{END:.2f}'+'[a]',
  '-map','0:v','-map','[a]','-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','pinocchio.mp4'],stdin=subprocess.PIPE)
for n in range(N):
    p.stdin.write(frame(n/FPS).tobytes())
    if n in (int(1*FPS),int(4.5*FPS),int(9*FPS),int(15*FPS),int(19*FPS),int(24*FPS),int(29*FPS),int(32*FPS)): frame(n/FPS).resize((360,640)).save(f'chk_{n}.png')
p.stdin.close(); p.wait(); print('done',N)
