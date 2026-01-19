import os
import argparse
from huggingface_hub import snapshot_download

def download_stella(cache_dir):
    model_id = "NovaSearch/stella_en_1.5B_v5"
    target_dir = os.path.join(cache_dir, "stella_en_1.5B_v5")
    
    if os.path.exists(target_dir) and os.path.isdir(target_dir):
        print(f"[INFO] Stella model found at {target_dir}")
        return

    print(f"[INFO] Downloading {model_id} to {target_dir}...")
    try:
        snapshot_download(repo_id=model_id, local_dir=target_dir, local_dir_use_symlinks=False)
        print("[INFO] Download complete.")
    except Exception as e:
        print(f"[ERROR] Failed to download model: {e}")
        exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache_dir", required=True, help="Directory to cache models")
    args = parser.parse_args()
    
    download_stella(args.cache_dir)


