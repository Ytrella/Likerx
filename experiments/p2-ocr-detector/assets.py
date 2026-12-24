"""Install only explicit, public licensed stills/models; never called by OCR. Verifies all bytes."""
import argparse, hashlib, shutil, tempfile, urllib.request
from urllib.parse import quote
from pathlib import Path
DEFAULT=Path(__file__).parent / ".assets"
FILES={}
def item(local,url,h,lic,credit,page):
    FILES[local]={"url":url,"sha256":h,"license":lic,"credit":credit,"source":page}
def commons(local,path,title,h,who,lic="CC0-1.0"):
    fname=quote(title.replace(" ","_"),safe="")
    item(local+".jpg","https://upload.wikimedia.org/wikipedia/commons/"+path+"/"+fname,h,lic,who,"https://commons.wikimedia.org/wiki/File:"+fname)
commons("exit","4/48","Выход ⠺⠮⠓⠕⠙.jpg","df658f5311ee20258f3882165ad765983c0ab304f23f4bbe4aa01659dd72632a","Incnis Mrsi")
commons("english","0/00","FireExitSign.jpg","91f545a1b54093d19074f74a3ef11a3a60a8ae907a942b4512e3b2d5fe493622","Raysonho @ Open Grid Scheduler / Grid Engine")
commons("mixed","e/ef","Veradim street Hebrew Arabic Russian English.JPG","a1d5494920d0a569560d8e4e1c0ab37e23ffd9459cbfd22bcba52b56ca52813d","Amire80")
commons("stop","d/d6","Vertical Stop sign in Moscow.jpg","27f67660b597d82ed8ac1c7882a008265fd86e64c3f17b44b20c6519997f21ca","Vlsr1")
commons("metro","b/b2","Dostoevskaya station entry, Moscow Metro sign (Вход на станцию Достоевская, знак Московского Метро) (4923347251).jpg","dc5dbd830a993f15f2f3293f51c3e88ef40fd8f258b8bdb5d339c71abb8e7563","Mikhail (Vokabre) Shcherbakov","CC-BY-SA-2.0")
commons("saransk","7/72","Trilingual street sign in Saransk.jpg","b26c4a82d79aa26ef1ac98d423a4575b25eef84d5dbc859325d8e53f7470b9f1","SarRus")
commons("kaliningrad","a/a9","Informational road sign near Kaliningrad.jpg","1eaedf66f5e095c7ab8a00b70a53c39eaa677387a55d45cc23778a45b639c91e","Spacekid")
for n,h,credit in [("grass","b6b6022426b38936c43a4ac09635cd78af074e90f42ffa8227ac8b7452d39f89","DeviantArt linolafett via scikit-image"),("gravel","c48615b451bf1e606fbd72c0aa9f8cc0f068ab7111ef7d93bb9b0f2586440c12","CC0Textures via scikit-image")]:
    item(n+".png",f"https://raw.githubusercontent.com/scikit-image/scikit-image/v0.22.0/skimage/data/{n}.png",h,"CC0-1.0",credit,"https://scikit-image.org/docs/0.22.x/api/skimage.data.html#skimage.data."+n)
for p,title,rev,h1,h2 in [
    ("det","PP-OCRv5_mobile_det_onnx","e6f4fa85f00e168c862bc462aebca69eef9b3d3d","a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d","98069072e1b6b37d727fd9d9f11725faa46d6ea0de012f2ed26caea011c37699"),
    ("rec","eslav_PP-OCRv5_mobile_rec_onnx","9a32171fc5718746875e1a261818884517975013","b3018ef2b09a0250b6e0c8e871c927098363e5fd4df890cc68e8358eb0aaf1bd","025039bac23eb4a308efcefa4d58eab3af440767815c6ba6938468bf6353ee5a")]:
    url="https://huggingface.co/PaddlePaddle/"+title
    for ext,h in [("onnx",h1),("yml",h2)]:
        item(p+"."+ext,f"{url}/resolve/{rev}/inference.{ext}",h,"Apache-2.0","PaddlePaddle",f"{url}/tree/{rev}")
def verify(path,filename):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=FILES[filename]["sha256"]: raise ValueError(f"{filename}: digest mismatch")
def ensure(directory,fetch=False):
    for filename,spec in FILES.items():
        dest=directory/filename
        if not dest.exists() and fetch:
            directory.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:
                tmp=Path(f.name)
            try:
                req=urllib.request.Request(spec["url"],headers={"User-Agent":"Likerx-OCR-research/0.1 (public benchmark; one dataset file)"})
                with urllib.request.urlopen(req,timeout=60) as response,tmp.open("wb") as out:
                    shutil.copyfileobj(response,out)
                verify(tmp,filename);tmp.replace(dest)
            finally: tmp.unlink(missing_ok=True)
        verify(dest,filename)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--assets",type=Path,default=DEFAULT);p.add_argument("--fetch",action="store_true");args=p.parse_args()
    ensure(args.assets,args.fetch);print("Verified",len(FILES),"files.")
