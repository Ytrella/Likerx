"""Rebuild a target-independent ORT dynamic graph from pinned E5 float, outside repo."""
from pathlib import Path
import argparse,hashlib,time,resource
PIN='ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665'
def main(src,dst):
    if dst.resolve().is_relative_to(Path(__file__).resolve().parent):raise ValueError('write model outside source tree')
    with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==PIN
    from onnxruntime.quantization import quantize_dynamic,QuantType
    t=time.perf_counter()
    # Unfused original graph; no graph pre-optimized/saved for host ISA.
    # Include embedding table Gather as well as constant weight MatMul. Dynamic activation U8, weight S8.
    quantize_dynamic(str(src),str(dst),op_types_to_quantize=['MatMul','Gather'],per_channel=False,reduce_range=False,
                     weight_type=QuantType.QInt8,extra_options={'MatMulConstBOnly':True,'WeightSymmetric':True})
    with dst.open('rb') as f:print('sha256',hashlib.file_digest(f,'sha256').hexdigest(),'bytes',dst.stat().st_size,
                                   'seconds',round(time.perf_counter()-t,2),'process_peak_mib',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('input',type=Path);a.add_argument('output',type=Path);n=a.parse_args();main(n.input,n.output)
