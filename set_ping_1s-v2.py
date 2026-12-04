#!/usr/bin/env python3
"""Safely update UDP and TCP ping/keepalive intervals to 1.0 second.

Targets both *_decoded.py and standard filenames in the same directory:
  - br_engine_decoded.py / br_engine.py
  - nggl_core_decoded.py / nggl_core.py

Creates a .bak backup before modifying any file and runs py_compile to verify
that the updated Python syntax is valid.
"""

from pathlib import Path
import py_compile
import shutil


def patch_file(path: Path, replacements: list[tuple[str, str]]) -> int:
    if not path.exists():
        return 0
    original = path.read_text(encoding="utf-8")
    updated = original
    applied = 0
    for old, new in replacements:
        if old in updated:
            updated = updated.replace(old, new)
            applied += 1
    if applied > 0 and updated != original:
        backup = path.with_suffix(path.suffix + ".bak")
        if not backup.exists():
            shutil.copy2(path, backup)
        path.write_text(updated, encoding="utf-8")
        py_compile.compile(str(path), doraise=True)
    return applied


def main() -> None:
    root = Path(__file__).resolve().parent

    targets = [
        (
            ["br_engine_decoded.py", "br_engine.py"],
            [
                (
                    "def bypass_ka_jitter(base=5.0):\n"
                    "    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base\n"
                    "    return max(3.0, base + random.uniform(-0.8, 1.2))",
                    "def bypass_ka_jitter(base=1.0):\n"
                    "    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base\n"
                    "    return max(0.2, base + random.uniform(-0.2, 0.2))",
                ),
                (
                    "await asyncio.sleep(bypass_ka_jitter(5.0))",
                    "await asyncio.sleep(bypass_ka_jitter(1.0))",
                ),
                (
                    "await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(3.0, 0.4))",
                    "await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(1.0, 0.4))",
                ),
            ],
        ),
        (
            ["nggl_core_decoded.py", "nggl_core.py"],
            [
                (
                    "def bypass_ka_jitter(base=5.0):\n"
                    "    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base\n"
                    "    return max(3.0, base + random.uniform(-0.8, 1.2))",
                    "def bypass_ka_jitter(base=1.0):\n"
                    "    if not (SAFE_PLAY_MODE and BYPASS_KA_JITTER): return base\n"
                    "    return max(0.2, base + random.uniform(-0.2, 0.2))",
                ),
                (
                    "try: await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(3.0, 0.4))",
                    "try: await asyncio.wait_for(stop_event.wait(), timeout=bypass_packet_jitter(1.0, 0.4))",
                ),
                (
                    "await asyncio.sleep(bypass_ka_jitter(5.0))",
                    "await asyncio.sleep(bypass_ka_jitter(1.0))",
                ),
                (
                    "async def info_ka():\n"
                    "                ka = await send_keep_alive(region)\n"
                    "                while True:\n"
                    "                    await asyncio.sleep(5)",
                    "async def info_ka():\n"
                    "                ka = await send_keep_alive(region)\n"
                    "                while True:\n"
                    "                    await asyncio.sleep(1)",
                ),
            ],
        ),
    ]

    total_files = 0
    for filenames, replacements in targets:
        for name in filenames:
            target_path = root / name
            if not target_path.exists():
                continue
            applied = patch_file(target_path, replacements)
            if applied:
                total_files += 1
                print(f"[UPDATED] {name} ({applied} rule(s) applied, backup saved as {name}.bak)")
            else:
                print(f"[SKIPPED] {name} (no matching patterns found or already updated)")

    if total_files == 0:
        print("No files were modified. Place this script in the same folder as your target .py files.")
    else:
        print(f"Done. Updated {total_files} file(s) and verified Python syntax.")


if __name__ == "__main__":
    main()
