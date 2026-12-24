"""Cross-artifact cosine/rank/input compatibility, not a new estimate of downstream classification accuracy."""
from pathlib import Path
import argparse,collections,hashlib,json,os,resource,statistics,subprocess,sys,time
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
REV='614241f622f53c4eeff9890bdc4f31cfecc418b3'
HASH={'fp32.onnx':'ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665','main-vnni.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','pr-arm.onnx':'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88','tokenizer.json':'0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39'}
# Synthetic anchors for transport fidelity, not production benchmark or a sector classifier.
PAIRS=[
('Как сохранить хруст огурца без стерилизации?','Cold brine, dill and a clean jar keep small cucumbers crisp in this pickling lesson.','We grow cucumbers indoors under a lamp, then compare soil mixtures.'),
('Can I replace a bicycle inner tube by the roadside?','Снимаем колесо велосипеда монтажками, меняем проколотую камеру и накачиваем шину.','Как подобрать размер рамы и правильно отрегулировать велосипедное седло.'),
('Почему чернила просвечивают через страницу?','Сравниваем плотность бумаги в блокнотах и растекание чернил перьевой ручки.','Учимся рисовать пером: штрих, контур и быстрый городской набросок.'),
('Нужен режим сна для похода в высоких широтах','An eye mask and blackout tent help campers sleep through the midnight sun.','A thermal liner makes a sleeping bag warmer on a frosty night.'),
('How does a deaf audience follow a stage performance?','Синхронные субтитры театральной постановки отображаются на экране над сценой.','The director changes the stage lights to mark a transition between scenes.'),
('Почему dough не поднимается overnight?','Temperature and yeast activity explain why bread fails to rise in a cold kitchen.','Хрустящая корочка: как добиться пара в домашней печи.'),
('Need quiet keys for shared space, клавиатура','Разбираем тихие линейные переключатели и демпферы для механической клавиатуры.','Keyboard shortcuts for arranging spreadsheet columns and sorting the rows.'),
('Could a houseplant survive while I travel?','Хлопковый фитиль медленно переносит воду из ёмкости к горшку в отпуске.','По листьям определяем, когда комнатному растению не хватает света.'),
('Склеить треснувшую чашку для выставочной полки','Repair a broken ceramic cup for display and highlight the old fracture with gold pigment.','How to throw a new ceramic mug on a pottery wheel.'),
('Как разглядеть звёздный след на фото?','Long exposures from a fixed tripod reveal curved star trails during the night.','Light pollution and cloud cover change how many stars you see by eye.'),
('What causes my linen shirt to shrink?','Льняная ткань садится после горячей стирки; сравниваем бережные режимы и сушку.','Choosing linen colors: compare white and cream in daylight.'),
('Нужна короткая инструкция по repotting orchids','Пересаживаем орхидею в крупную кору и проверяем здоровые воздушные корни.','An orchid flower can lose its color in harsh bright sunlight.')]
EXTRA=['Ёж и e\u0301, тихий поезд в 05:40','FAQ: чехол для 7″, USB‑C и Wi-Fi?','Две строки\nс emoji 🌳 and mixed punctuation!','очень длинное описание ' * 100]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def sig(asset):
    import onnx
    model=onnx.load(str(asset),load_external_data=False);g=model.graph
    op=collections.Counter((n.domain or 'ai.onnx')+'::'+n.op_type for n in g.node)
    init=collections.Counter(onnx.TensorProto.DataType.Name(t.data_type) for t in g.initializer)
    return dict(ir=model.ir_version,opsets={a.domain or 'ai.onnx':a.version for a in model.opset_import},nodes=len(g.node),
                operators=dict(sorted(op.items())),initializers=dict(init),external=any(t.data_location for t in g.initializer),producer=model.producer_name)
def seqs():
    q=['query: '+p[0] for p in PAIRS];d=['passage: '+z for p in PAIRS for z in p[1:]]
    return q+d+['passage: '+x for x in EXTRA]
def perf(asset,tok,out):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    t=Tokenizer.from_file(str(tok));t.enable_truncation(max_length=128);t.enable_padding(pad_id=1,pad_token='<pad>')
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1;opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    st=time.perf_counter();s=ort.InferenceSession(str(asset),opts,providers=['CPUExecutionProvider']);startup=time.perf_counter()-st
    names=[x.name for x in s.get_inputs()];output=s.get_outputs()[0].name
    def run(strings):
        enc=t.encode_batch(strings);ids=np.array([v.ids for v in enc],dtype='i8');m=np.array([v.attention_mask for v in enc],dtype='i8')
        data=dict(input_ids=ids,attention_mask=m,token_type_ids=np.zeros_like(ids));data={k:data[k] for k in names}
        hidden=s.run([output],data)[0];a=m[:,:,None];p=(hidden*a).sum(axis=1)/a.sum(axis=1);p/=np.maximum(np.linalg.norm(p,axis=1,keepdims=True),1e-12)
        return p.astype('f4'),data
    st=seqs(); singles=np.vstack([run([ss])[0] for ss in st]);batch=np.vstack([run(st[i:i+8])[0] for i in range(0,len(st),8)])
    assert singles.shape==batch.shape==(len(st),384) and np.isfinite(batch).all()
    measure={}
    short=st[:-1]
    for b,n in ((1,50),(8,18)):
        ts=[]
        for i in range(n+3):
            v=[short[(i*b+j)%len(short)] for j in range(b)];stt=time.perf_counter();run(v);dt=time.perf_counter()-stt
            if i>=3:ts.append(dt)
        measure[str(b)]={'p50_batch_ms':1000*float(np.median(ts)),'p95_batch_ms':1000*float(np.percentile(ts,95)),'texts_per_s':n*b/sum(ts)}
    grid=run(st[:4])[1];probe=run(st[:4])[0]
    np.savez(out/(asset.stem+'.npz'),single=singles,batch=batch,probe=probe)
    sizes=np.array(grid['input_ids'].shape,dtype='<i8')
    with (out/'arm-input.bin').open('wb') as f:
        f.write(sizes.tobytes())
        for k in ('input_ids','attention_mask','token_type_ids'):f.write(grid[k].astype('<i8').tobytes())
    def shape(z):return {v.name:[v.type,v.shape] for v in z}
    return {'inputs':shape(s.get_inputs()),'outputs':shape(s.get_outputs()),'startup_s':startup,'measured':measure,
            'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,'runtime':ort.__version__}
def compare(v,r):
    c=(v*r).sum(1);n=len(PAIRS);k=2*n
    vs=v[:n]@v[n:n+k].T;rs=r[:n]@r[n:n+k].T
    ranks=np.argsort(-vs,axis=1,kind='stable');ref=np.argsort(-rs,axis=1,kind='stable')
    return {'row_count':len(v),'cosine_min':float(c.min()),'cosine_mean':float(c.mean()),'p95_score_abs_error':float(np.percentile(np.abs(vs-rs),95)),
            'retrieval_top1_agreement':int((ranks[:,0]==ref[:,0]).sum()),'retrieval_n':n,'top3_overlap_total':sum(len(set(a[:3])&set(b[:3])) for a,b in zip(ranks,ref)),
            'diagnostic_expected_hit1':int((ranks[:,0]==np.arange(n)*2).sum()),'top1_ids':ranks[:,0].tolist()}
def main():
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--out',type=Path);a.add_argument('--worker',choices=['graph','infer']);a.add_argument('--model');x=a.parse_args();p=x.assets;cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[0]})
    if x.worker=='graph':print(json.dumps(sig(p/x.model)));return
    if x.worker=='infer':print(json.dumps(perf(p/x.model,p/'tokenizer.json',p)));return
    entries={};paths=['fp32.onnx','pr-arm.onnx','self-s8.onnx']
    for f,h in HASH.items():assert sha(p/f)==h,f
    for name in paths:
        r={'size':(p/name).stat().st_size,'sha256':sha(p/name)}
        for mode in ('graph','infer'):
            r[mode]=json.loads(subprocess.check_output([sys.executable,'-B',__file__,'--assets',str(p),'--worker',mode,'--model',name]))
        entries[name]=r
    ref=np.load(p/'fp32.npz')
    for name in paths:
        v=np.load(p/(Path(name).stem+'.npz'))
        entries[name]['single_vs_fp32']=compare(v['single'],ref['single']);entries[name]['batch_vs_fp32']=compare(v['batch'],ref['batch'])
        entries[name]['single_vs_batch']=compare(v['batch'],v['single'])
    x.out.write_text(json.dumps({'aliases_bit_identical':sha(p/'main-vnni.onnx')==sha(p/'pr-arm.onnx'),'fixture_counts':{'queries':12,'docs':24,'stress':4},'tokenizer_sha256':HASH['tokenizer.json'],'models':entries},indent=1)+'\n')
if __name__=='__main__':main()
