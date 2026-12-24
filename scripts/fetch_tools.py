#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载构建 IMG Tool 2.0 简体中文版所需的第三方工具到 .tools/。

下载内容（均来自各自官方 GitHub Releases）：
  - UPX 5.0.2 win64（解压到 .tools/upx-5.0.2-win64/）
  - rcedit 2.0.0 x64（.tools/rcedit-x64.exe）

脚本会校验 SHA-256；已存在且校验通过的文件会跳过下载。
这些工具不随源码仓库分发。
"""
import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(ROOT, '.tools')
USER_AGENT = 'imgtool-zh-build/1.0'

UPX_URL = 'https://github.com/upx/upx/releases/download/v5.0.2/upx-5.0.2-win64.zip'
UPX_ZIP_SHA256 = '1cff6d6ee01c404d4a1ae56003056bd4cfa28d0a5cea1d0950daaf872a4facc9'
UPX_EXE_SHA256 = '3638bfe45ee552b57dc8c5af39c5e0f317ff83748dbf6326a0cdcccb2fd52da4'

RCEDIT_URL = 'https://github.com/electron/rcedit/releases/download/v2.0.0/rcedit-x64.exe'
RCEDIT_SHA256 = '3e7801db1a5edbec91b49a24a094aad776cb4515488ea5a4ca2289c400eade2a'


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def download(url, dest, expected_sha256, label):
    """下载 url 到 dest，并校验 SHA-256。"""
    print('下载 %s ...' % label)
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    tmp = dest + '.part'
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, 'wb') as out:
            shutil.copyfileobj(resp, out)
        actual = sha256_file(tmp)
        if actual != expected_sha256:
            raise RuntimeError('%s SHA-256 不匹配：期望 %s，实际 %s'
                               % (label, expected_sha256, actual))
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def main():
    os.makedirs(TOOLS_DIR, exist_ok=True)
    failed = False

    # --- UPX ---
    upx_exe = os.path.join(TOOLS_DIR, 'upx-5.0.2-win64', 'upx.exe')
    if os.path.isfile(upx_exe) and sha256_file(upx_exe) == UPX_EXE_SHA256:
        print('UPX 已存在且校验通过，跳过。')
    else:
        try:
            with tempfile.TemporaryDirectory(prefix='imgtool_zh_tools_') as tmpdir:
                zip_path = os.path.join(tmpdir, 'upx.zip')
                download(UPX_URL, zip_path, UPX_ZIP_SHA256, 'UPX 5.0.2 win64')
                with zipfile.ZipFile(zip_path) as zf:
                    zf.extractall(TOOLS_DIR)
            if not os.path.isfile(upx_exe) or sha256_file(upx_exe) != UPX_EXE_SHA256:
                raise RuntimeError('解压后的 upx.exe 校验失败')
            print('UPX 就绪：%s' % upx_exe)
        except Exception as exc:
            failed = True
            print('UPX 获取失败：%s' % exc, file=sys.stderr)

    # --- rcedit ---
    rcedit_exe = os.path.join(TOOLS_DIR, 'rcedit-x64.exe')
    if os.path.isfile(rcedit_exe) and sha256_file(rcedit_exe) == RCEDIT_SHA256:
        print('rcedit 已存在且校验通过，跳过。')
    else:
        try:
            os.makedirs(TOOLS_DIR, exist_ok=True)
            download(RCEDIT_URL, rcedit_exe, RCEDIT_SHA256, 'rcedit 2.0.0 x64')
            print('rcedit 就绪：%s' % rcedit_exe)
        except Exception as exc:
            failed = True
            print('rcedit 获取失败：%s' % exc, file=sys.stderr)

    if failed:
        print('部分工具获取失败；也可手动下载后放置到 .tools/ 对应位置，'
              '或通过 --upx / --rcedit 指定可执行文件路径。', file=sys.stderr)
        return 1
    print('全部工具已就绪。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
