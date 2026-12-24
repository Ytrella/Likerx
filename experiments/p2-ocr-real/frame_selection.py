"""Frame-selection counterexample using licensed stills; not actual video decoding."""
from PIL import Image,ImageOps
from pathlib import Path
import numpy as np,json
A=Path(__file__).resolve().parent/'assets'
def frame(n):return ImageOps.fit(Image.open(A/(n+'.jpg')).convert('RGB'),(640,360))
def dhash(t):
 a=np.asarray(t.convert('L').resize((9,8),Image.Resampling.BILINEAR))
 return a[:,1:]>a[:,:-1]
def diff(a,b):
 return int(np.count_nonzero(dhash(a)!=dhash(b)))
normal=frame('metro');patch=frame('english').crop((210,140,430,200)).resize((120,30))
overlay=normal.copy();overlay.paste(patch,(240,308))
# 30 repeated stills, inject a one-frame short caption and two persistent scene changes.
frames=[normal]*30;frames[7]=overlay;frames[12:22]=[frame('exit')]*10;frames[22:]=[frame('english')]*8
scene=[0]+[i for i in range(1,len(frames)) if diff(frames[i-1],frames[i])>=4]
fixed=list(range(0,len(frames),5))
def bottom_mae(a,b):
 x=np.asarray(a.convert('L'),dtype=np.float32)[270:];y=np.asarray(b.convert('L'),dtype=np.float32)[270:]
 return float(np.mean(np.abs(x-y)))
combined=[0]+[i for i in range(1,len(frames)) if diff(frames[i-1],frames[i])>=4 or bottom_mae(frames[i-1],frames[i])>=2]
tiny=normal.copy();tiny.paste(patch.resize((35,12)),(280,320))
print(json.dumps(dict(tiny_overlay_dhash=diff(normal,tiny),tiny_overlay_bottom_mae=bottom_mae(normal,tiny),total=len(frames),overlay_frame=7,dhash_distance=diff(normal,overlay),bottom_mae=bottom_mae(normal,overlay),fixed=fixed,scene=scene,combined=combined,overlay_detected={'fixed':7 in fixed,'scene':7 in scene,'combined':7 in combined}),indent=2))
