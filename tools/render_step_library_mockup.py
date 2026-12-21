from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
from pathlib import Path
from collections import deque
from io import BytesIO
import subprocess
ROOT = Path(__file__).resolve().parents[1]
S = ROOT / 'content/sources'
O = ROOT / 'public/assets'
L=Image.Resampling.LANCZOS
photo=Image.open(S/'step-by-step-library-photo.jpg').convert('RGB')
frame=Image.open(S/'step-by-step-figma-laptop.png').convert('RGBA').crop((0,0,2400,1395))
# Dashboard is an untouched crop of the owner's walkthrough at 00:02.8.
video = O/'step-by-step-walkthrough.mp4'
frame_bytes = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '2.8', '-i', str(video), '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], check=True, stdout=subprocess.PIPE).stdout
app=Image.open(BytesIO(frame_bytes)).crop((210,112,1390,872)).convert('RGBA')
am=Image.new('L',app.size); ImageDraw.Draw(am).rounded_rectangle((0,0,app.width-1,app.height-1),radius=31,fill=255); app.putalpha(am)
# Fit, rather than stretch, the authentic app into the original MacBook screen.
screen=Image.new('RGBA',(1920,1200),(246,245,248,255)); app=app.resize((1863,1200),L); screen.alpha_composite(app,(28,0))
mask=Image.new('L',screen.size); ImageDraw.Draw(mask).rounded_rectangle((0,0,1919,1199),radius=8,fill=255); screen.putalpha(mask)
frame.alpha_composite(screen,(240,44))
# A very restrained glass reflection retains screen legibility.
glass=Image.new('RGBA',frame.size); gd=ImageDraw.Draw(glass); gd.polygon([(240,44),(970,44),(240,860)],fill=(255,255,255,7)); frame.alpha_composite(glass)
robot=Image.open(S/'step-by-step-figma-companion.png').convert('RGBA')
# Only remove detached decorative motion marks; preserve the original physical body.
a=robot.getchannel('A'); d=ImageDraw.Draw(a)
for box in [(230,50,337,182),(154,126,282,237),(126,228,254,312)]: d.rectangle(box,fill=0)
# Keep the connected physical body, discarding isolated transparent-export specks.
binmask=a.point(lambda p:255 if p>=90 else 0); pix=binmask.load(); seen=set(); q=deque([(650,650)]); seen.add((650,650))
while q:
 x,y=q.popleft()
 for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
  if 0<=xx<robot.width and 0<=yy<robot.height and (xx,yy) not in seen and pix[xx,yy]: seen.add((xx,yy)); q.append((xx,yy))
keep=Image.new('L',robot.size); kp=keep.load()
for x,y in seen: kp[x,y]=255
keep=keep.filter(ImageFilter.MaxFilter(5)); a=ImageChops.multiply(a,keep); robot.putalpha(a); robot=robot.crop(a.getbbox())
# Warm the otherwise studio-cool original gently to suit the photographed room.
robot=ImageEnhance.Color(robot).enhance(.92)

def ellipse(im,box,blur,alpha,color=(30,24,17)):
 s=Image.new('RGBA',im.size); ImageDraw.Draw(s).ellipse(tuple(round(n) for n in box),fill=(*color,alpha)); s=s.filter(ImageFilter.GaussianBlur(blur)); im.alpha_composite(s)

def compose(size,crop,laptop,robot_width):
 im=photo.crop(crop).resize(size,L).filter(ImageFilter.GaussianBlur(1.5)).convert('RGBA')
 x,y,w=laptop; device=frame.resize((w,round(w*frame.height/frame.width)),L); h=device.height; base=y+h-5
 # Broad ambient occlusion plus a narrow grounded contact shadow on the real tabletop.
 ellipse(im,(x+w*.03,base-21,x+w*.99,base+42),26,95)
 ellipse(im,(x+w*.075,base-10,x+w*.93,base+12),7,95)
 im.alpha_composite(device,(x,y))
 rw=robot_width; r=robot.resize((rw,round(rw*robot.height/robot.width)),L)
 rx=round(x+w*.70-rw/2); ry=round(y-r.height+rw*.10)
 # Contact shadow sits ON the upper lid; feet overlap the actual top edge slightly.
 ellipse(im,(rx+rw*.16,y-5,rx+rw*.89,y+rw*.11),5,155,(17,14,22))
 # Soft occlusion immediately below the feet; no floating drop-shadow halo.
 sh=Image.new('RGBA',im.size); sa=Image.new('L',im.size); sa.paste(r.getchannel('A'),(rx+2,ry+5)); sa=sa.filter(ImageFilter.GaussianBlur(4)).point(lambda v:round(v*.22)); sh.paste((13,10,19,255),(0,0,*im.size)); sh.putalpha(sa)
 # Restrict robot shadow to the physical laptop lid.
 cm=Image.new('L',im.size); ImageDraw.Draw(cm).rectangle((x+round(w*.083),y,x+round(w*.918),base-30),fill=255); sh.putalpha(ImageChops.multiply(sh.getchannel('A'),cm)); im.alpha_composite(sh)
 im.alpha_composite(r,(rx,ry))
 return im.convert('RGB')

hero=compose((2400,1200),(0,1050,3000,2550),(475,275,1450),200)
thumb=compose((1200,1712),(700,600,2600,3311),(35,540,1130),172)
mobile=compose((1200,1392),(500,800,2700,3352),(35,420,1130),172)
for im,name in [(hero,'step-by-step-hero'),(thumb,'step-by-step-thumbnail'),(mobile,'step-by-step-hero-mobile')]:
 if name=='step-by-step-hero':
  im.save(O/f'{name}.webp',quality=92,method=6); im.save(O/f'{name}.jpg',quality=94,subsampling=0,optimize=True)
  im.resize((1600,800),L).save(O/'step-by-step-hero-1600.webp',quality=91,method=6)
 elif name=='step-by-step-thumbnail':
  im.save(O/f'{name}.jpg',quality=94,subsampling=0,optimize=True); im.resize((600,856),L).save(O/'step-by-step-thumbnail-600.jpg',quality=92,subsampling=0,optimize=True)
 else: im.save(O/f'{name}.webp',quality=92,method=6)
print('Rendered hero, responsive hero, thumbnail and 600px thumbnail.')
