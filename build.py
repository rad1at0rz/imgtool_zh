#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 IMG Tool 2.0 简体中文版。

用法：
    python build.py --original "C:\\path\\to\\原版\\IMGTool.exe" --out dist

原版 IMGTool.exe（UPX 压缩版或已脱壳版均可）需要由使用者自行提供；
本仓库只包含汉化源码、翻译文本与构建脚本。
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from imgtool_zh import builder  # noqa: E402


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description='构建 IMG Tool 2.0 简体中文版（仅含汉化，不包含原版程序）')
    parser.add_argument(
        '--original', required=True,
        help='原版 IMGTool.exe 路径（UPX 压缩版或已脱壳版均可；请自行提供）')
    parser.add_argument(
        '--out', default=os.path.join(ROOT, 'dist'),
        help='输出目录（默认：仓库下的 dist）')
    parser.add_argument(
        '--upx', default=None,
        help='upx 可执行文件路径（默认：.tools/upx-5.0.2-win64/upx.exe 或 PATH）')
    parser.add_argument(
        '--rcedit', default=None,
        help='rcedit 可执行文件路径（默认：.tools/rcedit-x64.exe 或 PATH）')
    parser.add_argument(
        '--readme', default=os.path.join(ROOT, 'assets', 'ReadMe.txt'),
        help='随成品输出的中文 ReadMe.txt 路径（默认：assets/ReadMe.txt）')
    parser.add_argument(
        '--no-compress', action='store_true',
        help='跳过 UPX 压缩（仅用于调试）')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        upx, rcedit = builder.resolve_tools(ROOT, args.upx, args.rcedit)
        info = builder.build(
            original_exe=os.path.abspath(args.original),
            out_dir=os.path.abspath(args.out),
            upx=upx,
            rcedit=rcedit,
            readme_path=os.path.abspath(args.readme),
            compress=not args.no_compress,
            log=lambda msg: print(msg, flush=True),
        )
    except builder.BuildError as exc:
        print('构建失败：%s' % exc, file=sys.stderr)
        return 1
    print('构建完成：%s' % info['exe'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
