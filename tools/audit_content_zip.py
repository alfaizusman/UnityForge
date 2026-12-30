#!/usr/bin/env python3
"""Read-only preflight for a locally supplied Unity mod/content ZIP."""
import argparse
import json
from pathlib import Path, PurePosixPath
import stat
import unicodedata
import zipfile
import zlib

MIB = 1024 * 1024
BUNDLE_MAGIC = (b"UnityFS\0", b"UnityRaw\0", b"UnityWeb\0")
CODE_EXT = {".dll", ".exe", ".so", ".dylib", ".a", ".bundle", ".cs"}
SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}


def audit(path, *, max_archive=512*MIB, max_total=512*MIB,
          max_member=128*MIB, max_entries=10000, verify_crc=False):
    path = Path(path)
    if not path.is_file():
        raise ValueError("Input must be a local ZIP file")
    if path.stat().st_size > max_archive:
        raise ValueError("ZIP exceeds compressed archive limit")
    errors, warnings, bundles, code, manifests, seen = [], [], [], [], [], {}
    total, count, verified = 0, 0, False

    def issue(target, rule, name=None):
        row = {"rule": rule}
        if name is not None:
            row["path"] = name
        target.append(row)

    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        if len(entries) > max_entries:
            raise ValueError("Too many ZIP entries")
        for info in entries:
            name = info.orig_filename
            raw = name.rstrip("/")
            parts = raw.split("/")
            if (not raw or name.startswith("/") or "\\" in name
                    or any(p in ("", ".", "..") or ":" in p
                           or p.endswith((" ", ".")) or any(ord(c) < 32 or ord(c) == 127 for c in p)
                           for p in parts)):
                issue(errors, "unsafe-path", name)
                continue
            key = unicodedata.normalize("NFC", raw).casefold()
            if key in seen:
                issue(errors, "duplicate-normalized-path", name)
                continue
            directory = info.is_dir()
            seen[key] = (directory, name)
            kind = stat.S_IFMT(info.external_attr >> 16)
            if kind not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
                issue(errors, "non-regular-entry", name)
            if info.flag_bits & 1:
                issue(errors, "encrypted-entry", name)
            if info.compress_type not in SUPPORTED_COMPRESSION:
                issue(errors, "unsupported-compression", name)
            if directory:
                if info.file_size:
                    issue(errors, "nonempty-directory-entry", name)
                continue
            count += 1
            total += info.file_size
            if info.file_size > max_member:
                issue(errors, "member-size-limit", name)
            if info.file_size and info.compress_size == 0:
                issue(errors, "invalid-compressed-size", name)
            ext = PurePosixPath(raw).suffix.casefold()
            if ext in CODE_EXT:
                code.append(name)
            if ext in {".json", ".xml", ".yaml", ".yml", ".toml"}:
                manifests.append(name)
            if ext == ".lua":
                issue(warnings, "script-runtime-review", name)
            if ext == ".zip":
                issue(warnings, "nested-archive-not-inspected", name)

        for key, (_, name) in seen.items():
            parents = key.split("/")[:-1]
            for n in range(1, len(parents)+1):
                parent = "/".join(parents[:n])
                if parent in seen and not seen[parent][0]:
                    issue(errors, "file-directory-conflict", name)
                    break
        if not count:
            issue(errors, "empty-package")
        if total > max_total:
            issue(errors, "total-size-limit")

        # Only inspect bounded headers once archive metadata passes preflight.
        if not errors:
            for info in entries:
                if info.is_dir():
                    continue
                try:
                    with z.open(info) as member:
                        head = member.read(9)
                        if head.startswith(BUNDLE_MAGIC):
                            bundles.append(info.filename)
                        if verify_crc:
                            while member.read(MIB):
                                pass
                except (zipfile.BadZipFile, RuntimeError, OSError, EOFError, zlib.error):
                    issue(errors, "member-read-or-crc-failed", info.filename)
                    break
            verified = verify_crc and not errors

    if code:
        issue(warnings, "platform-code-review")
    if bundles:
        issue(warnings, "assetbundle-target-not-certified")
    return {
        "entries": len(entries), "files": count, "declared_uncompressed_bytes": total,
        "errors": errors, "warnings": warnings, "bundle_header_candidates": bundles,
        "code_or_plugin_candidates": code, "manifest_candidates": manifests,
        "crc_verified": verified, "metadata_and_header_checks_passed": not errors,
    }


def positive(value):
    n = int(value)
    if n <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    p.add_argument("--max-archive-mib", type=positive, default=512)
    p.add_argument("--max-total-mib", type=positive, default=512)
    p.add_argument("--max-member-mib", type=positive, default=128)
    p.add_argument("--max-entries", type=positive, default=10000)
    p.add_argument("--verify-crc", action="store_true",
                   help="stream all accepted members; never extract files")
    p.add_argument("--strict", action="store_true", help="exit 1 on structural errors")
    a = p.parse_args()
    try:
        result = audit(a.zip, max_archive=a.max_archive_mib*MIB,
                       max_total=a.max_total_mib*MIB, max_member=a.max_member_mib*MIB,
                       max_entries=a.max_entries, verify_crc=a.verify_crc)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        p.exit(2, f"Input rejected: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(a.strict and bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
