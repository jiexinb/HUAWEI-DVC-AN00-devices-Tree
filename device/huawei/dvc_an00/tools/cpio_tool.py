#!/usr/bin/env python3
"""Minimal newc cpio extractor (Android ramdisk). Preserves type, mode, uid/gid,
symlinks, hardlinks, device nodes, and (best effort) mtimes."""
import os, sys, stat, struct

MAGIC = b'070701'
MAGIC_CRC = b'070702'
TRAILER = b'TRAILER!!!'

def extract(cpio_path, outdir):
    data = open(cpio_path, 'rb').read()
    off = 0
    os.makedirs(outdir, exist_ok=True)
    ino_map = {}
    n = len(data)
    count = 0
    while off + 110 <= n:
        magic = data[off:off+6]
        if magic not in (MAGIC, MAGIC_CRC):
            # try to find next magic (alignment / padding)
            nxt = data.find(MAGIC, off+1)
            if nxt == -1:
                break
            off = nxt
            continue
        hdr = data[off:off+110]
        f = lambda i: int(hdr[6+i*8:6+(i+1)*8], 16)
        ino, mode, uid, gid, nlink, mtime = f(0), f(1), f(2), f(3), f(4), f(5)
        filesize = f(6)
        devmajor, devminor = f(7), f(8)
        rdevmajor, rdevminor = f(9), f(10)
        namesize, check = f(11), f(12)
        off += 110
        name = data[off:off+namesize-1].decode('utf-8', 'surrogateescape')
        off += namesize
        off = (off + 3) & ~3  # pad name to 4
        filepos = off
        off += filesize
        off = (off + 3) & ~3  # pad data to 4

        if name == 'TRAILER!!!':
            break
        if name.startswith('./'):
            name = name[2:]
        name = name.lstrip('/')
        if not name:
            continue
        dst = os.path.join(outdir, name)
        ftype = stat.S_IFMT(mode)
        try:
            if ftype == stat.S_IFDIR:
                os.makedirs(dst, exist_ok=True)
            elif ftype == stat.S_IFLNK:
                link = data[filepos:filepos+filesize].decode('utf-8','surrogateescape')
                os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
                if os.path.lexists(dst): os.unlink(dst)
                os.symlink(link, dst)
            elif ftype == stat.S_IFREG:
                os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
                if nlink > 1 and ino in ino_map and os.path.exists(ino_map[ino]):
                    if os.path.lexists(dst): os.unlink(dst)
                    os.link(ino_map[ino], dst)
                else:
                    with open(dst, 'wb') as o:
                        o.write(data[filepos:filepos+filesize])
                    if nlink > 1: ino_map[ino] = dst
            elif ftype in (stat.S_IFCHR, stat.S_IFBLK, stat.S_IFIFO, stat.S_IFSOCK):
                os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
                if os.path.lexists(dst): os.unlink(dst)
                if ftype in (stat.S_IFCHR, stat.S_IFBLK):
                    try:
                        os.mknod(dst, mode, os.makedev(rdevmajor, rdevminor))
                    except PermissionError:
                        pass  # no root: skip device nodes
                else:
                    try: os.mknod(dst, mode)
                    except PermissionError: pass
            # apply mode/uid/gid
            if ftype != stat.S_IFLNK and not (ftype in (stat.S_IFCHR, stat.S_IFBLK, stat.S_IFIFO, stat.S_IFSOCK)):
                os.chmod(dst, stat.S_IMODE(mode))
            try:
                os.utime(dst, (mtime, mtime))
            except Exception:
                pass
            try:
                os.chown(dst, uid, gid)
            except Exception:
                pass
            count += 1
        except Exception as e:
            print(f"WARN {name}: {e}", file=sys.stderr)
    print(f"extracted {count} entries to {outdir}")

def pack(srcdir, outpath, compress='gzip'):
    """Repack a directory tree into a newc cpio (optionally gzip)."""
    import gzip as _gz
    entries = []
    for root, dirs, files in os.walk(srcdir):
        dirs.sort(); files.sort()
        rel = os.path.relpath(root, srcdir)
        if rel == '.': rel = ''
        # directory entry
        entries.append((rel if rel else '.', root, 'dir'))
        for f in files:
            entries.append((os.path.join(rel, f) if rel else f, os.path.join(root, f), 'file'))
    # order: dirs then files, parents before children (os.walk gives that naturally)
    buf = bytearray()
    ino = 1
    for name, path, kind in entries:
        st = os.lstat(path)
        mode = st.st_mode
        nlink = st.st_nlink
        data = b''
        rdev = 0
        if kind == 'file':
            if stat.S_ISLNK(mode):
                data = os.readlink(path).encode()
                mode = stat.S_IFLNK | 0o777
            elif stat.S_ISREG(mode):
                data = open(path, 'rb').read()
                mode = stat.S_IFREG | stat.S_IMODE(mode)
            elif stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
                rdev = st.st_rdev; mode = stat.S_IFMT(mode) | stat.S_IMODE(mode)
            elif stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode):
                mode = stat.S_IFMT(mode) | stat.S_IMODE(mode)
        else:
            mode = stat.S_IFDIR | stat.S_IMODE(mode)
        devmaj, devmin = 0, 0
        rmaj = os.major(rdev) if rdev else 0
        rmin = os.minor(rdev) if rdev else 0
        namebytes = name.encode() + b'\x00'
        hdr = b'070701' + b''.join(
            b'%08X' % x for x in [ino, mode, st.st_uid, st.st_gid, nlink, int(st.st_mtime),
                                  len(data), devmaj, devmin, rmaj, rmin, len(namebytes), 0])
        buf += hdr + namebytes
        buf += b'\x00' * ((4 - (len(hdr) + len(namebytes)) % 4) % 4)
        buf += data
        buf += b'\x00' * ((4 - len(data) % 4) % 4)
        ino += 1
    # trailer
    namebytes = b'TRAILER!!!\x00'
    hdr = b'070701' + b''.join(b'%08X' % x for x in [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(namebytes), 0])
    buf += hdr + namebytes
    buf += b'\x00' * ((4 - (len(hdr) + len(namebytes)) % 4) % 4)
    # pad to 512
    buf += b'\x00' * ((512 - len(buf) % 512) % 512)
    out = _gz.compress(bytes(buf), 9) if compress == 'gzip' else bytes(buf)
    open(outpath, 'wb').write(out)
    print(f"packed {len(entries)} entries -> {outpath} ({len(out)} bytes, {compress})")


if __name__ == '__main__':
    if sys.argv[1] == 'pack':
        pack(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'gzip')
    else:
        extract(sys.argv[1], sys.argv[2])