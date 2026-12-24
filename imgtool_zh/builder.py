# -*- coding: utf-8 -*-
"""IMG Tool 2.0 简体中文本地化构建核心。

本模块不包含、也不还原原版程序的源码；它只对用户提供的原版 IMGTool.exe
（UPX 压缩版或已脱壳版）做本地化补丁：

1. 将版本信息资源（RT_VERSION）写入脱壳后的原版映像（rcedit）；
2. 重建 TFMABOUT / TFMOPTIONS / TFMMAIN 三个 Delphi 窗体资源及 VCL RT_STRING 资源；
3. 把程序中的英文 AnsiString / PChar 字符串常量重定位到新增的 .zh 节，并修补引用；
4. 用 UPX 重新压缩并校验。
"""
import hashlib
import os
import shutil
import struct
import subprocess
import tempfile

import pefile

from . import dfm as D
from . import translations as T


class BuildError(RuntimeError):
    """构建过程中的可预期错误。"""


# ---------------------------------------------------------------------------
# 工具与路径
# ---------------------------------------------------------------------------
UPX_GITHUB_ZIP = 'upx-5.0.2-win64.zip'
UPX_DIR_NAME = 'upx-5.0.2-win64'


def default_tool_paths(repo_root):
    """返回 (.tools 中的 upx 路径, rcedit 路径)；不存在时返回 None。"""
    tools_dir = os.path.join(repo_root, '.tools')
    upx = os.path.join(tools_dir, UPX_DIR_NAME, 'upx.exe')
    rcedit = os.path.join(tools_dir, 'rcedit-x64.exe')
    return (upx if os.path.isfile(upx) else None,
            rcedit if os.path.isfile(rcedit) else None)


def resolve_tools(repo_root, upx=None, rcedit=None):
    """确定 upx 与 rcedit 的可执行文件路径。"""
    d_upx, d_rcedit = default_tool_paths(repo_root)
    upx = upx or d_upx or shutil.which('upx')
    rcedit = rcedit or d_rcedit or shutil.which('rcedit') or shutil.which('rcedit-x64')
    missing = []
    if not upx or not os.path.isfile(upx):
        missing.append('upx')
    if not rcedit or not os.path.isfile(rcedit):
        missing.append('rcedit')
    if missing:
        raise BuildError(
            '找不到构建工具：%s。请先运行  python scripts/fetch_tools.py  '
            '（或使用 --upx / --rcedit 指定路径）。' % ', '.join(missing))
    return os.path.abspath(upx), os.path.abspath(rcedit)


def _run(cmd, what):
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError as exc:
        raise BuildError('%s 无法启动：%s' % (what, exc)) from exc
    except subprocess.CalledProcessError as exc:
        raise BuildError('%s 失败（退出码 %s）' % (what, exc.returncode)) from exc


# ---------------------------------------------------------------------------
# Delphi 二进制窗体（TPF0）汉化
# ---------------------------------------------------------------------------
FONT_CHARSET = b'GB2312_CHARSET'
FONT_NAME = b'Microsoft YaHei UI'
FONT_HEIGHT = -12
TEXT_HEIGHT = 17


def _set_text(obj, name, text, typ=D.VA_STRING):
    obj.set(name, text.encode('gbk'), typ)


def _find_obj(root, name):
    if root.name == name:
        return root
    for child in root.children:
        found = _find_obj(child, name)
        if found is not None:
            return found
    return None


def _set_int(obj, name, value):
    typ, _old = obj.get(name)
    if typ == D.VA_INT8 and not -128 <= value <= 127:
        obj.set(name, value, D.VA_INT16)
    elif typ == D.VA_INT8:
        obj.set(name, value, D.VA_INT8)
    elif typ == D.VA_INT16:
        obj.set(name, value, D.VA_INT16)
    else:
        obj.set(name, value, D.VA_INT32)


def _set_form_font(form):
    form.set(b'Font.Charset', FONT_CHARSET, D.VA_IDENT)
    form.set(b'Font.Name', FONT_NAME, D.VA_STRING)
    form.set(b'Font.Height', FONT_HEIGHT, D.VA_INT8)
    form.set(b'TextHeight', TEXT_HEIGHT, D.VA_INT8)


def _dump_form(obj):
    out = bytearray(b'TPF0')
    D.write_obj(out, obj)
    return bytes(out)


def localize_about_form(data):
    """TfmAbout：标题、字体、六行关于文本（含汉化署名）所需布局。"""
    form = D.parse(data)
    _set_text(form, b'Caption', T.ABOUT_CAPTION)
    _set_form_font(form)
    # 文本共六行（作者/启动画面/汉化 + 两个空行 + 版权行），需要比原来更高的窗体
    form.set(b'ClientHeight', 134, D.VA_INT16)
    lbl_about = _find_obj(form, b'lblAbout')
    _set_int(lbl_about, b'Left', 44)
    _set_int(lbl_about, b'Width', 156)
    _set_int(lbl_about, b'Top', 6)
    _set_int(lbl_about, b'Height', 103)
    lbl_url = _find_obj(form, b'lblURL')
    _set_int(lbl_url, b'Left', 44)
    _set_int(lbl_url, b'Width', 156)
    _set_int(lbl_url, b'Top', 111)
    _set_int(lbl_url, b'Height', 17)
    lbl_url.set(b'Font.Charset', FONT_CHARSET, D.VA_IDENT)
    lbl_url.set(b'Font.Name', FONT_NAME, D.VA_STRING)
    lbl_url.set(b'Font.Height', FONT_HEIGHT, D.VA_INT8)
    # lblURL 的 Caption（网址）保持原样
    return _dump_form(form)


def localize_options_form(data):
    """TfmOptions：标题、分组框、复选框、按钮，并适当加宽。"""
    form = D.parse(data)
    _set_text(form, b'Caption', T.OPTIONS_CAPTION)
    _set_form_font(form)
    _set_int(form, b'ClientWidth', 190)
    gb1 = _find_obj(form, b'gbFileAssociation')
    _set_text(gb1, b'Caption', T.OPTIONS_GROUP_ASSOCIATION)
    _set_int(gb1, b'Width', 176)
    cb1 = _find_obj(form, b'cbFileAssocIMG')
    _set_text(cb1, b'Caption', T.OPTIONS_FILE_ASSOC)
    _set_int(cb1, b'Width', 160)
    bn_ok = _find_obj(form, b'bnOk')
    _set_text(bn_ok, b'Caption', T.OPTIONS_OK)
    bn_cancel = _find_obj(form, b'bnCancel')
    _set_text(bn_cancel, b'Caption', T.OPTIONS_CANCEL)
    _set_int(bn_cancel, b'Left', 103)
    gb2 = _find_obj(form, b'gbGeneral')
    _set_text(gb2, b'Caption', T.OPTIONS_GROUP_GENERAL)
    _set_int(gb2, b'Width', 176)
    cb2 = _find_obj(form, b'cbShowSplash')
    _set_text(cb2, b'Caption', T.OPTIONS_SHOW_SPLASH)
    _set_int(cb2, b'Width', 160)
    return _dump_form(form)


def localize_main_form(data):
    """TfmMain：字体、列表行高、菜单/右键菜单（禁用自动热键改写）。"""
    form = D.parse(data)
    _set_form_font(form)
    lb = _find_obj(form, b'lbDisplay')
    _set_int(lb, b'ItemHeight', T.LIST_ITEM_HEIGHT)
    # 菜单标题已经自带 (&X)，禁止 VCL 再自动插入 &
    for menu_name in (b'mmMenu', b'pmMenu'):
        menu = _find_obj(form, menu_name)
        menu.props.append((b'AutoHotkeys', D.VA_IDENT, b'maManual'))
    for name, text in T.MENU_CAPTIONS.items():
        item = _find_obj(form, name.encode('ascii'))
        if item is None:
            raise BuildError('菜单项未找到：%s' % name)
        _set_text(item, b'Caption', text)
    return _dump_form(form)


# ---------------------------------------------------------------------------
# RT_STRING 资源表
# ---------------------------------------------------------------------------
def parse_rt_string(raw):
    pos = 0
    entries = []
    for _ in range(16):
        if pos + 2 > len(raw):
            entries.append('')
            continue
        length = struct.unpack_from('<H', raw, pos)[0]
        pos += 2
        entries.append(raw[pos:pos + length * 2].decode('utf-16le'))
        pos += length * 2
    if any(b != 0 for b in raw[pos:]):
        raise BuildError('RT_STRING 资源尾部存在非零数据')
    return entries


def build_rt_string(block_id, raw):
    entries = parse_rt_string(raw)
    for index, text in T.RT_STRING_TABLES[block_id].items():
        entries[index] = text
    out = bytearray()
    for text in entries:
        data = text.encode('utf-16le')
        if len(data) // 2 >= 65536:
            raise BuildError('RT_STRING 条目过长')
        out += struct.pack('<H', len(data) // 2) + data
    return bytes(out)


# ---------------------------------------------------------------------------
# PE 资源 / 节修补
# ---------------------------------------------------------------------------
def _align(value, alignment):
    return (value + alignment - 1) // alignment * alignment


def _collect_resource_leaves(pe):
    """返回 {资源路径: (RVA, 大小, 数据目录项文件偏移)}。"""
    leaves = {}

    def walk(entries, path=''):
        for entry in entries:
            name = entry.name.decode() if entry.name is not None else str(entry.struct.Id)
            full = path + '/' + name
            if hasattr(entry, 'directory'):
                walk(entry.directory.entries, full)
            else:
                data = entry.data.struct
                leaves[full] = (data.OffsetToData, data.Size, data.get_file_offset())

    walk(pe.DIRECTORY_ENTRY_RESOURCE.entries)
    return leaves


def _read_resource(raw, pe, leaf):
    rva, size, _entry_off = leaf
    off = pe.get_offset_from_rva(rva)
    return bytes(raw[off:off + size])


def _check_unpacked_original(pe, raw, base):
    """确认输入是 IMG Tool 2.0 的原版（未汉化）脱壳程序。"""
    if any(s.Name.rstrip(b'\x00').lower() == b'.zh' for s in pe.sections):
        raise BuildError('输入文件已经包含汉化节 .zh，请提供原版 IMGTool.exe（不要传入已汉化版本）。')
    try:
        off = pe.get_offset_from_rva(0x45F18C - base)
        length = struct.unpack_from('<I', raw, off - 4)[0]
        marker = raw[off:off + length]
    except Exception as exc:
        raise BuildError('输入文件不是预期的 IMG Tool 2.0 原版程序：%s' % exc) from exc
    if marker != b'IMG Tool v2.0 - About':
        raise BuildError(
            '输入文件不是原版 IMG Tool 2.0（或已被汉化/修改过）。'
            '请提供原版 IMGTool.exe。')


def localize_executable(base_exe, output_exe):
    """对“已写入版本信息的脱壳原版”做汉化修补，写出新的 PE 文件。"""
    with pefile.PE(base_exe) as pe:
        return _localize_executable(pe, base_exe, output_exe)


def _localize_executable(pe, base_exe, output_exe):
    base = pe.OPTIONAL_HEADER.ImageBase
    raw = bytearray(open(base_exe, 'rb').read())
    if not hasattr(pe, 'DIRECTORY_ENTRY_RESOURCE'):
        raise BuildError('输入文件缺少资源目录')
    leaves = _collect_resource_leaves(pe)
    _check_unpacked_original(pe, raw, base)

    for required in ('/10/TFMABOUT/0', '/10/TFMOPTIONS/0', '/10/TFMMAIN/0'):
        if required not in leaves:
            raise BuildError('输入文件缺少必要资源：%s' % required)
    for block_id in T.RT_STRING_TABLES:
        if ('/6/%d/0' % block_id) not in leaves:
            raise BuildError('输入文件缺少 RT_STRING 资源块：%d' % block_id)

    last = pe.sections[-1]
    next_rva = _align(last.VirtualAddress + max(last.Misc_VirtualSize, last.SizeOfRawData), 0x1000)

    # --- 新节内容：先放重定位后的字符串常量，再放重建后的资源 ---
    zh = bytearray()
    new_rvas = {}       # 旧字符串 VA -> (新字符串首字符 VA, 原文字节, 新文本)

    def alloc(blob, alignment):
        while len(zh) % alignment:
            zh.append(0)
        off = len(zh)
        zh.extend(blob)
        return off

    # AnsiString 常量与 PChar 标题共用 [引用计数][长度][字符][NUL] 布局；
    # 指针都指向首字符，因此对两种用途都有效。
    literal_items = list(T.ASTR_LITERALS.items()) + list(T.PCHAR_LITERALS.items())
    for old_va, text in literal_items:
        if old_va in T.ASTR_LITERALS:
            off = pe.get_offset_from_rva(old_va - base)
            n = struct.unpack_from('<I', raw, off - 4)[0]
            orig = raw[off:off + n].decode('latin1')
        else:
            off = pe.get_offset_from_rva(old_va - base)
            end = raw.index(b'\x00', off)
            orig = raw[off:end].decode('latin1')
        gbk = text.encode('gbk')
        blob = struct.pack('<II', 0xFFFFFFFF, len(gbk)) + gbk + b'\x00'
        pos = alloc(blob, 4)
        new_rvas[old_va] = (base + next_rva + pos + 8, orig, text)

    # 重建资源：三个窗体 + RT_STRING 块（保持固定顺序以保证可复现）
    res_plan = [
        ('/10/TFMABOUT/0', localize_about_form(_read_resource(raw, pe, leaves['/10/TFMABOUT/0']))),
        ('/10/TFMOPTIONS/0', localize_options_form(_read_resource(raw, pe, leaves['/10/TFMOPTIONS/0']))),
        ('/10/TFMMAIN/0', localize_main_form(_read_resource(raw, pe, leaves['/10/TFMMAIN/0']))),
    ]
    for block_id in sorted(T.RT_STRING_TABLES):
        key = '/6/%d/0' % block_id
        res_plan.append((key, build_rt_string(block_id, _read_resource(raw, pe, leaves[key]))))

    res_alloc = {}
    for key, blob in res_plan:
        pos = alloc(blob, 16)
        res_alloc[key] = (next_rva + pos, len(blob))

    # --- 修补原映像中的字符串指针（仅 4 字节绝对地址引用） ---
    patched = 0
    for old_va, (new_va, orig, _text) in new_rvas.items():
        pattern = struct.pack('<I', old_va)
        idx = 0
        count = 0
        while True:
            idx = raw.find(pattern, idx)
            if idx == -1:
                break
            raw[idx:idx + 4] = struct.pack('<I', new_va)
            count += 1
            idx += 4
        if count == 0:
            raise BuildError('未找到字符串 %#x 的引用（%r）' % (old_va, orig))
        patched += count

    # --- 更新被重建资源的资源数据目录项，使其指向 .zh 中的新数据 ---
    for key, (new_rva, size) in res_alloc.items():
        _old_rva, _old_size, entry_off = leaves[key]
        struct.pack_into('<IIII', raw, entry_off, new_rva, size, 0, 0)

    # --- 追加 .zh 节并更新 PE 头 ---
    raw_aligned = _align(len(zh), 0x200)
    zh.extend(b'\x00' * (raw_aligned - len(zh)))
    new_raw_ptr = len(raw)
    if new_raw_ptr % 0x200:
        raise BuildError('输入文件大小未按 0x200 对齐')
    new_vsize = len(zh)
    raw.extend(zh)

    e_lfanew = pe.DOS_HEADER.e_lfanew
    nsec = pe.FILE_HEADER.NumberOfSections
    sec_off = e_lfanew + 4 + 20 + pe.FILE_HEADER.SizeOfOptionalHeader + nsec * 40
    if sec_off + 40 > pe.OPTIONAL_HEADER.SizeOfHeaders:
        raise BuildError('PE 头没有空间容纳新的节表项')
    header = struct.pack(
        '<8sIIIIIIHHI',
        b'.zh\x00\x00\x00\x00\x00', new_vsize, next_rva, raw_aligned, new_raw_ptr,
        0, 0, 0, 0, 0x40000040,  # INITIALIZED_DATA | MEM_READ
    )
    raw[sec_off:sec_off + 40] = header
    struct.pack_into('<H', raw, e_lfanew + 6, nsec + 1)
    new_size_image = _align(next_rva + new_vsize, 0x1000)
    struct.pack_into('<I', raw, e_lfanew + 24 + 56, new_size_image)       # SizeOfImage
    opt_init_off = e_lfanew + 24 + 8
    old_init = struct.unpack_from('<I', raw, opt_init_off)[0]
    struct.pack_into('<I', raw, opt_init_off, old_init + raw_aligned)     # SizeOfInitializedData

    with open(output_exe, 'wb') as fh:
        fh.write(raw)
    return {'literals': len(new_rvas), 'patched_refs': patched,
            'resources': len(res_alloc), 'size': len(raw)}


# ---------------------------------------------------------------------------
# 构建流水线
# ---------------------------------------------------------------------------
def _is_upx_packed(path):
    with pefile.PE(path, fast_load=True) as pe:
        return any(s.Name.rstrip(b'\x00') in (b'UPX0', b'UPX1') for s in pe.sections)


def add_version_info(rcedit, path):
    """用 rcedit 写入 RT_VERSION。必须在 localize_executable 之前对脱壳原版执行。"""
    args = [rcedit, path,
            '--set-file-version', T.FILE_VERSION,
            '--set-product-version', T.PRODUCT_VERSION]
    for key in T.VERSION_STRING_ORDER:
        args += ['--set-version-string', key, T.VERSION_INFO[key]]
    _run(args, 'rcedit 写入版本信息')


def build(original_exe, out_dir, upx, rcedit, readme_path,
          compress=True, log=print):
    """从原版 IMGTool.exe 构建简体中文版。

    返回构建信息字典（输出文件、大小、SHA-256）。
    """
    if not os.path.isfile(original_exe):
        raise BuildError('找不到原版程序：%s' % original_exe)
    if not os.path.isfile(readme_path):
        raise BuildError('找不到中文 ReadMe：%s' % readme_path)
    if not _is_pe_file(original_exe):
        raise BuildError('输入文件不是有效的 Windows PE 程序：%s' % original_exe)

    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='imgtool_zh_') as work:
        unpacked = os.path.join(work, 'unpacked.exe')
        versioned = os.path.join(work, 'versioned.exe')
        proto = os.path.join(work, 'IMGTool_zh_proto.exe')

        shutil.copyfile(original_exe, unpacked)
        packed = _is_upx_packed(unpacked)
        if packed:
            log('[1/5] 脱壳原版程序（UPX -d）...')
            _run([upx, '-d', unpacked], 'UPX 脱壳')
        else:
            log('[1/5] 输入已是脱壳程序，跳过 UPX -d。')

        log('[2/5] 写入版本信息资源（rcedit）...')
        shutil.copyfile(unpacked, versioned)
        add_version_info(rcedit, versioned)

        log('[3/5] 写入简体中文窗体、RT_STRING 与字符串常量...')
        stats = localize_executable(versioned, proto)
        log('      重定位字符串 %(literals)d 条，修补引用 %(patched_refs)d 处，'
            '重建资源 %(resources)d 个' % stats)

        if compress:
            log('[4/5] UPX -9 压缩并校验...')
            _run([upx, '-9', proto], 'UPX 压缩')
            _run([upx, '-t', proto], 'UPX 校验')
        else:
            log('[4/5] 跳过 UPX 压缩（--no-compress）。')

        target_exe = os.path.join(out_dir, 'IMGTool.exe')
        target_readme = os.path.join(out_dir, 'ReadMe.txt')
        shutil.copyfile(proto, target_exe)
        shutil.copyfile(readme_path, target_readme)

    data = open(target_exe, 'rb').read()
    sha256 = hashlib.sha256(data).hexdigest()
    log('[5/5] 已输出：%s（%d 字节）' % (target_exe, len(data)))
    log('      SHA-256：%s' % sha256)
    return {'exe': target_exe, 'readme': target_readme,
            'size': len(data), 'sha256': sha256}


def _is_pe_file(path):
    try:
        with open(path, 'rb') as fh:
            return fh.read(2) == b'MZ'
    except OSError:
        return False
