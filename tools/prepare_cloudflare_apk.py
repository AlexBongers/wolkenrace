"""Prepare Wolkenrace APK chunks and static assets for Cloudflare Workers Static Assets."""
import datetime
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK_PATH = os.path.join(ROOT, "dist", "Wolkenrace.apk")
CF_PUBLIC = os.path.join(ROOT, "cloudflare", "public")
APK_OUT_DIR = os.path.join(CF_PUBLIC, "apk")
IMG_OUT_DIR = os.path.join(CF_PUBLIC, "img")

CHUNK_SIZE = 20 * 1024 * 1024  # 20 MiB (safely under Cloudflare Workers 25 MiB per-file limit)
VERSION = "1.2.0"
VERSION_CODE = 3
FILE_NAME = f"Wolkenrace-v{VERSION}.apk"


def main():
    if not os.path.exists(APK_PATH):
        raise SystemExit(f"APK not found: {APK_PATH}")

    os.makedirs(APK_OUT_DIR, exist_ok=True)
    os.makedirs(IMG_OUT_DIR, exist_ok=True)

    # Clean old chunks
    for f in os.listdir(APK_OUT_DIR):
        if f.startswith("part-") and f.endswith(".bin"):
            os.remove(os.path.join(APK_OUT_DIR, f))

    # Split APK into <= 20 MiB chunks & compute SHA-256
    h = hashlib.sha256()
    parts = []
    total_size = 0
    with open(APK_PATH, "rb") as src:
        idx = 0
        while True:
            chunk = src.read(CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
            part_name = f"part-{idx:02d}.bin"
            part_path = os.path.join(APK_OUT_DIR, part_name)
            with open(part_path, "wb") as dst:
                dst.write(chunk)
            parts.append({"path": f"/apk/{part_name}", "size": len(chunk)})
            total_size += len(chunk)
            idx += 1

    sha256 = h.hexdigest()
    manifest = {
        "version": VERSION,
        "versionCode": VERSION_CODE,
        "fileName": FILE_NAME,
        "totalSize": total_size,
        "sha256": sha256,
        "builtAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "architectures": ["arm64-v8a", "armeabi-v7a"],
        "parts": parts,
    }
    manifest_path = os.path.join(APK_OUT_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # Copy crisp app icon and in-game screenshots for the download page
    shutil.copy2(os.path.join(ROOT, "godot", "icon.png"), os.path.join(CF_PUBLIC, "icon.png"))
    for shot in (
        "game_01_start.png",
        "game_02_sunny_race.png",
        "game_05_sunset_race.png",
        "game_03_starry_race.png",
        "game_04_podium_trophy.png",
    ):
        src_img = os.path.join(ROOT, "blender", "previews", shot)
        if os.path.exists(src_img):
            shutil.copy2(src_img, os.path.join(IMG_OUT_DIR, shot))

    print(
        f"[OK] Prepared {FILE_NAME}: {total_size:,} bytes ({total_size / (1024 * 1024):.1f} MiB) "
        f"in {len(parts)} chunks | SHA-256: {sha256}"
    )


if __name__ == "__main__":
    main()
