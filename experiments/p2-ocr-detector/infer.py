"""Public entry point. Prints OCR observations; local only. No indexing or uploads."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from assets import DEFAULT,verify
from ocr import Pipeline
def infer(path,assets,side=960):
    for name in ("det.onnx","rec.onnx","det.yml","rec.yml"):verify(assets/name,name)
    pipe=Pipeline(assets,side)
    with Image.open(path) as src:
        im=ImageOps.exif_transpose(src)
        im.thumbnail((720,720),Image.Resampling.LANCZOS)
        frame=np.asarray(im.convert("RGB"))[:,:,::-1].copy()
    out=pipe.run(frame);out["coordinate_frame"]={"width":frame.shape[1],"height":frame.shape[0],"units":"pixels in EXIF-corrected resized frame"}
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("image",type=Path);p.add_argument("--assets",type=Path,default=DEFAULT);p.add_argument("--side",type=int,default=960)
    a=p.parse_args();print(json.dumps(infer(a.image,a.assets,a.side),ensure_ascii=False,indent=2))
