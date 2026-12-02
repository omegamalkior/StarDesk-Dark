# Index Qt resources (name -> data file offset, flags, size) by following qRegisterResourceData calls
import struct,sys,json,re,capstone
from pe import PE
def index(path):
    p=PE(path); d=p.d
    slots=set(p.iat('qRegisterResourceData').values())
    n,va,vs,ro,rs=p.sec('.text'); txt=d[ro:ro+rs]
    j=0
    while (j:=txt.find(b'\xff\x25',j))>=0:
        if va+j+6+struct.unpack_from('<i',txt,j+2)[0] in slots: slots.add(va+j)
        j+=1
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
    blobs=[]
    for m in re.finditer(b'[\xe8\xe9]|\xff\x15',txt):
        i=m.start(); L=6 if txt[i]==0xff else 5
        tgt=va+i+L+struct.unpack_from('<i',txt,i+L-4)[0]
        if tgt not in slots: continue
        regs={}
        for ins in md.disasm(txt[i-48:i],va+i-48):
            if ins.mnemonic=='lea' and 'rip +' in ins.op_str:
                r,expr=ins.op_str.split(', ',1)
                regs[r]=ins.address+ins.size+int(expr.split('rip + ')[1].rstrip(']'),16)
            if ins.mnemonic=='mov' and ins.op_str.startswith('ecx, '): regs['ver']=int(ins.op_str[5:],16)
        if all(r in regs for r in ('rdx','r8','r9')): blobs.append((regs.get('ver',1),regs['rdx'],regs['r8'],regs['r9']))
    blobs=sorted(set(blobs))
    out={}
    for ver,tree,names,data in blobs:
        T,N,D=p.off(tree),p.off(names),p.off(data)
        esz=22 if ver>=2 else 14
        def name(o):
            l=struct.unpack_from('>H',d,N+o)[0]; return d[N+o+6:N+o+6+2*l].decode('utf-16-be')
        def walk(idx,prefix):
            e=T+idx*esz
            no,fl=struct.unpack_from('>IH',d,e)
            nm=name(no) if idx else ''
            path=(prefix+'/'+nm) if idx else ''
            if fl&2:
                cnt,first=struct.unpack_from('>II',d,e+6)
                for c in range(first,first+cnt): walk(c,path)
            else:
                doff=struct.unpack_from('>I',d,e+10)[0]
                L=struct.unpack_from('>I',d,D+doff)[0]
                out[path]=(D+doff,fl,L)
        walk(0,'')
    return out,blobs
def content(d,ent):
    import zlib
    off,fl,L=ent; blk=d[off+4:off+4+L]
    return zlib.decompress(blk[4:]) if fl&1 else blk
if __name__=='__main__':
    o,b=index(sys.argv[1]); print(len(b),'blobs',len(o),'files')
    json.dump(o,open(sys.argv[2],'w'),indent=0)
