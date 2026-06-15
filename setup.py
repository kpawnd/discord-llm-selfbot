"""
setup.py — one-shot setup for the Discord self-bot.

1. Installs Python dependencies
2. Auto-extracts your Discord token from local storage (Windows)
3. Writes the token to config.json
"""

import os
import re
import sys
import json
import base64
import ctypes
import shutil
import tempfile
import subprocess
from pathlib import Path
from ctypes import wintypes


# Broader regex: covers old and new Discord token formats
TOKEN_RE = re.compile(r"[\w-]{20,35}\.[\w-]{4,8}\.[\w-]{25,45}")
ENCRYPTED_RE = re.compile(rb"dQw4w9WgXcQ:[^\"\\]{1,600}")

DISCORD_DIRS = [
    Path(os.getenv("APPDATA", "")) / "Discord",
    Path(os.getenv("APPDATA", "")) / "discordcanary",
    Path(os.getenv("APPDATA", "")) / "discordptb",
    Path(os.getenv("LOCALAPPDATA", "")) / "Discord",
]

class _Blob(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_decrypt(data: bytes) -> bytes:
    blob_in = _Blob(len(data), ctypes.cast(ctypes.c_char_p(data), ctypes.POINTER(ctypes.c_char)))
    blob_out = _Blob()
    ok = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    )
    if not ok:
        raise OSError("CryptUnprotectData failed")
    result = ctypes.string_at(blob_out.pbData, blob_out.cbData)
    ctypes.windll.kernel32.LocalFree(blob_out.pbData)
    return result

def _decrypt_token(payload: bytes, master_key: bytes) -> str | None:
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        raw = base64.b64decode(payload.split(b"dQw4w9WgXcQ:")[1])
        # Layout: v10/v11 (3 bytes) | IV (12 bytes) | ciphertext+tag
        iv = raw[3:15]
        ciphertext = raw[15:]
        token = AESGCM(master_key).decrypt(iv, ciphertext, None).decode()
        return token if TOKEN_RE.search(token) else None
    except Exception:
        return None

def _master_key(discord_dir: Path) -> bytes | None:
    local_state = discord_dir / "Local State"
    if not local_state.exists():
        return None
    try:
        data = json.loads(local_state.read_text(encoding="utf-8"))
        enc_key = base64.b64decode(data["os_crypt"]["encrypted_key"])
        return _dpapi_decrypt(enc_key[5:])  # strip "DPAPI" prefix
    except Exception:
        return None

def _scan_dir(ldb_dir: Path, master_key: bytes | None) -> str | None:
    """Copy LevelDB files to a temp dir (bypasses Discord's file lock) and scan."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        copied = 0
        for src in ldb_dir.iterdir():
            if src.suffix in {".ldb", ".log"}:
                try:
                    shutil.copy2(src, tmp_path / src.name)
                    copied += 1
                except OSError:
                    pass

        if not copied:
            return None

        for ldb_file in sorted(tmp_path.iterdir()):
            try:
                content = ldb_file.read_bytes()
            except OSError:
                continue

            # Encrypted token (newer Discord clients, v10/v11 AES-GCM)
            if master_key:
                for m in ENCRYPTED_RE.finditer(content):
                    token = _decrypt_token(m.group(), master_key)
                    if token:
                        return token

            # Plaintext token (older clients / some PTB/Canary builds)
            for m in TOKEN_RE.finditer(content.decode("utf-8", errors="ignore")):
                return m.group()

    return None


def find_token() -> str | None:
    for discord_dir in DISCORD_DIRS:
        if not discord_dir.is_dir():
            continue

        master_key = _master_key(discord_dir)
        label = discord_dir.name

        # Discord uses both Local Storage and Session Storage
        storage_dirs = {
            f"{label}/Local Storage":  discord_dir / "Local Storage" / "leveldb",
            f"{label}/Session Storage": discord_dir / "Session Storage",
        }

        for desc, ldb_dir in storage_dirs.items():
            if not ldb_dir.is_dir():
                continue
            print(f"    Scanning {desc}…")
            token = _scan_dir(ldb_dir, master_key)
            if token:
                return token

    return None

def _mask(token: str) -> str:
    parts = token.split(".")
    return f"{parts[0]}.{'*' * len(parts[1])}.{'*' * len(parts[2])}"


def _write_token(token: str) -> None:
    config_path = Path("config.json")
    if config_path.exists():
        config = json.loads(config_path.read_text(encoding="utf-8"))
    elif Path("config.example.json").exists():
        config = json.loads(Path("config.example.json").read_text(encoding="utf-8"))
    else:
        config = {"prefix": "!"}
    config["token"] = token
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")


def _install_deps() -> None:
    req = Path("requirements.txt")
    if not req.exists():
        print("[!] requirements.txt not found — skipping install.")
        return
    print("[*] Installing dependencies…")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "-q"],
        capture_output=False,
    )
    if result.returncode != 0:
        print("[!] pip install returned a non-zero exit code. Check output above.")
    else:
        print("[+] Dependencies installed.\n")

def main() -> None:
    print("=" * 52)
    print("  Discord Self-Bot — Setup")
    print("=" * 52)
    print()

    if sys.version_info < (3, 10):
        sys.exit("[!] Python 3.10 or higher is required.")

    _install_deps()

    print("[*] Searching for Discord token…")
    token = find_token()

    if token:
        print(f"[+] Token found: {_mask(token)}")
        confirm = input("    Use this token? [Y/n]: ").strip().lower()
        if confirm not in {"", "y", "yes"}:
            token = None

    if not token:
        print()
        print("[?] Auto-detection failed. Grab it via the Network tab (always works):")
        print()
        print("  1. Open the Discord desktop app")
        print("  2. Press Ctrl+Shift+I to open DevTools")
        print("  3. Click the 'Network' tab")
        print("  4. In the filter box type:  /api")
        print("  5. Click any channel or server in Discord to trigger a request")
        print("  6. Click any request that appears in the list")
        print("  7. Open the 'Headers' section → scroll to 'Request Headers'")
        print("  8. Copy the value next to 'authorization:'")
        print()
        print("  Tip: if DevTools is blank, reload Discord first (Ctrl+R),")
        print("       then switch to Network before clicking anything.")
        print()
        token = input("Paste your token here: ").strip().strip('"')
        if not token:
            sys.exit("[!] No token provided. Aborting.")
        if not TOKEN_RE.search(token):
            print("[!] Warning: token format looks unusual, but saving anyway.")

    _write_token(token)
    print()
    print("[+] Token written to config.json")
    print()
    print("  Run the bot with:  python main.py")
    print()
    print("  Commands:")
    print("    !purge <n> / !purge all")
    print("    !rpc playing <game>  |  !rpc clear")
    print("    !status set <text>   |  !status rotate start")
    print("    !archive <user_id>   |  !archive all")
    print()
    print("=" * 52)


if __name__ == "__main__":
    main()
