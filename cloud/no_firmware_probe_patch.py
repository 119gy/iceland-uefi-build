#!/usr/bin/env python3
"""Cloud-probe patcher for the iceland device repo (liuliujustin8-ly/UniXNU-iceland).

Replaces the two proprietary-firmware embeds with same-size zero slots so the
native kernel can be compiled on a GitHub macos-26 runner without any firmware
input (probe only: the produced kernel.macho is NOT bootable and MUST NOT be
flashed).

  python3 cloud/no_firmware_probe_patch.py <path-to-device-repo>
"""
import sys
from pathlib import Path

dev = Path(sys.argv[1]).resolve()

OLD_GPU = r'''    for sym, (fname, expected_sha) in EXPECTED_FIRMWARE.items():
        fpath = fw_dir / fname
        require(fpath.is_file(), f'Missing GPU firmware: {fpath}')
        actual = sha(fpath)
        require(actual == expected_sha, f'SHA-256 mismatch for {fname}: got {actual}, want {expected_sha}')
        size = fpath.stat().st_size
        fw_asm.append(
            f'\t.p2align 4\n'
            f'\t.globl _{sym}\n'
            f'_{sym}:\n'
            f'\t.incbin "{fpath}"\n'
            f'\t.p2align 3\n'
            f'\t.globl _{sym}_size\n'
            f'_{sym}_size:\n'
            f'\t.quad {size}\n'
        )
'''

NEW_GPU = r'''    # [cloud probe] same-size zero slots: no GPU firmware is read on CI
    _SLOTS = {'iceland_gmu_firmware': 114231, 'iceland_sqe_firmware': 121172,
              'iceland_aqe_firmware': 25880, 'iceland_zap_firmware': 12088}
    for sym in EXPECTED_FIRMWARE:
        size = _SLOTS[sym]
        fw_asm.append(
            f'\t.p2align 4\n'
            f'\t.globl _{sym}\n'
            f'_{sym}:\n'
            f'\t.space {size}\n'
            f'\t.p2align 3\n'
            f'\t.globl _{sym}_size\n'
            f'_{sym}_size:\n'
            f'\t.quad {size}\n'
        )
'''

OLD_TOUCH = r'''    # 1. Embed OPD2513 NT36536 firmware (FW_NT36536_HUAXING.img + 0x50) in __DATA,__firmware
    fw_path = ws_root / 'inputs/touch-fw/FW_NT36536_HUAXING.img'
    require(fw_path.is_file(), f'Missing {fw_path}')
    fw_raw = fw_path.read_bytes()
    require(len(fw_raw) > 0x50 + 0x250, 'FW_NT36536_HUAXING.img too small')
    fw_bin = touch_out / 'nt36536_fw.bin'
    fw_data = fw_raw[0x50:]
    fw_bin.write_bytes(fw_data)
    fw_s = touch_out / 'iceland_touch_fw.S'
    fw_s.write_text(
        '.section __DATA,__firmware\n'
        '.p2align 3\n'
        '.globl _iceland_touch_fw\n'
        '_iceland_touch_fw:\n'
        f'.incbin "{fw_bin}"\n'
        '.p2align 2\n'
        '.globl _iceland_touch_fw_size\n'
        '_iceland_touch_fw_size:\n'
        f'.long {len(fw_data)}\n'
    )
'''

NEW_TOUCH = r'''    # [cloud probe] empty NT36536 firmware slot (no firmware bytes)
    fw_s = touch_out / 'iceland_touch_fw.S'
    fw_s.write_text(
        '.section __DATA,__firmware\n'
        '.p2align 3\n'
        '.globl _iceland_touch_fw\n'
        '_iceland_touch_fw:\n'
        '.space 262336\n'
        '.p2align 2\n'
        '.globl _iceland_touch_fw_size\n'
        '_iceland_touch_fw_size:\n'
        '.long 262336\n'
    )
'''


def patch(rel, old, new):
    p = dev / rel
    data = p.read_bytes()
    # normalise newline of the pattern to LF and CRLF variants
    o_lf = old.encode()
    o_crlf = old.replace('\n', '\r\n').encode()
    n_lf = new.encode()
    n_crlf = new.replace('\n', '\r\n').encode()
    if o_lf in data:
        data = data.replace(o_lf, n_lf, 1)
    elif o_crlf in data:
        data = data.replace(o_crlf, n_crlf, 1)
    else:
        raise SystemExit(f'patch pattern not found in {rel}')
    p.write_bytes(data)
    print(f'patched: {rel}')


patch('package/build-iceland-adreno840.py', OLD_GPU, NEW_GPU)
patch('package/touch/build_touch.py', OLD_TOUCH, NEW_TOUCH)

# the SUCCESS banner at the end of build_touch_objects still references fw_data
p = dev / 'package/touch/build_touch.py'
s = p.read_bytes()
old = b'NT36536 FW {len(fw_data)} B'
new = b'NT36536 FW 0 B (cloud probe placeholder)'
if old in s:
    p.write_bytes(s.replace(old, new, 1))
    print('patched: touch SUCCESS banner')
else:
    raise SystemExit('touch SUCCESS banner pattern not found')
print('cloud probe patch applied (no-firmware zero slots)')