"""
rbxl_unservice.py <in.rbxl> <out.rbxm> [Class ...]

Studio can load a place file from disk with game:GetObjects("rbxasset://<file>") when a copy sits in its content
folder, but the roots that are un-creatable services (Workspace, StarterGui, StarterPack) are dropped. This rewrites
those INST chunks as plain Folders, so everything in a purchased pack place (UI in StarterGui, effects in Workspace)
comes through as real instances. Default classes: Workspace StarterGui StarterPack Terrain (a Terrain under a Folder fails the whole load).

Then: copy <out.rbxm> to %LOCALAPPDATA%/Roblox/Versions/<running version>/content/kitpacks/ and in Studio (plugin
context) `game:GetObjects("rbxasset://kitpacks/<out.rbxm>")`. Pure Python, no installs (zstd chunks need `zstandard`).
"""
import struct
import sys


def lz4_block(src: bytes, size: int) -> bytes:
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]
        i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        out += src[i : i + lit]
        i += lit
        if i >= n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        length = token & 15
        if length == 15:
            while True:
                b = src[i]
                i += 1
                length += b
                if b != 255:
                    break
        length += 4
        start = len(out) - offset
        for k in range(length):
            out.append(out[start + k])
    assert len(out) == size, (len(out), size)
    return bytes(out)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    classes = set(sys.argv[3:]) or {"Workspace", "StarterGui", "StarterPack", "Terrain"}
    data = open(src, "rb").read()
    assert data[:8] == b"<roblox!", "not a binary Roblox file"
    out = bytearray(data[:32])
    i = 32
    renamed = []
    while i < len(data):
        name = data[i : i + 4]
        comp, size = struct.unpack_from("<II", data, i + 4)
        body = data[i + 16 : i + 16 + (comp or size)]
        chunk_end = i + 16 + (comp or size)
        if name == b"INST":
            if comp == 0:
                raw = body
            elif body[:4] == b"\x28\xb5\x2f\xfd":
                import zstandard

                raw = zstandard.ZstdDecompressor().decompress(body, max_output_size=size)
            else:
                raw = lz4_block(body, size)
            class_id, name_len = struct.unpack_from("<II", raw, 0)
            class_name = raw[8 : 8 + name_len].decode()
            if class_name in classes:
                rest = raw[8 + name_len :]
                is_service = rest[0]
                (count,) = struct.unpack_from("<I", rest, 1)
                referents = rest[5 : 5 + count * 4]
                new = struct.pack("<II", class_id, 6) + b"Folder" + bytes([0]) + struct.pack("<I", count) + referents
                out += name + struct.pack("<III", 0, len(new), 0) + new
                renamed.append(f"{class_name} x{count} (service={is_service})")
                i = chunk_end
                continue
        out += data[i:chunk_end]
        i = chunk_end
    open(dst, "wb").write(out)
    print("renamed:", ", ".join(renamed) or "nothing")


main()
