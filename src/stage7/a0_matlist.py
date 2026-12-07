"""List the structure of a MATLAB 5.0 MAT-file without reading its numbers.

Standard library only, so that the same file runs on the author's laptop
(Python 3.10, no numpy) and in the workspace. For every variable it records
the path of each array inside structs and cells, its MATLAB class, its
dimensions, the storage type of its data and the number of bytes the data
occupy. The bytes of numeric, logical and sparse arrays are skipped unread
as values: the zlib stream is decompressed to walk the file, and the payload
of every numeric element is discarded without being converted. Character
arrays are labels and are decoded when they are at most CHAR_LIMIT
characters long; longer ones are recorded by size only.

Usage: python3 -I a0_matlist.py FILE.mat [FILE.mat ...] > structure.json
"""
import json
import os
import struct
import sys
import zlib

CHAR_LIMIT = 200

MI = {1: "miINT8", 2: "miUINT8", 3: "miINT16", 4: "miUINT16", 5: "miINT32",
      6: "miUINT32", 7: "miSINGLE", 9: "miDOUBLE", 12: "miINT64",
      13: "miUINT64", 14: "miMATRIX", 15: "miCOMPRESSED", 16: "miUTF8",
      17: "miUTF16", 18: "miUTF32"}
MX = {1: "cell", 2: "struct", 3: "object", 4: "char", 5: "sparse",
      6: "double", 7: "single", 8: "int8", 9: "uint8", 10: "int16",
      11: "uint16", 12: "int32", 13: "uint32", 14: "int64", 15: "uint64",
      16: "function", 17: "opaque"}


class Stream:
    """Sequential reader over raw bytes or over a zlib stream."""

    def __init__(self, f, nbytes, compressed):
        self.f = f
        self.left = nbytes          # raw bytes left in the file region
        self.compressed = compressed
        self.buf = b""
        self.pos = 0                # bytes consumed from the logical stream
        self.d = zlib.decompressobj() if compressed else None

    def _fill(self, n):
        while len(self.buf) < n:
            if self.compressed:
                if self.left <= 0:
                    tail = self.d.flush()
                    if not tail:
                        break
                    self.buf += tail
                    continue
                chunk = self.f.read(min(1 << 20, self.left))
                self.left -= len(chunk)
                if not chunk:
                    self.left = 0
                    continue
                self.buf += self.d.decompress(chunk)
            else:
                if self.left <= 0:
                    break
                chunk = self.f.read(min(1 << 20, self.left))
                self.left -= len(chunk)
                if not chunk:
                    break
                self.buf += chunk

    def read(self, n):
        self._fill(n)
        if len(self.buf) < n:
            raise EOFError("stream ended early")
        out, self.buf = self.buf[:n], self.buf[n:]
        self.pos += n
        return out

    def skip(self, n):
        # Discard n bytes without keeping or interpreting them.
        while n > 0:
            self._fill(min(n, 1 << 20))
            if not self.buf:
                raise EOFError("stream ended early")
            k = min(n, len(self.buf))
            self.buf = self.buf[k:]
            self.pos += k
            n -= k


def read_tag(s, endian):
    raw = s.read(8)
    first, second = struct.unpack(endian + "II", raw)
    if first >> 16:                 # small data element: data in the tag
        return first & 0xFFFF, first >> 16, raw[4:4 + (first >> 16)], True
    return first, second, None, False


def pad8(n):
    return (8 - n % 8) % 8


def read_element_bytes(s, endian):
    dtype, nbytes, small, is_small = read_tag(s, endian)
    if is_small:
        return dtype, small
    data = s.read(nbytes)
    s.skip(pad8(nbytes))
    return dtype, data


def skip_element(s, endian):
    dtype, nbytes, small, is_small = read_tag(s, endian)
    if is_small:
        return dtype, nbytes
    s.skip(nbytes + pad8(nbytes))
    return dtype, nbytes


def parse_matrix(s, endian, nbytes, path, out, budget):
    """Parse one miMATRIX of nbytes, appending a record per array to out."""
    start = s.pos
    if nbytes == 0:
        out.append({"path": path, "class": "empty", "dims": [0, 0]})
        return
    _, flags = read_element_bytes(s, endian)
    word = struct.unpack(endian + "I", flags[:4])[0]
    mclass = word & 0xFF
    is_complex = bool(word & 0x0800)
    is_logical = bool(word & 0x0200)
    if mclass == 17:                # opaque (MCOS object): skip its body
        rec = {"path": path, "class": "opaque", "dims": None,
               "bytes": nbytes}
        out.append(rec)
        s.skip(nbytes - (s.pos - start))
        return
    _, dims_b = read_element_bytes(s, endian)
    dims = list(struct.unpack(endian + "%di" % (len(dims_b) // 4), dims_b))
    _, name_b = read_element_bytes(s, endian)
    name = name_b.decode("latin-1")
    if path == "" and name:
        path = name
    n_el = 1
    for d in dims:
        n_el *= d
    rec = {"path": path, "class": MX.get(mclass, str(mclass)), "dims": dims}
    if is_logical:
        rec["logical"] = True
    if is_complex:
        rec["complex"] = True
    out.append(rec)
    if len(out) > budget:
        raise RuntimeError("more than %d arrays; raise the budget" % budget)
    if mclass in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
        dt, nb = skip_element(s, endian)          # real part, unread
        rec["storage"] = MI.get(dt, str(dt))
        rec["data_bytes"] = nb
        if is_complex:
            skip_element(s, endian)
    elif mclass == 4:                               # char: decode labels
        dt, data = read_element_bytes(s, endian)
        rec["storage"] = MI.get(dt, str(dt))
        if n_el <= CHAR_LIMIT:
            if dt in (4, 17):
                txt = data.decode("utf-16-le" if endian == "<" else "utf-16-be")
            elif dt == 16:
                txt = data.decode("utf-8")
            else:
                txt = data.decode("latin-1")
            rec["text"] = txt
        else:
            rec["data_bytes"] = len(data)
    elif mclass == 5:                               # sparse: skip ir, jc, pr
        for _ in range(3 + (1 if is_complex else 0)):
            skip_element(s, endian)
    elif mclass == 1:                               # cell
        for i in range(n_el):
            dt, nb, small, is_small = read_tag(s, endian)
            parse_matrix(s, endian, nb, "%s{%d}" % (path, i + 1), out, budget)
    elif mclass in (2, 3):                          # struct or object
        if mclass == 3:
            _, cls = read_element_bytes(s, endian)
            rec["object_class"] = cls.decode("latin-1")
        _, fl = read_element_bytes(s, endian)
        flen = struct.unpack(endian + "i", fl[:4])[0]
        _, fn = read_element_bytes(s, endian)
        fields = [fn[i:i + flen].split(b"\0")[0].decode("latin-1")
                  for i in range(0, len(fn), flen)] if flen else []
        rec["fields"] = fields
        for i in range(n_el):
            for f in fields:
                sub = "%s(%d).%s" % (path, i + 1, f) if n_el > 1 else "%s.%s" % (path, f)
                dt, nb, small, is_small = read_tag(s, endian)
                parse_matrix(s, endian, nb, sub, out, budget)
    consumed = s.pos - start
    if consumed < nbytes:
        s.skip(nbytes - consumed)


def list_file(fn, budget=200000):
    size = os.path.getsize(fn)
    out = {"file": os.path.basename(fn), "size": size, "variables": []}
    with open(fn, "rb") as f:
        head = f.read(128)
        out["header"] = head[:116].rstrip(b" \0").decode("latin-1")
        endian = "<" if head[126:128] == b"IM" else ">"
        version = struct.unpack(endian + "H", head[124:126])[0]
        out["version"] = hex(version)
        pos = 128
        while pos + 8 <= size:
            f.seek(pos)
            dtype, nbytes = struct.unpack(endian + "II", f.read(8))
            recs = []
            if dtype == 15:
                s = Stream(f, nbytes, True)
                idt, inb, _, _ = read_tag(s, endian)
                if idt != 14:
                    raise ValueError("compressed element is not a matrix")
                parse_matrix(s, endian, inb, "", recs, budget)
            elif dtype == 14:
                s = Stream(f, nbytes, False)
                parse_matrix(s, endian, nbytes, "", recs, budget)
            else:
                recs.append({"path": "?", "class": "element %d" % dtype})
            out["variables"].append({"name": recs[0]["path"] if recs else "",
                                     "arrays": recs})
            pos += 8 + nbytes + (pad8(nbytes) if dtype != 15 else 0)
    return out


if __name__ == "__main__":
    print(json.dumps([list_file(fn) for fn in sys.argv[1:]], indent=1))
