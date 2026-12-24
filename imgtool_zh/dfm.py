#!/usr/bin/env python3
"""Minimal Delphi TPF0 binary DFM reader/writer with exact round-trip support."""
import struct, sys

VA_NULL = 0
VA_LIST = 1
VA_INT8 = 2
VA_INT16 = 3
VA_INT32 = 4
VA_EXTENDED = 5
VA_STRING = 6
VA_IDENT = 7
VA_FALSE = 8
VA_TRUE = 9
VA_BINARY = 10
VA_SET = 11
VA_LSTRING = 12
VA_NIL = 13
VA_COLLECTION = 14
VA_SINGLE = 15
VA_CURRENCY = 16
VA_DATE = 17
VA_WSTRING = 18
VA_INT64 = 19
VA_UTF8 = 20
VA_DOUBLE = 21


class Reader:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def u8(self):
        b = self.d[self.p]
        self.p += 1
        return b

    def read(self, n):
        b = self.d[self.p:self.p + n]
        if len(b) != n:
            raise EOFError(f"need {n} at {self.p}")
        self.p += n
        return b

    def i32(self):
        return struct.unpack('<i', self.read(4))[0]

    def sstr(self):
        n = self.u8()
        b = self.read(n)
        return b


class Obj:
    def __init__(self, cls, name):
        self.cls = cls      # bytes (shortstring content)
        self.name = name    # bytes
        self.props = []     # list of (name_bytes, type_byte, value)
        self.children = []  # list of Obj

    def get(self, name):
        for n, t, v in self.props:
            if n == name:
                return (t, v)
        return None

    def set(self, name, value, typ=None):
        for i, (n, t, v) in enumerate(self.props):
            if n == name:
                self.props[i] = (n, typ if typ is not None else t, value)
                return
        raise KeyError(f"prop {name!r} not found in {self.cls!r} {self.name!r}")
    def find(self, name):
        for c in self.children:
            if c.name == name:
                return c
        return None


class CollectionItem:
    def __init__(self, cls):
        self.cls = cls  # bytes (may be empty)
        self.props = []


class Collection:
    def __init__(self, items=None):
        self.items = items or []


def read_value(r):
    pos = r.p
    t = r.u8()
    if t == VA_NULL:
        v = None
    elif t == VA_LIST:
        items = []
        while True:
            if r.d[r.p] == VA_NULL:
                r.p += 1
                break
            items.append(read_value(r))
        v = items
    elif t == VA_INT8:
        v = struct.unpack('<b', r.read(1))[0]
    elif t == VA_INT16:
        v = struct.unpack('<h', r.read(2))[0]
    elif t == VA_INT32:
        v = r.i32()
    elif t == VA_EXTENDED:
        v = r.read(10)
    elif t == VA_STRING:
        v = r.sstr()
    elif t == VA_IDENT:
        v = r.sstr()
    elif t == VA_FALSE:
        v = False
    elif t == VA_TRUE:
        v = True
    elif t == VA_BINARY:
        n = r.i32()
        v = r.read(n)
    elif t == VA_SET:
        items = []
        while r.d[r.p] != 0:
            items.append(r.sstr())
        r.p += 1
        v = items
    elif t == VA_LSTRING:
        n = r.i32()
        v = r.read(n)
    elif t == VA_NIL:
        v = None
    elif t == VA_COLLECTION:
        items = []
        while True:
            b = r.d[r.p]
            if b == VA_NULL:
                r.p += 1
                break
            if b != VA_LIST:
                raise ValueError(f"unexpected collection prefix {b} at {r.p}")
            r.p += 1
            props = []
            while True:
                pn = r.sstr()
                if len(pn) == 0:
                    break
                pt, pv, _ = read_value(r)
                props.append((pn, pt, pv))
            items.append(props)
        v = Collection(items)
    elif t == VA_SINGLE:
        v = r.read(4)
    elif t == VA_CURRENCY:
        v = r.read(8)
    elif t == VA_DATE:
        v = r.read(8)
    elif t == VA_WSTRING:
        n = r.i32()
        v = r.read(n * 2)
    elif t == VA_INT64:
        v = r.read(8)
    elif t == VA_UTF8:
        n = r.i32()
        v = r.read(n)
    elif t == VA_DOUBLE:
        v = r.read(8)
    else:
        raise ValueError(f"unknown value type {t} at {pos}")
    return (t, v, pos)


def write_value(out, t, v):
    out.append(t)
    if t == VA_NULL:
        pass
    elif t == VA_LIST:
        for it_t, it_v, _ in v:
            write_value(out, it_t, it_v)
        out.append(VA_NULL)
    elif t == VA_INT8:
        out += struct.pack('<b', v)
    elif t == VA_INT16:
        out += struct.pack('<h', v)
    elif t == VA_INT32:
        out += struct.pack('<i', v)
    elif t in (VA_EXTENDED, VA_SINGLE, VA_CURRENCY, VA_DATE, VA_INT64, VA_DOUBLE):
        out += v
    elif t in (VA_STRING, VA_IDENT):
        out.append(len(v)); out += v
    elif t in (VA_FALSE, VA_TRUE, VA_NIL):
        pass
    elif t == VA_BINARY:
        out += struct.pack('<i', len(v)); out += v
    elif t == VA_SET:
        for s in v:
            out.append(len(s)); out += s
        out.append(0)
    elif t == VA_LSTRING:
        out += struct.pack('<i', len(v)); out += v
    elif t == VA_WSTRING:
        out += struct.pack('<i', len(v) // 2); out += v
    elif t == VA_UTF8:
        out += struct.pack('<i', len(v)); out += v
    elif t == VA_COLLECTION:
        for props in v.items:
            out.append(VA_LIST)
            for pn, pt, pv in props:
                out.append(len(pn)); out += pn
                write_value(out, pt, pv)
            out.append(0)
        out.append(VA_NULL)
    else:
        raise ValueError(f"cannot write type {t}")


def read_obj(r):
    cls = r.sstr()
    name = r.sstr()
    o = Obj(cls, name)
    while True:
        pn = r.sstr()
        if len(pn) == 0:
            break
        t, v, pos = read_value(r)
        o.props.append((pn, t, v))
    while True:
        if r.d[r.p] == 0:
            r.p += 1
            break
        o.children.append(read_obj(r))
    return o


def parse(data):
    r = Reader(data)
    sig = r.read(4)
    assert sig == b'TPF0', sig
    o = read_obj(r)
    if r.p != len(data):
        print(f"WARNING trailing {len(data)-r.p} bytes", file=sys.stderr)
    return o


def write_obj(out, o):
    out.append(len(o.cls)); out += o.cls
    out.append(len(o.name)); out += o.name
    for pn, t, v in o.props:
        out.append(len(pn)); out += pn
        write_value(out, t, v)
    out.append(0)
    for c in o.children:
        write_obj(out, c)
    out.append(0)


def emit(d, indent=0, lines=None, skip_binary=True):
    if lines is None:
        lines = []
    sp = '  ' * indent
    def sv(b):
        return b.decode('latin1')
    lines.append(f"{sp}object {sv(d.cls)} {sv(d.name)}")
    for pn, t, v in d.props:
        if t == VA_BINARY:
            lines.append(f"{sp}  {sv(pn)} = <binary {len(v)} bytes>")
        elif t == VA_LIST:
            lines.append(f"{sp}  {sv(pn)} = (")
            for it in v:
                _, iv, _ = it
                lines.append(f"{sp}    {it[0]}: {sv(iv) if isinstance(iv, bytes) else iv!r}")
            lines.append(f"{sp}  )")
        elif t == VA_COLLECTION:
            lines.append(f"{sp}  {sv(pn)} = collection({len(v.items)})")
            for i, props in enumerate(v.items):
                lines.append(f"{sp}    item {i}:")
                for pn2, pt2, pv2 in props:
                    val = sv(pv2) if isinstance(pv2, bytes) else (f"<binary {len(pv2)}>" if pt2 == VA_BINARY else repr(pv2))
                    lines.append(f"{sp}      {sv(pn2)} = [{pt2}] {val}")
        else:
            lines.append(f"{sp}  {sv(pn)} = [{t}] {sv(v) if isinstance(v, bytes) else v!r}")
    for c in d.children:
        emit(c, indent + 1, lines)
    lines.append(f"{sp}end")
    return lines


if __name__ == '__main__':
    for fn in sys.argv[1:]:
        data = open(fn, 'rb').read()
        o = parse(data)
        out = bytearray(b'TPF0'); write_obj(out, o)
        ok = bytes(out) == data
        print(f"===== {fn} roundtrip={ok} =====")
        print('\n'.join(emit(o)))
