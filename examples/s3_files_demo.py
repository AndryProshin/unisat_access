# s3_files_demo.py
"""
Demo: upload and download files/directories to S3 via S3Tool -- no GDAL.

Shows the everyday S3 file operations of s3tool.py:
  * upload a single file, a list of files, a whole directory, and bytes
    from memory;
  * list objects and check existence;
  * download a file, a directory, and into memory;
  * verify the round-trip with sha256, so it is clear nothing was corrupted.

Configuration comes from .env next to s3tool.py (S3TOOL_BUCKET, S3TOOL_BASE,
AWS_*). By default the demo writes under a unique prefix
"s3_files_demo/<id>" and removes everything afterwards; --keep leaves it.

Usage:
  python examples/s3_files_demo.py
  python examples/s3_files_demo.py --prefix my/demo
  python examples/s3_files_demo.py --keep
"""

import argparse
import hashlib
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from s3tool import S3Tool, S3ToolError


DATA_ROOT = Path("data") / "s3_files_demo"
SRC_DIR = DATA_ROOT / "src"
DL_DIR = DATA_ROOT / "downloads"


def sha256_file(path: Path) -> str:
    """Hex sha256 of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(tool: S3Tool, action: str) -> None:
    """Print the last S3Tool error for a failed action."""
    print(f"   FAILED: {action} "
          f"[{tool.get_error_code()}] {tool.get_error_message()}")


def prepare_dirs() -> None:
    """Bring the demo to a clean local state so runs are repeatable."""
    for d in (SRC_DIR, DL_DIR):
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
    DATA_ROOT.mkdir(parents=True, exist_ok=True)


def stage_local_files() -> dict:
    """Create sample files locally; return a name -> path mapping."""
    (SRC_DIR / "set").mkdir(parents=True, exist_ok=True)

    files = {
        "hello": SRC_DIR / "hello.txt",
        "extra_a": SRC_DIR / "extra_a.txt",
        "extra_b": SRC_DIR / "extra_b.txt",
        "set_one": SRC_DIR / "set" / "one.txt",
        "set_two": SRC_DIR / "set" / "two.txt",
    }
    payloads = {
        "hello": "Hello from unisat_access s3tool!\n",
        "extra_a": "file A\n",
        "extra_b": "file B\n",
        "set_one": "set file one\n",
        "set_two": "set file two\n",
    }
    for key, path in files.items():
        path.write_text(payloads[key], encoding="utf-8")
    return files


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Upload/download files and directories to S3 (no GDAL).")
    parser.add_argument("--prefix", default=None,
                        help="S3 prefix (default: s3_files_demo/<random>)")
    parser.add_argument("--keep", action="store_true",
                        help="keep objects in S3 and local files after the run")
    args = parser.parse_args(argv)

    prefix = (args.prefix or f"s3_files_demo/{uuid.uuid4().hex[:8]}").strip("/")

    print("=" * 60)
    print("S3 FILES DEMO - upload/download without GDAL")
    print("=" * 60)
    print(f"S3 prefix: {prefix}\n")

    try:
        tool = S3Tool(raise_on_fatal=True)
    except S3ToolError as e:
        print(f"ERROR: cannot connect to S3: {e}")
        return 1

    prepare_dirs()
    files = stage_local_files()
    print(f"Staged {len(files)} local files under {SRC_DIR}")

    # -- upload ------------------------------------------------------------
    print("\n1. Upload single file (upload_file)...")
    if not tool.upload_file(str(files["hello"]), prefix):
        fail(tool, "upload_file")
        return 1
    print(f"   -> {prefix}/hello.txt")

    print("\n2. Upload a list of files (upload_files)...")
    if not tool.upload_files(
        [str(files["extra_a"]), str(files["extra_b"])], prefix, keep=True
    ):
        fail(tool, "upload_files")
        return 1
    print(f"   -> {prefix}/extra_a.txt, {prefix}/extra_b.txt")

    print("\n3. Upload a directory (upload_dir)...")
    if not tool.upload_dir(str(SRC_DIR / "set"), prefix):
        fail(tool, "upload_dir")
        return 1
    print(f"   -> {prefix}/set/...")

    print("\n4. Upload bytes from memory (upload_file_from_memory)...")
    note = b"Written straight from memory.\n"
    if not tool.upload_file_from_memory(f"{prefix}/note.txt", note):
        fail(tool, "upload_file_from_memory")
        return 1
    print(f"   -> {prefix}/note.txt")

    # -- list --------------------------------------------------------------
    print("\n5. List objects (list_files / file_exists)...")
    listed = tool.list_files(prefix, recursive=True) or []
    for key in sorted(listed):
        print(f"   {key}")
    exists = tool.file_exists(f"{prefix}/hello.txt")
    print(f"   file_exists({prefix}/hello.txt) = {exists}")

    # -- download ----------------------------------------------------------
    print("\n6. Download a single file (download_file)...")
    if not tool.download_file(f"{prefix}/hello.txt", str(DL_DIR)):
        fail(tool, "download_file")
        return 1
    print(f"   -> {DL_DIR / 'hello.txt'}")

    print("\n7. Download a directory (download_dir)...")
    if not tool.download_dir(f"{prefix}/set", str(DL_DIR), overwrite=True):
        fail(tool, "download_dir")
        return 1
    print(f"   -> {DL_DIR / 'set'}")

    print("\n8. Download into memory (download_file_to_memory)...")
    mem = tool.download_file_to_memory(f"{prefix}/note.txt")
    if mem is None:
        fail(tool, "download_file_to_memory")
        return 1
    print(f"   got {len(mem)} bytes")

    # -- verify ------------------------------------------------------------
    print("\n9. Verify round-trip (sha256)...")
    ok = True
    pairs = [
        (files["hello"], DL_DIR / "hello.txt"),
        (files["set_one"], DL_DIR / "set" / "one.txt"),
        (files["set_two"], DL_DIR / "set" / "two.txt"),
    ]
    for src, dst in pairs:
        same = src.exists() and dst.exists() and sha256_file(src) == sha256_file(dst)
        print(f"   {'OK  ' if same else 'MISMATCH'} {src.name} -> {dst}")
        ok = ok and same
    mem_ok = mem == note
    print(f"   {'OK  ' if mem_ok else 'MISMATCH'} note.txt (memory)")
    ok = ok and mem_ok

    # -- cleanup -----------------------------------------------------------
    if args.keep:
        print(f"\n10. Keeping S3 prefix {prefix}/ and local files under {DATA_ROOT}")
    else:
        print("\n10. Cleanup...")
        if not tool.remove_dir(prefix):
            fail(tool, "remove_dir")
            ok = False
        else:
            print(f"   removed S3 prefix: {prefix}/")
        shutil.rmtree(DATA_ROOT, ignore_errors=True)
        print(f"   removed local {DATA_ROOT}")

    print("\n" + "=" * 60)
    print("DONE" if ok else "DONE WITH ERRORS")
    print("=" * 60)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

