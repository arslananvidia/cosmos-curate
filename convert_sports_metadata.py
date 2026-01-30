# Standalone script to convert cosmos-curate metadata to cosmos-predict2p5 format
# Does not require Dropbox credentials

import os
import boto3
import tarfile
import tempfile
import json
import glob
import shutil
from pathlib import Path

# Key mappings for metadata conversion
KEYS_PAIRS = [("framerate", "framerate"), ("num_frames", "nb_frames"), ("windows", "t2w_windows")]

WINDOW_KEYS_PAIRS = {
    "qwen_caption": "qwen2p5_7b_caption",
    "qwen3_vl_235b_caption": "qwen2p5_7b_caption",
    "qwen3_vl_235b_fp8_caption": "qwen2p5_7b_caption"
}

S3_BUCKET_NAME = "s3://cosmos_generation/"


def get_s3_client():
    """Get boto3 S3 client using default credentials."""
    return boto3.client("s3")


def update_metadata(input_data: dict) -> dict:
    """Update metadata dictionary to include training-required keys."""
    output_data = input_data.copy()
    for key, value in KEYS_PAIRS:
        if key in input_data:
            data = input_data[key]
            if key == "windows":
                wdata = []
                for window_dict in data:
                    new_window_dict = {}
                    for k, v in window_dict.items():
                        if k in WINDOW_KEYS_PAIRS:
                            new_window_dict[WINDOW_KEYS_PAIRS[k]] = v
                        else:
                            new_window_dict[k] = v
                    wdata.append(new_window_dict)
                output_data[value] = wdata
            else:
                output_data[value] = data
    return output_data


def list_metas_files(s3_path: str) -> list:
    """List all .tar files under any 'metas' subfolder recursively."""
    if not s3_path.startswith("s3://"):
        raise ValueError(f"Invalid S3 path: {s3_path}")
    
    path_without_protocol = s3_path[5:]
    parts = path_without_protocol.split("/", 1)
    bucket = parts[0]
    base_prefix = parts[1] if len(parts) > 1 else ""
    
    if base_prefix and not base_prefix.endswith("/"):
        base_prefix = base_prefix + "/"
    
    s3_client = get_s3_client()
    tar_files = []
    paginator = s3_client.get_paginator("list_objects_v2")
    
    for page in paginator.paginate(Bucket=bucket, Prefix=base_prefix):
        if "Contents" in page:
            for obj in page["Contents"]:
                key = obj["Key"]
                if "/metas/" in key and key.endswith(".tar"):
                    tar_files.append(f"s3://{bucket}/{key}")
    
    print(f"Found {len(tar_files)} .tar files under metas folders in {s3_path}")
    return tar_files


def list_wdinfo_files(s3_path: str) -> list:
    """List all wdinfo.json files recursively."""
    if not s3_path.startswith("s3://"):
        raise ValueError(f"Invalid S3 path: {s3_path}")
    
    path_without_protocol = s3_path[5:]
    parts = path_without_protocol.split("/", 1)
    bucket = parts[0]
    base_prefix = parts[1] if len(parts) > 1 else ""
    
    if base_prefix and not base_prefix.endswith("/"):
        base_prefix = base_prefix + "/"
    
    s3_client = get_s3_client()
    wdinfo_files = []
    paginator = s3_client.get_paginator("list_objects_v2")
    
    for page in paginator.paginate(Bucket=bucket, Prefix=base_prefix):
        if "Contents" in page:
            for obj in page["Contents"]:
                key = obj["Key"]
                if key.endswith("wdinfo.json"):
                    wdinfo_files.append(f"s3://{bucket}/{key}")
    
    print(f"Found {len(wdinfo_files)} wdinfo.json files in {s3_path}")
    return wdinfo_files


def s3_download(s3_path: str, local_path: str):
    """Download a file from S3."""
    path_without_protocol = s3_path[5:]
    parts = path_without_protocol.split("/", 1)
    bucket = parts[0]
    key = parts[1]
    
    s3_client = get_s3_client()
    s3_client.download_file(bucket, key, local_path)
    print(f"Downloaded {s3_path}")


def s3_upload(local_path: str, s3_path: str):
    """Upload a file to S3."""
    path_without_protocol = s3_path[5:]
    parts = path_without_protocol.split("/", 1)
    bucket = parts[0]
    key = parts[1]
    
    s3_client = get_s3_client()
    s3_client.upload_file(local_path, bucket, key)
    print(f"Uploaded to {s3_path}")


def s3_copy(source_path: str, target_path: str):
    """Copy a file within S3."""
    source_without_protocol = source_path[5:]
    source_parts = source_without_protocol.split("/", 1)
    source_bucket = source_parts[0]
    source_key = source_parts[1]
    
    target_without_protocol = target_path[5:]
    target_parts = target_without_protocol.split("/", 1)
    target_bucket = target_parts[0]
    target_key = target_parts[1]
    
    s3_client = get_s3_client()
    copy_source = {"Bucket": source_bucket, "Key": source_key}
    s3_client.copy_object(CopySource=copy_source, Bucket=target_bucket, Key=target_key)
    print(f"Copied {source_path} to {target_path}")


def process_metas_file(meta_file: str) -> bool:
    """Process a single metas tar file."""
    temp_dir = tempfile.mkdtemp(prefix="metas_")
    print(f"Processing {meta_file}...")
    
    try:
        filename = Path(meta_file).name
        local_tar_path = os.path.join(temp_dir, filename)
        
        # Download
        s3_download(meta_file, local_tar_path)
        
        # Extract
        with tarfile.open(local_tar_path, "r") as tar:
            tar.extractall(path=temp_dir)
        os.remove(local_tar_path)
        
        # Update JSON files
        update_json_files = []
        for json_file in glob.glob(os.path.join(temp_dir, "*.json")):
            with open(json_file, "r") as f:
                data = json.load(f)
                updated_data = update_metadata(data)
            
            new_json_file = os.path.join(temp_dir, "updated", os.path.basename(json_file))
            os.makedirs(os.path.dirname(new_json_file), exist_ok=True)
            with open(new_json_file, "w") as f:
                json.dump(updated_data, f, indent=4)
            update_json_files.append(new_json_file)
        
        # Create new tar
        new_tar_file = os.path.join(temp_dir, "updated_tars", filename)
        os.makedirs(os.path.dirname(new_tar_file), exist_ok=True)
        
        with tarfile.open(new_tar_file, "w") as tar:
            for json_file in update_json_files:
                arcname = os.path.basename(json_file)
                tar.add(json_file, arcname=arcname)
        
        # Upload
        s3_upload(new_tar_file, meta_file)
        print(f"Successfully processed {meta_file}")
        return True
        
    finally:
        shutil.rmtree(temp_dir)


def cp_wdinfo_to_flattened_s3_path(s3_path: str, prefix: str = "wdinfo"):
    """Copy wdinfo.json files to flattened S3 path."""
    wdinfo_files = list_wdinfo_files(s3_path)
    
    for wdinfo_file in wdinfo_files:
        base_path = wdinfo_file.split(S3_BUCKET_NAME)[-1]
        new_path = f"{S3_BUCKET_NAME}{prefix}/{base_path}"
        s3_copy(wdinfo_file, new_path)
    
    print(f"Copied {len(wdinfo_files)} wdinfo files to {S3_BUCKET_NAME}{prefix}")


if __name__ == "__main__":
    s3_path = "s3://cosmos_generation/sports/sports_curated/sharded_qwen3/v0/"
    
    print("=" * 60)
    print("Converting cosmos-curate metadata to cosmos-predict2p5 format")
    print(f"S3 Path: {s3_path}")
    print("=" * 60)
    
    # Process all metas files
    meta_files = list_metas_files(s3_path)
    for i, meta_file in enumerate(meta_files):
        print(f"\nProcessing {i+1}/{len(meta_files)}")
        process_metas_file(meta_file)
    
    # Copy wdinfo files
    print("\nCopying wdinfo files...")
    cp_wdinfo_to_flattened_s3_path(s3_path)
    
    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)

