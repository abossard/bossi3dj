"""Pure-Python + NumPy scanline OpenEXR reader (NONE, ZIPS, ZIP) and uncompressed FLOAT32 EXR writer."""
import struct
import zlib

import numpy as np

EXR_MAGIC = 20000630
COMP_NONE = 0
COMP_ZIPS = 2
COMP_ZIP = 3

PIXEL_UINT = 0
PIXEL_HALF = 1
PIXEL_FLOAT = 2

_DTYPES = {PIXEL_UINT: np.dtype("<u4"), PIXEL_HALF: np.dtype("<f2"), PIXEL_FLOAT: np.dtype("<f4")}
_BSIZES = {PIXEL_UINT: 4, PIXEL_HALF: 2, PIXEL_FLOAT: 4}


def _reconstruct_zip(raw: bytes) -> bytes:
    """Invert OpenEXR ZIP predictor and byte-interleave."""
    arr = np.frombuffer(raw, dtype=np.uint8).copy()
    if arr.size > 1:
        # OpenEXR predictor: t[i] = (t[i-1] + t[i] - 128) & 0xff
        # Equivalent vectorized prefix sum: t[0] unchanged, for i>=1 delta = t[i] - 128 (mod 256)
        deltas = np.empty(arr.size, dtype=np.int32)
        deltas[0] = arr[0]
        deltas[1:] = arr[1:].astype(np.int32) - 128
        arr = (np.cumsum(deltas) & 0xFF).astype(np.uint8)
    n = arr.size
    half = (n + 1) // 2
    out = np.empty(n, dtype=np.uint8)
    out[0::2] = arr[:half]
    out[1::2] = arr[half:]
    return out.tobytes()


def read_exr(path: str) -> tuple[dict[str, np.ndarray], dict]:
    """Read a scanline OpenEXR file (NONE, ZIPS, or ZIP) into float32 arrays per channel and header metadata."""
    with open(path, "rb") as f:
        data = f.read()
    magic, version = struct.unpack_from("<II", data, 0)
    if magic != EXR_MAGIC:
        raise ValueError(f"not an OpenEXR file: {path}")
    if version & 0x00000200:
        raise ValueError(f"tiled EXR unsupported: {path}")

    off = 8
    attrs: dict[str, tuple[str, bytes]] = {}
    while data[off] != 0:
        ne = data.index(b"\x00", off)
        name = data[off:ne].decode("utf-8")
        off = ne + 1
        te = data.index(b"\x00", off)
        atype = data[off:te].decode("utf-8")
        off = te + 1
        size = struct.unpack_from("<I", data, off)[0]
        off += 4
        attrs[name] = (atype, data[off:off + size])
        off += size
    off += 1  # terminating NUL

    ch_bytes = attrs["channels"][1]
    channels: list[tuple[str, int]] = []
    coff = 0
    while ch_bytes[coff] != 0:
        ce = ch_bytes.index(b"\x00", coff)
        cname = ch_bytes[coff:ce].decode("utf-8")
        coff = ce + 1
        ptype = struct.unpack_from("<i", ch_bytes, coff)[0]
        coff += 16  # ptype(4) + pLinear(1) + reserved(3) + xSampling(4) + ySampling(4)
        channels.append((cname, ptype))

    x0, y0, x1, y1 = struct.unpack_from("<4i", attrs["dataWindow"][1], 0)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    comp = attrs["compression"][1][0]
    if comp not in (COMP_NONE, COMP_ZIPS, COMP_ZIP):
        raise ValueError(f"unsupported EXR compression {comp} in {path}")

    lines_per_block = 16 if comp == COMP_ZIP else 1
    n_blocks = (h + lines_per_block - 1) // lines_per_block
    offsets = struct.unpack_from(f"<{n_blocks}Q", data, off)

    out = {cname: np.empty((h, w), dtype=np.float32) for cname, _ in channels}
    for boff in offsets:
        y_start, psize = struct.unpack_from("<ii", data, boff)
        payload = data[boff + 8:boff + 8 + psize]
        row0 = y_start - y0
        nrows = min(lines_per_block, h - row0)
        if comp in (COMP_ZIPS, COMP_ZIP):
            expected_bytes = sum(w * _BSIZES[pt] for _, pt in channels) * nrows
            if psize < expected_bytes:
                payload = _reconstruct_zip(zlib.decompress(payload))
        pos = 0
        for r in range(nrows):
            row = row0 + r
            for cname, ptype in channels:
                arr = np.frombuffer(payload, dtype=_DTYPES[ptype], count=w, offset=pos)
                out[cname][row] = arr.astype(np.float32)
                pos += w * _BSIZES[ptype]

    meta = {
        "width": w,
        "height": h,
        "compression": comp,
        "channels": [c for c, _ in channels],
    }
    for k in ("vork:color_space", "vork:reference_domain"):
        if k in attrs:
            meta[k] = attrs[k][1].decode("utf-8", errors="replace")
    return out, meta


def write_exr_depth(path: str, depth_m: np.ndarray) -> None:
    """Write a single-channel uncompressed FLOAT32 scanline EXR (compatible with encode_passes.read_exr_depth)."""
    arr = np.ascontiguousarray(depth_m, dtype="<f4")
    if arr.ndim != 2:
        raise ValueError("depth_m must be 2D (H, W)")
    h, w = arr.shape

    def attr(name: str, atype: str, val: bytes) -> bytes:
        return name.encode() + b"\x00" + atype.encode() + b"\x00" + struct.pack("<I", len(val)) + val

    chlist = b"Z\x00" + struct.pack("<iB3xii", PIXEL_FLOAT, 0, 1, 1) + b"\x00"
    box = struct.pack("<4i", 0, 0, w - 1, h - 1)
    header = (
        struct.pack("<II", EXR_MAGIC, 2)
        + attr("channels", "chlist", chlist)
        + attr("compression", "compression", bytes([COMP_NONE]))
        + attr("dataWindow", "box2i", box)
        + attr("displayWindow", "box2i", box)
        + attr("lineOrder", "lineOrder", bytes([0]))
        + attr("pixelAspectRatio", "float", struct.pack("<f", 1.0))
        + attr("screenWindowCenter", "v2f", struct.pack("<2f", 0.0, 0.0))
        + attr("screenWindowWidth", "float", struct.pack("<f", 1.0))
        + b"\x00"
    )

    row_bytes = w * 4
    table_off = len(header)
    data_start = table_off + h * 8
    offsets = [data_start + y * (8 + row_bytes) for y in range(h)]

    with open(path, "wb") as f:
        f.write(header)
        f.write(struct.pack(f"<{h}Q", *offsets))
        for y in range(h):
            f.write(struct.pack("<ii", y, row_bytes))
            f.write(arr[y].tobytes())
