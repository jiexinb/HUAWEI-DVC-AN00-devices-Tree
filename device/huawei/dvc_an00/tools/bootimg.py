#!/usr/bin/env python3
"""Android boot image unpack / repack (header v0/v1/v2, incl. recovery_dtbo & dtb).
Usage:
  bootimg.py unpack <img> <outdir>
  bootimg.py repack <orig_img> <outdir> <new_img>   # uses files in outdir (only existing ones replaced)
Keeps all header fields from the original; only sizes/offsets recomputed.
"""
import struct, sys, os, json, hashlib

def u32(d,o): return struct.unpack_from('<I', d, o)[0]
def u64(d,o): return struct.unpack_from('<Q', d, o)[0]

def pad(n, p): return (p - (n % p)) % p

def parse(d):
    assert d[:8] == b'ANDROID!'
    h = {}
    h['kernel_size']=u32(d,8); h['kernel_addr']=u32(d,12)
    h['ramdisk_size']=u32(d,16); h['ramdisk_addr']=u32(d,20)
    h['second_size']=u32(d,24); h['second_addr']=u32(d,28)
    h['tags_addr']=u32(d,32); h['page_size']=u32(d,36)
    h['header_version']=u32(d,40); h['os_version']=u32(d,44)
    h['name']=d[48:64]; h['cmdline']=d[64:576]; h['id']=d[576:608]
    h['extra_cmdline']=d[608:1632]
    if h['header_version'] >= 1:
        # v1 header extends cmdline to 1632 already used
        pass
    if h['header_version'] >= 2:
        h['recovery_dtbo_size']=u32(d,1632)
        h['recovery_dtbo_offset']=u64(d,1636)
        h['header_size']=u32(d,1644)
        h['dtb_size']=u32(d,1648)
        h['dtb_addr']=u64(d,1652)
    else:
        h['recovery_dtbo_size']=0; h['recovery_dtbo_offset']=0
        h['header_size']=1632 if h['header_version']>=1 else 608
        h['dtb_size']=0; h['dtb_addr']=0
    return h

def unpack(src, outdir):
    d=open(src,'rb').read()
    h=parse(d); p=h['page_size']
    os.makedirs(outdir,exist_ok=True)
    off=p
    comps={}
    def take(name,size):
        nonlocal off
        blob=d[off:off+size]; off+=size+pad(size,p)
        if size: open(os.path.join(outdir,name),'wb').write(blob)
        comps[name]=size
        return blob
    take('kernel',h['kernel_size'])
    take('ramdisk.cpio.gz',h['ramdisk_size'])
    take('second',h['second_size'])
    if h['header_version']>=2 and h['recovery_dtbo_size']:
        # recovery_dtbo located at recovery_dtbo_offset (absolute)
        o=h['recovery_dtbo_offset'] or off
        open(os.path.join(outdir,'recovery_dtbo'),'wb').write(d[o:o+h['recovery_dtbo_size']])
        # dtb follows recovery_dtbo (page aligned)
        off=o+h['recovery_dtbo_size']; off+=pad(off,p)
    if h['header_version']>=2 and h['dtb_size']:
        open(os.path.join(outdir,'dtb'),'wb').write(d[off:off+h['dtb_size']]); off+=h['dtb_size']+pad(h['dtb_size'],p)
    h2={k:(v.hex() if isinstance(v,bytes) else v) for k,v in h.items()}
    json.dump(h2,open(os.path.join(outdir,'bootimg.json'),'w'),indent=2)
    print(json.dumps(h2,indent=2))
    print("trailing bytes after components:", len(d)-off)

def repack(orig, outdir, newimg):
    d=open(orig,'rb').read()
    h=parse(d); p=h['page_size']
    def rd(name, default=b''):
        fp=os.path.join(outdir,name)
        return open(fp,'rb').read() if os.path.exists(fp) else default
    kernel=rd('kernel', d[p:p+h['kernel_size']])
    ramdisk=rd('ramdisk.cpio.gz')
    second=rd('second')
    dtbo=rd('recovery_dtbo')
    dtb=rd('dtb')
    # header
    hv=h['header_version']
    hsize = 1632 if hv==1 else (1660 if hv>=2 else 608)
    hdr=bytearray(hsize)
    hdr[0:8]=b'ANDROID!'
    struct.pack_into('<I',hdr,8,len(kernel)); struct.pack_into('<I',hdr,12,h['kernel_addr'])
    struct.pack_into('<I',hdr,16,len(ramdisk)); struct.pack_into('<I',hdr,20,h['ramdisk_addr'])
    struct.pack_into('<I',hdr,24,len(second)); struct.pack_into('<I',hdr,28,h['second_addr'])
    struct.pack_into('<I',hdr,32,h['tags_addr']); struct.pack_into('<I',hdr,36,p)
    struct.pack_into('<I',hdr,40,hv); struct.pack_into('<I',hdr,44,h['os_version'])
    hdr[48:64]=h['name']; hdr[64:576]=h['cmdline']; hdr[576:608]=h['id']; hdr[608:1632]=h['extra_cmdline']
    out=bytearray(hdr); out.extend(b'\x00'*pad(len(out),p))
    def add(blob):
        off=len(out)
        out.extend(blob); out.extend(b'\x00'*pad(len(blob),p))
        return off
    off_kernel=add(kernel)
    off_ramdisk=add(ramdisk)
    off_second=add(second)
    off_dtbo=0
    if hv>=2 and dtbo:
        off_dtbo=add(dtbo)
    if hv>=2:
        struct.pack_into('<I',hdr,1632,len(dtbo))
        struct.pack_into('<Q',hdr,1636,off_dtbo if dtbo else 0)
        struct.pack_into('<I',hdr,1644,hsize)
        struct.pack_into('<I',hdr,1648,len(dtb))
        struct.pack_into('<Q',hdr,1652,h['dtb_addr'])
        out[0:len(hdr)]=hdr
    off_dtb=add(dtb) if dtb else len(out)
    open(newimg,'wb').write(out)
    print(f"wrote {newimg} size={len(out)} kernel@{off_kernel} ramdisk@{off_ramdisk} dtbo@{off_dtbo} dtb@{off_dtb}")
    print("NOTE: AVB footer is NOT re-added here; if the partition is AVB-protected you must re-sign or flash a disabled vbmeta.")

if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='unpack': unpack(sys.argv[2],sys.argv[3])
    elif cmd=='repack': repack(sys.argv[2],sys.argv[3],sys.argv[4])
    else: print(__doc__)