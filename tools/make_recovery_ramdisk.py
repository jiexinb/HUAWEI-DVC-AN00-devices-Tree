#!/usr/bin/env python3
"""Turn a TWRP-built recovery.img into a ramdisk-only image that is safe to
flash to Huawei DVC-AN00's "recovery_ramdisk" partition (header v0,
kernel_size=0). Header constants are copied from the device's stock
recovery_ramdisk partition, so the bootloader sees the exact same header.

Usage: make_recovery_ramdisk.py <recovery.img> [out.img]
The kernel lives in the separate 'recovery' partition and is NOT touched.
"""
import struct, sys, os, subprocess, tempfile

PAGE = 2048
KERNEL_ADDR   = 0x80008000
RAMDISK_ADDR  = 0x82000000
SECOND_ADDR   = 0x80f00000
TAGS_ADDR     = 0x80000100
OS_VERSION    = 0x1400014b
STOCK_ID = bytes.fromhex('e383cd1908d6ff30afb0cd5d88ae20e75f344121000000000000000000000000')
CMDLINE = (b'androidboot.hardware=qcom msm_rtb.filter=0x237 ehci-hcd.park=3 '
           b'lpm_levels.sleep_disabled=1 androidboot.bootdevice=7824900.sdhci '
           b'slub_min_objects=12 unmovable_isolate1=2:192M,3:224M,4:256M '
           b'androidboot.selinux=enforcing buildvariant=user')
PART_SIZE = 33554432  # 32 MiB recovery_ramdisk
MAX_RAMDISK = PART_SIZE - PAGE

def u32(d, o):
    return struct.unpack_from('<I', d, o)[0]

def extract_ramdisk(d):
    assert d[:8] == b'ANDROID!', "not an Android boot image"
    ks = u32(d, 8); rs = u32(d, 16); page = u32(d, 36)
    off = page + ks
    off += (page - off % page) % page
    return d[off:off + rs]

def ensure_gzip(blob):
    if blob[:2] == b'\x1f\x8b':
        return blob
    # TWRP may emit lz4/xz/zstd; kernel only supports gzip -> decompress+re-gzip
    for tool, dec in (('lz4', ['lz4', '-dc']), ('xz', ['xz', '-dc']),
                      ('zstd', ['zstd', '-dc'])):
        try:
            raw = subprocess.run(dec, input=blob, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, check=True).stdout
            gz = subprocess.run(['gzip', '-9', '-c'], input=raw,
                                stdout=subprocess.PIPE, check=True).stdout
            print(f"converted {tool} -> gzip")
            return gz
        except Exception:
            continue
    raise SystemExit("ramdisk is neither gzip nor a known compressed format")

def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'recovery_ramdisk_twrp.img'
    d = open(src, 'rb').read()
    rd = ensure_gzip(extract_ramdisk(d))
    if len(rd) > MAX_RAMDISK:
        raise SystemExit(f"ramdisk {len(rd)} > max {MAX_RAMDISK} (won't fit 32MiB)")

    hdr = bytearray(608)
    hdr[0:8] = b'ANDROID!'
    struct.pack_into('<I', hdr, 8, 0)            # kernel_size
    struct.pack_into('<I', hdr, 12, KERNEL_ADDR)
    struct.pack_into('<I', hdr, 16, len(rd))     # ramdisk_size
    struct.pack_into('<I', hdr, 20, RAMDISK_ADDR)
    struct.pack_into('<I', hdr, 24, 0)           # second_size
    struct.pack_into('<I', hdr, 28, SECOND_ADDR)
    struct.pack_into('<I', hdr, 32, TAGS_ADDR)
    struct.pack_into('<I', hdr, 36, PAGE)
    struct.pack_into('<I', hdr, 40, 0)           # header_version 0
    struct.pack_into('<I', hdr, 44, OS_VERSION)
    # name 48..64 left zero
    hdr[64:64 + len(CMDLINE)] = CMDLINE
    hdr[576:608] = STOCK_ID

    img = bytearray(hdr)
    img.extend(b'\x00' * ((PAGE - len(img) % PAGE) % PAGE))
    img.extend(rd)
    open(out, 'wb').write(img)
    print(f"wrote {out} size={len(img)} ramdisk={len(rd)} "
          f"free={PART_SIZE - len(img)} fits={len(img) <= PART_SIZE}")

if __name__ == '__main__':
    main()
