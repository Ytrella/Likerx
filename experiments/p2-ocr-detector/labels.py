"""Frozen hand labels BEFORE inference. Points are pixels in the 720-long-edge reference thumbnails.
Target = line/isolated numeric field, not a word-level segmentation. None = detection only."""
import numpy as np
from PIL import Image
def q(*xy):
    if len(xy)==4:
        l,t,r,b=xy;xy=(l,t,r,t,r,b,l,b)
    return np.array(xy,np.float32).reshape(4,2)
def line(s,script,*xy):return (s,script,q(*xy))
G={
"english":[line("CAUTION","latin",265,101,640,168),line("FIRE EXIT","latin",326,202,582,246),line("DO NOT BLOCK","latin",269,269,640,315)],
"exit":[line("ВЫХОД","cyr",457,41,663,103)],
"mixed":[line(None,"hebrew",234,180,333,155,334,184,234,207),line(None,"hebrew",349,163,377,156,377,171,349,179),line(None,"arabic",333,188,377,174,377,190,333,205),line("ВРАДИМ","cyr",234,208,284,198,284,211,234,223),line("VERADIM st.","latin",239,223,368,197,368,215,239,241)],
"metro":[line("ПЕРЕХОД","stacked",253,297,280,296,278,586,242,588)],
"stop":[line("СТОП","stacked",261,281,278,282,277,396,260,396)],
"saransk":[line("ул. Кирова","cyr",219,194,286,180,286,191,219,205),line("Кировонь курось","cyr",215,206,290,192,290,202,215,216),line("Кировонь куро","cyr",219,217,284,204,284,213,219,225),
line("ул. Александра Невского","cyr",429,194,484,238,484,251,429,205),line(None,"cyr_small",435,209,480,244,480,255,435,219),line(None,"cyr_small",437,219,479,253,479,264,437,229),line("55","number",428,352,442,358,443,399,429,397)],
"kaliningrad":[line("БАЛТИЙСК","cyr",222,65,377,64,377,86,222,89),line("БАГРАТИОНОВСК","cyr",222,93,471,91,471,113,222,116),
line("BAGRATIONOVSK","latin",222,118,458,115,458,137,222,141),line("МОСКВА","cyr",222,148,341,147,341,170,222,172),line("MOSCOW","latin",222,173,343,172,343,195,222,196),line("1220","number",458,159,515,183),
line("ПОРТ","cyr",310,208,383,230),line("PORT","latin",310,232,381,254),line("13","number",486,219,515,242),
line("ЛАДУШКИН","cyr",220,266,382,290),line("LADUSHKIN","latin",220,292,379,316),line("29","number",480,280,514,303),
line("МАМОНОВО","cyr",219,319,382,344),line("MAMONOVO","latin",218,345,380,370),line("48","number",478,335,512,359)]}
IGNORE={"exit":[q(491,115,633,152)],"metro":[q(193,146,349,288)],"stop":[q(56,365,79,393),q(168,403,190,450)],"mixed":[q(428,537,445,568)],"saransk":[q(421,421,500,531)],"kaliningrad":[q(466,57,521,146)]}
# Negative crops are evaluated separately from independent full texture images.
NEG={"grass":("grass.png",None),"gravel":("gravel.png",None),"sky":("metro.jpg",(.02,.01,.35,.29)),"wall":("exit.jpg",(.20,.42,.46,.88)),
    "houses_wood":("saransk.jpg",(.02,.53,.44,.95)),"dark_trees":("stop.jpg",(.55,.01,.98,.30)),"red_paint":("english.jpg",(.00,.02,.28,.96))}
def frame(assets,name):
    f,b=NEG[name] if name in NEG else (name+".jpg",None)
    with Image.open(assets/f) as im:
        if b:
            w,h=im.size
            im=im.crop(tuple(round(a*(w if j%2==0 else h)) for j,a in enumerate(b)))
        im.thumbnail((720,720),Image.Resampling.LANCZOS)
        return np.asarray(im.convert("RGB"))[:,:,::-1].copy()
