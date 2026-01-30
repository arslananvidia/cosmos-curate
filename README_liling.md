# OpenHumanVid (OHV) Processing Pipeline

This pipeline processes the OpenHumanVid (OHV) dataset from raw video archives to webdataset format suitable for training deep learning models. The pipeline handles downloading, filtering, organizing, and uploading large-scale face video datasets.

## Overview

The OHV dataset consists of 166 parts, each containing video clips with associated metadata (captions). This pipeline processes these parts through multiple stages to create training-ready webdatasets.

### Pipeline Stages

1. **Download**: Fetch `part_*.tgz` video archives and `part_*.csv` metadata from Dropbox
2. **Extract**: Unzip video archives using parallel gzip decompression
3. **Parse**: Read CSV files to extract video IDs and captions
4. **Organize**: Move videos to correct locations and create JSON metadata files
5. **Filter**: Apply quality and content filters to videos
6. **Copy**: Copy filtered videos and captions to processing directory
7. **Shard**: Create webdataset tar files from filtered data
8. **Index**: Generate `wdinfo.json` metadata for webdatasets
9. **Upload**: Upload processed data to S3 storage (optional)

## Requirements

### Python Dependencies

Install required packages:

```bash
pip install -r requirements.txt
```

Required packages:
- `dropbox>=11.36.0`: Dropbox API access
- `tqdm>=4.65.0`: Progress bars
- `boto3>=1.26.0`: AWS S3 operations
- `botocore>=1.29.0`: AWS core functionality
- `av>=10.0.0`: Video metadata extraction

### External Tools

- `tar`: Archive extraction
- `pigz`: Parallel gzip compression/decompression
- `s5cmd`: Fast S3 file operations (optional, for uploads)

## Configuration

### Credentials

Sensitive credentials are stored in JSON files within the `credentials/` directory:

- **`credentials/dropbox.secrets`**: Dropbox API credentials
  ```json
  {
      "APP_KEY": "your_app_key",
      "APP_SECRET": "your_app_secret",
      "REFRESH_TOKEN": "your_refresh_token"
  }
  ```

- **`credentials/aws.secrets`**: AWS S3 credentials
  ```json
  {
      "AWS_ACCESS_KEY_ID": "your_access_key",
      "AWS_SECRET_ACCESS_KEY": "your_secret_key",
      "AWS_ENDPOINT_URL": "https://pdx.s8k.io",
      "AWS_REGION_NAME": "us-east-1"
  }
  ```

**Important**: Never commit these credential files to version control. They are automatically loaded by the pipeline.

### Constants (`const.py`)

Key configuration parameters:

- **Dropbox Paths**:
  - `OHV_CLIPS`: `/ohv_1/clips`
  - `OHV_CSV`: `/ohv_1/csv`

- **Local Paths**:
  - Work folder: Can be overridden with `OHV_WORK_FOLDER` environment variable
  - Default: `/project/cosmos/capability-gen/faces/ohv`
  - `FACE_DATA_DOWNLOAD_ROOT`: `{WORK_FOLDER}/raw`
  - `FACE_DATA_PROCESSING_ROOT`: `{WORK_FOLDER}/data`

- **S3 Configuration**:
  - Bucket: `cosmos_generation`
  - Capability: `faces`
  - Prefix: `faces/ohv/data`

- **Processing Parameters**:
  - Valid part numbers: 1-166
  - Default chunk size: 1000 videos per webdataset shard

### Filter Configuration

Video quality filters are defined in `config/template_date_default_criteria.json`. Filters check:
- Video resolution and aspect ratio
- Frame rate
- Duration
- Corruption or encoding issues

## Usage

### Basic Usage

Process a single part with default settings:

```bash
# Set work folder (optional, defaults to /project/cosmos/capability-gen/faces/ohv)
export OHV_WORK_FOLDER=/path/to/work/folder

python run.py --part 1 --dataset-name 20251120_ohvall_default
```

### Advanced Options

```bash
python run.py \
    --part 5 \
    --dataset-name 20251120_ohvall_default \
    --chunk-size 500 \
    --upload-to-s3 \
    --use-cache \
    --max-number 1000 \
    --cleanup True
```

### Arguments

- `--part`: **(Required)** Part number to process (1-166)
- `--dataset-name`: **(Required)** Name for the output dataset
- `--upload-to-s3`: Upload results to S3 (default: True)
- `--max-number`: Maximum number of videos to process, -1 for all (default: -1)
- `--chunk-size`: Number of videos per webdataset shard (default: 1000)
- `--use-cache`: Use cached filter results to skip re-filtering (default: False)
- `--cleanup`: Remove temporary folders after processing (default: True)


## Metadata Format

Each video has an associated JSON metadata file with the following structure:

```json
{
    "framerate": 30,
    "nb_frames": 121,
    "t2w_windows": [
        {
            "start_frame": 0,
            "end_frame": 120,
            "qwen2p5_7b_caption": "A person walking down a street..."
        }
    ]
}
```

## Additional Utilities

### Curator to Webdataset Conversion

Convert cosmos-curator format to webdataset training format:

```bash
python curator_2_webdataset_metas.py \
    --dataset-name 20251118_faces_v1 \
    --capability-name faces
```

This script:
- Downloads metas/*.tar files from S3
- Updates JSON metadata with training-specific keys
- Re-uploads to S3 with proper formatting
- Copies wdinfo.json files to flattened paths

### Download All CSV Files

Download all CSV metadata files for inspection:

```bash
python download_all_csv.py
```

## Performance Considerations

- Processing a single part can take **1 - 2 hours** depending on:
  - Number of videos in the part (~1000-5000 per part)
  - Network speed for downloads/uploads
  - Number of workers for parallel processing
  - Whether filtering cache is available

- Use `--use-cache` to skip video filtering on same part number runs, or for debugging
- Adjust `--chunk-size` based on your storage and training requirements
- Set `--cleanup True` to save disk space after processing

## Data Exclusions

The pipeline excludes certain clip IDs that are part of the `facebench_v2` benchmark dataset to prevent data leakage. These exclusions are defined in `const.py` under `CLIP_ID_EXLUSION_FROM_BENCHMARK_DATASET`.

## Troubleshooting

### Common Issues

1. **Dropbox Authentication Errors**
   - Check that `credentials/dropbox.secrets` exists and contains valid credentials
   - Contact the team if refresh token has expired
   - Run `python get_db_token.py` to generate a new refresh token if needed

2. **S3 Upload Failures**
   - Verify `credentials/aws.secrets` exists and contains valid credentials
   - Check network connectivity to S3 endpoint
   - Ensure sufficient S3 bucket permissions

3. **Disk Space Issues**
   - Each part requires ~50-200GB temporary space
   - Enable cleanup with `--cleanup True`
   - Monitor available disk space during processing

4. **Video Filter Failures**
   - Check video file corruption
   - Review filter criteria in config file
   - Use `--use-cache` to skip re-filtering

### Cache Location

Filter results are cached in:
```
{FACE_DATA_PROCESSING_ROOT}/.filter_cache/{USER}/OVH_part_{NNN}.pkl
```

## File Structure

```
ohv/
├── README.md                                    # This file
├── requirements.txt                             # Python dependencies
├── config/
│   └── template_date_default_criteria.json     # Filter configuration
├── credentials/                                 # Credentials directory (DO NOT COMMIT)
│   ├── dropbox.secrets                          # Dropbox API credentials (JSON)
│   └── aws.secrets                              # AWS S3 credentials (JSON)
├── filters/
│   └── filters.py                               # Video filter implementations
├── const.py                                     # Configuration constants
├── run.py                                       # Main processing pipeline
├── utils.py                                     # Utility functions
├── video_filter.py                              # Video filtering logic
├── curator_2_webdataset_metas.py               # Metadata format converter
├── general_sharding_pipeline_no_deps.py        # Generic sharding utility
├── create_wdinfo_no_deps.py                    # WDINFO generation utility
├── download_all_csv.py                          # CSV download utility
├── get_db_token.py                              # Dropbox token utility
├── s5cmd_utils.py                               # S3 upload utilities
```

## Contact

For questions or issues with this pipeline, contact:
- Pipeline maintainer: liling@nvidia.com

## License

```
Copyright (c) 2025 NVIDIA CORPORATION & AFFILIATES.
All rights reserved.

This codebase constitutes NVIDIA proprietary technology and is strictly
confidential. Any unauthorized reproduction, distribution, or disclosure
of this code, in whole or in part, outside NVIDIA is strictly prohibited
without prior written consent.
```

