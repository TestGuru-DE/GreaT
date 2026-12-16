"""Signiertes Release-Paket fuer den Updater erstellen.

  python tools/make_release.py keygen
      Erzeugt ein Ed25519-Schluesselpaar. Der private Schluessel liegt danach unter
      ~/.great/release-signing-key.pem (NIE ins Repository!), der oeffentliche Schluessel wird in
      src/app/updater/release_public_key.txt eingetragen und gehoert ins Repository.

  python tools/make_release.py build 1.12.0
      Baut aus dem Git-Tag v1.12.0 (nur versionierte Dateien) das Paket
      dist-release/great-1.12.0.zip mit Dateiliste RELEASE_MANIFEST.txt und die Signatur
      dist-release/great-1.12.0.zip.sig. Hochladen anschliessend mit:
      gh release upload v1.12.0 dist-release/great-1.12.0.zip dist-release/great-1.12.0.zip.sig
"""
from __future__ import annotations

import argparse
import base64
import io
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_KEY = Path.home() / ".great" / "release-signing-key.pem"
PUBLIC_KEY_FILE = ROOT / "src" / "app" / "updater" / "release_public_key.txt"
MANIFEST = "RELEASE_MANIFEST.txt"


def keygen(key_path: Path) -> None:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    if key_path.exists():
        sys.exit(f"Abbruch: {key_path} existiert bereits (wird nicht ueberschrieben).")
    private = Ed25519PrivateKey.generate()
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_bytes(private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    public_raw = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    header = "\n".join(l for l in PUBLIC_KEY_FILE.read_text(encoding="utf-8").splitlines() if l.startswith("#"))
    PUBLIC_KEY_FILE.write_text(f"{header}\n{base64.b64encode(public_raw).decode()}\n", encoding="utf-8")
    print(f"Privater Schluessel: {key_path}  (sicher aufbewahren, nicht weitergeben)")
    print(f"Oeffentlicher Schluessel eingetragen in: {PUBLIC_KEY_FILE.relative_to(ROOT)}")


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def normalize_for_package(name: str, data: bytes) -> bytes:
    """Zeilenenden wie in einem Git-Checkout (.gitattributes): Batch-Dateien mit CRLF.

    ``git show`` liefert den Repository-Inhalt mit LF. cmd.exe braucht CRLF, und die Landestellen
    in Start.bat fuer Updates aus aelteren Versionen haengen an exakten Byte-Positionen.
    """
    if name.lower().endswith((".bat", ".cmd")):
        return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return data


def build_package(version: str, files: dict[str, bytes]) -> bytes:
    """ZIP mit allen Dateien und der Dateiliste (deterministische Reihenfolge)."""
    names = sorted(set(files) | {MANIFEST})
    manifest = "\n".join(names) + "\n"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            data = manifest.encode("utf-8") if name == MANIFEST else files[name]
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
    return buf.getvalue()


def sign(package: bytes, key_path: Path) -> str:
    from cryptography.hazmat.primitives import serialization

    private = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    return base64.b64encode(private.sign(package)).decode()


def build(version: str, key_path: Path, out_dir: Path) -> None:
    tag = f"v{version}"
    try:
        _git("rev-parse", "--verify", f"refs/tags/{tag}")
    except subprocess.CalledProcessError:
        sys.exit(f"Abbruch: Tag {tag} existiert nicht.")
    if not key_path.exists():
        sys.exit(f"Abbruch: privater Schluessel fehlt ({key_path}). Zuerst 'keygen' ausfuehren.")
    names = [n for n in _git("ls-tree", "-r", "--name-only", tag).decode("utf-8").splitlines() if n]
    files = {name: normalize_for_package(name, _git("show", f"{tag}:{name}")) for name in names}
    if f'"{version}"' not in files.get("src/app/version.py", b"").decode("utf-8"):
        sys.exit(f"Abbruch: src/app/version.py im Tag {tag} nennt nicht die Version {version}.")
    package = build_package(version, files)
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"great-{version}.zip"
    zip_path.write_bytes(package)
    (out_dir / f"great-{version}.zip.sig").write_text(sign(package, key_path) + "\n", encoding="utf-8")
    print(f"Paket:    {zip_path} ({len(package) // 1024} KB, {len(files)} Dateien)")
    print(f"Signatur: {zip_path}.sig")
    print(f"Hochladen: gh release upload {tag} {zip_path} {zip_path}.sig")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    k = sub.add_parser("keygen")
    k.add_argument("--key", type=Path, default=DEFAULT_KEY)
    b = sub.add_parser("build")
    b.add_argument("version")
    b.add_argument("--key", type=Path, default=DEFAULT_KEY)
    b.add_argument("--out", type=Path, default=ROOT / "dist-release")
    args = parser.parse_args()
    if args.command == "keygen":
        keygen(args.key)
    else:
        build(args.version, args.key, args.out)


if __name__ == "__main__":
    main()
