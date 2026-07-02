#!/usr/bin/env python3
"""Touhou FDF Part II resource exporter.

Safely exports resources from a local Part II package into a separate output tree.
It preserves original relative directories and replaces wrapper extensions such as
`.xna`/`.dat`/`.rpy` with detected payload extensions when possible.

Part II uses the same TripleDES keys as Part III for graphics/data/replay, but
its Music/Sound `.xna` files are XNA XACT files that are already loadable by the
runtime and should be copied as-is rather than XOR-decoded.

Use only on resources you are authorized to analyze.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Iterable, Optional, Tuple

from Crypto.Cipher import DES3

KEYS = [
    bytes.fromhex("CA90D8D3BCD6F4B4AEC2BC652816BDB7"),  # type 0 graphics/texture
    bytes.fromhex("3D587B4760ECF298322AD505AB9CAFBE"),  # type 1 legacy/unused for Part II music files
    bytes.fromhex("4D3C3F50123A4577898C758F7E9E1187"),  # type 2 text/data/save
    bytes.fromhex("F2A52984E7969423DC50CCE924AEFB4D"),  # type 3 replay
]

PLAIN_COPY_SUFFIXES = {".mp4", ".xnb", ".vdf", ".dll", ".exe", ".config", ".ini", ".bat", ".txt"}
XACT_MAGIC_TO_EXT = {
    b"XGSF": (".xgs", "XACT settings/audio engine"),
    b"WBND": (".xwb", "XACT wave bank"),
    b"SDBK": (".xsb", "XACT sound bank"),
}


def strip_pkcs7(data: bytes) -> bytes:
    if not data:
        return data
    pad = data[-1]
    if 1 <= pad <= 8 and pad <= len(data) and data[-pad:] == bytes([pad]) * pad:
        return data[:-pad]
    return data


def decrypt_3des(data: bytes, resource_type: int) -> bytes:
    cipher = DES3.new(KEYS[resource_type], DES3.MODE_ECB)
    if len(data) % 8 != 0:
        raise ValueError(f"encrypted payload length is not block-aligned: {len(data)}")
    return strip_pkcs7(cipher.decrypt(data))


def looks_text(data: bytes) -> bool:
    if not data:
        return False
    sample = data[:4096]
    for encoding in ("utf-8", "gb18030"):
        try:
            text = sample.decode(encoding)
        except UnicodeDecodeError:
            continue
        if text:
            printable = sum(ch.isprintable() or ch in "\r\n\t" for ch in text)
            if printable / len(text) > 0.85:
                return True
    return False


def detect_extension(data: bytes, fallback: str = ".bin") -> Tuple[str, str]:
    for sig, result in XACT_MAGIC_TO_EXT.items():
        if data.startswith(sig):
            return result
    signatures = [
        (b"\x89PNG\r\n\x1a\n", ".png", "PNG image"),
        (b"DDS ", ".dds", "DDS texture"),
        (b"OggS", ".ogg", "Ogg/Vorbis audio"),
        (b"RIFF", ".wav", "RIFF/WAV-like data"),
        (b"\xff\xd8\xff", ".jpg", "JPEG image"),
        (b"BM", ".bmp", "BMP image"),
        (b"XNB", ".xnb", "XNA/MonoGame content"),
    ]
    for sig, ext, desc in signatures:
        if data.startswith(sig):
            return ext, desc
    if looks_text(data):
        return ".txt", "text"
    return fallback, "binary/unknown"


def infer_type(root: Path, path: Path) -> Optional[int | str]:
    rel = path.relative_to(root).as_posix().lower()
    suffix = path.suffix.lower()
    name = path.name.lower()

    if suffix == ".rpy" or rel.startswith("replay/"):
        return 3
    if rel.startswith("content/graphics/"):
        return 0
    if rel.startswith("content/data/"):
        return 0 if suffix == ".dat" else 2
    if rel.startswith("content/music/"):
        return 2 if name == "00.xna" else "xact"
    if rel.startswith("content/sound/"):
        return "xact"
    return None


def output_path_for(root: Path, out_root: Path, src: Path, payload: bytes, mode: str) -> Tuple[Path, str]:
    rel = src.relative_to(root)
    detected_ext, desc = detect_extension(payload)

    if mode == "keep":
        out_rel = rel
    elif mode == "append":
        out_rel = rel.with_name(rel.name + detected_ext)
    elif mode == "replace":
        if src.suffix.lower() in {".xna", ".dat", ".rpy"}:
            out_rel = rel.with_suffix(detected_ext)
        else:
            out_rel = rel
    else:
        raise ValueError(f"unknown extension mode: {mode}")
    return out_root / out_rel, desc


def iter_inputs(root: Path, inputs: Iterable[str], recursive: bool) -> Iterable[Path]:
    for item in inputs:
        p = Path(item)
        if not p.is_absolute():
            p = root / p
        p = p.resolve()
        if not p.exists():
            print(f"WARN missing: {p}", file=sys.stderr)
            continue
        if p.is_dir():
            pattern = "**/*" if recursive else "*"
            for child in sorted(p.glob(pattern)):
                if child.is_file():
                    yield child.resolve()
        else:
            yield p


def export_one(root: Path, out_root: Path, src: Path, extension_mode: str, overwrite: bool, copy_plain: bool) -> Optional[Path]:
    try:
        src.relative_to(root)
    except ValueError:
        print(f"SKIP outside root: {src}", file=sys.stderr)
        return None

    kind = infer_type(root, src)
    data = src.read_bytes()

    if kind is None:
        if not copy_plain or src.suffix.lower() not in PLAIN_COPY_SUFFIXES:
            print(f"SKIP unknown type: {src.relative_to(root)}")
            return None
        payload = data
        out_path = out_root / src.relative_to(root)
        desc = "plain copy"
    elif kind == "xact":
        payload = data
        out_path, desc = output_path_for(root, out_root, src, payload, extension_mode)
    else:
        try:
            payload = decrypt_3des(data, int(kind))
        except Exception as exc:
            print(f"FAIL {src.relative_to(root)} type={kind}: {exc}", file=sys.stderr)
            return None
        out_path, desc = output_path_for(root, out_root, src, payload, extension_mode)

    if out_path.exists() and not overwrite:
        digest = hashlib.sha1(str(src.relative_to(root)).encode("utf-8")).hexdigest()[:8]
        out_path = out_path.with_name(f"{out_path.stem}.{digest}{out_path.suffix}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(payload)
    rel_src = src.relative_to(root).as_posix()
    rel_out = out_path.relative_to(out_root).as_posix()
    print(f"OK type={str(kind):<5} {desc:<24} {rel_src} -> {rel_out}")
    return out_path


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export authorized Touhou FDF Part II resources into a separate path-preserving tree.")
    parser.add_argument("--root", required=True, help="Game root directory containing THMHJ.exe and Content/")
    parser.add_argument("--out", required=True, help="Output directory; never write into the original Content tree")
    parser.add_argument("--input", action="append", required=True, help="File or directory to export. May be repeated. Relative paths are resolved under --root")
    parser.add_argument("--recursive", action="store_true", help="Recurse when an --input is a directory")
    parser.add_argument("--extension-mode", choices=["replace", "append", "keep"], default="replace", help="How to name exported files. Default replaces .xna/.dat/.rpy with detected extension")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite files in output directory")
    parser.add_argument("--copy-plain", action="store_true", help="Also copy known plain files such as .xnb/.vdf/.ini without decrypting")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    out_root = Path(args.out).resolve()
    if not root.exists() or not root.is_dir():
        parser.error(f"--root is not a directory: {root}")
    if out_root == root or root in out_root.parents:
        parser.error("--out must not be the game root or inside the original game tree")

    count = 0
    for src in iter_inputs(root, args.input, args.recursive):
        if export_one(root, out_root, src, args.extension_mode, args.overwrite, args.copy_plain):
            count += 1
    print(f"exported {count} file(s) to {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
