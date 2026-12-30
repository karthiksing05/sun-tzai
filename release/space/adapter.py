"""Lossless F32 GGUF export for this E4B rank-16 attention-only PEFT adapter."""
from pathlib import Path
import hashlib,json,re,struct

def export(src,target):
    src=Path(src)
    cfg=json.loads((src/'adapter_config.json').read_text())
    assert cfg['r']==16 and cfg['base_model_name_or_path']=='google/gemma-4-E4B-it'
    data=(src/'adapter_model.safetensors').read_bytes()
    n=struct.unpack('<Q',data[:8])[0]
    meta=json.loads(data[8:n+8])
    body=data[n+8:]
    def pack(fmt,*args):return struct.pack('<'+fmt,*args)
    def string(s):
        b=s.encode()
        return pack('Q',len(b))+b
    header=b'GGUF'+pack('IQQ',3,72,5)
    for k,v in [('general.type','adapter'),('general.architecture','gemma4'),('general.name','The Art of War'),('adapter.type','lora')]:
        header+=string(k)+pack('I',8)+string(v)
    header+=string('adapter.lora.alpha')+pack('If',6,cfg['lora_alpha'])
    payload=bytearray()
    seen=set()
    for name,row in meta.items():
        if name=='__metadata__':continue
        m=re.fullmatch(r'base_model\.model\.model\.language_model\.layers\.(\d+)\.self_attn\.([qo])_proj\.lora_([AB])\.weight',name)
        assert m and row['dtype']=='F32',name
        layer,proj,part=m.groups()
        assert 24<=int(layer)<42
        key=f"blk.{layer}.attn_{'q' if proj=='q' else 'output'}.weight.lora_{part.lower()}"
        assert key not in seen
        seen.add(key)
        a,b=row['data_offsets']
        y,x=row['shape']
        assert b-a==x*y*4 and (y if part=='A' else x)==16 and len(payload)%32==0
        header+=string(key)+pack('IQQIQ',2,x,y,0,len(payload))
        payload.extend(body[a:b])
    assert len(seen)==72 and len(body)==len(payload)==11403264
    Path(target).write_bytes(header+bytes(-len(header)%32)+payload)
    return hashlib.sha256(data).hexdigest()
