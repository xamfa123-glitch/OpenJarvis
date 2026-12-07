import sys, json, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
k=Kokoro('/tmp/voices/kokoro-v1.0.int8.onnx','/tmp/voices/voices-v1.0.bin')
lines=json.load(open('lines.json'))
out=[];sr=None;meta=[]
t=0.0
for i,l in enumerate(lines):
    a,sr=k.create(l,voice='am_michael',speed=1.08,lang='en-us')
    # trim silence
    idx=np.where(np.abs(a)>0.01)[0]; a=a[max(0,idx[0]-200):idx[-1]+800]
    gap=np.zeros(int(sr*0.22))
    meta.append({'text':l,'start':t,'dur':len(a)/sr}); t+=len(a)/sr+0.22
    out+= [a,gap]
sf.write('vo.wav',np.concatenate(out),sr)
json.dump(meta,open('timing.json','w'),indent=1)
print(t)
