import requests, pyarrow.parquet as pq, fsspec, random, re, sys, json
langs="en simple de fr es it pt nl sv da no fi pl cs hu ro tr id ms et lv lt sl hr sk ca is sq".split()
api="https://huggingface.co/api/datasets/wikimedia/wikipedia/tree/main/20231101."
for l in langs:
    try:
        fs=[f for f in requests.get(api+l,timeout=30).json() if f['path'].endswith('.parquet')]
        f=random.Random(1).choice(fs)
        url="https://huggingface.co/datasets/wikimedia/wikipedia/resolve/main/"+f['path']
        with fsspec.open(url,block_size=2**22,client_kwargs={'trust_env':True}).open() as h:
            p=pq.ParquetFile(h); n=p.num_row_groups
            out=[];sz=0;lim=30e6 if l=='en' else 12e6 if l=='simple' else 4e6
            for g in range(n):
                for t in p.read_row_group(n-1-g,columns=['text']).column('text').to_pylist():
                    t=t[:20000]; out.append(t); sz+=len(t)
                    if sz>lim: break
                if sz>lim: break
        open(f'text/{l}.txt','w').write('\n'.join(out)); print(l,len(fs),sz,flush=True)
    except Exception as e: print(l,'ERR',repr(e)[:200],flush=True)
