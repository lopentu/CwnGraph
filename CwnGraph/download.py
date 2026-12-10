from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import os
import requests
import shutil

# CwnGraph 0.4.x and earlier read the manifest from the develop branch, so
# etc/manifest.json must be kept identical on main and develop (see README).
MANIFEST_URL = "https://raw.githubusercontent.com/lopentu/CwnGraph/main/etc/manifest.json"

def get_cache_dir() -> Path:
    cache_dir = Path("~/.cwn_graph").expanduser()
    cache_dir.mkdir(exist_ok=True, parents=True)
    return cache_dir

def update_manifest(manifest_in: Optional[Union[str, os.PathLike[str]]] = None) -> None:
    import json
    print("updating manifest...")
    
    if not manifest_in:    
        resp = requests.get(MANIFEST_URL, timeout=60)
        resp.raise_for_status()
        manifest = resp.json()
    else:
        with open(manifest_in, "r", encoding="UTF-8") as fin:
            import json
            manifest = json.load(fin)

    cache_dir = get_cache_dir()
    
    manifest_path = (cache_dir/"manifest.json")
    with manifest_path.open("w", encoding="UTF-8") as fout:
        json.dump(manifest, fout)
    print("manifest version: ", manifest.get("version", "<base>"))

def get_manifest() -> Dict[str, Any]:
    import json
    cache_dir = get_cache_dir()
    manifest_path = (cache_dir/"manifest.json")
    if not manifest_path.exists():
        update_manifest()
    with manifest_path.open("r", encoding="UTF-8") as fin:
        manifest: Dict[str, Any] = json.load(fin)
    return manifest

def list_images() -> List[str]:
    manifest = get_manifest()
    return [x["tag"] for x in manifest["images"]]

def download_image(google_drive_id: str) -> None:
    import gdown    
    # Without an output argument, gdown returns the name of the file that
    # it saved, or, in some versions, None if the download failed.
    down_file = gdown.download(id=google_drive_id, quiet=False)
    if not isinstance(down_file, str):
        raise RuntimeError(
            f"could not download the image from Google Drive "
            f"(file ID {google_drive_id}); gdown returned {down_file!r}. "
            "The file may be unavailable or its download quota exceeded; "
            "try again later.")
    cache_dir = get_cache_dir()
    model_path = cache_dir / down_file
    shutil.move(down_file, model_path)
    print("image has downloaded: ", down_file)

def ensure_image(tag: str) -> Path:
    manifest = get_manifest()
    img_infos = [x for x in manifest["images"] if x["tag"] == tag]
    
    if not img_infos:
        raise ValueError(f"tag {tag} not found")
    else:
        img_info = img_infos[0]
        if "note" in img_info:
            print("[NOTE]", img_info["note"])
        img_cache_path: Path = get_cache_dir() / img_info["file"]
        if not img_cache_path.exists():
            print(f"downloading image: {img_info['drive_id']}...")
            download_image(img_info["drive_id"])
        return img_cache_path        

def download() -> None:
    print("Deprecation note: download() is no longer needed after 0.3.0.")
    print("    Data would be downloaded automatically when calling CwnGraph.CwnBase().")


    