"""Diagnostic index-word coverage, not a relevance benchmark. No reference geometry is used to align predictions."""
from collections import Counter
import json,re,sys,unicodedata
from pathlib import Path
def words(s):return re.findall(r"[^\W_]+",unicodedata.normalize("NFC",s).casefold())
def measure(records):
    rows={}
    for name,r in records.items():
        gold=Counter(w for t in r["evaluation"]["transcripts"] for w in words(t["reference"]))
        pred=Counter(w for row in r["result"]["rows"] if row["accepted"] for w in words(row["text"]))
        rows[name]={"tp":sum((gold&pred).values()),"extras":list((pred-gold).elements()),"missed":list((gold-pred).elements())}
    tp=sum(r["tp"] for r in rows.values());fp=sum(len(r["extras"]) for r in rows.values());fn=sum(len(r["missed"]) for r in rows.values())
    return {"tp":tp,"fp":fp,"fn":fn,"precision":round(tp/(tp+fp),5) if tp+fp else None,"recall":round(tp/(tp+fn),5) if tp+fn else None,"rows":rows}
if __name__=="__main__":
    print(json.dumps({Path(p).stem:measure(json.loads(Path(p).read_text())["rows"]) for p in sys.argv[1:]},ensure_ascii=False,indent=2))
