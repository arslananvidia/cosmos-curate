# Cosmos-Curate Instructions

[Ling Li (Simulation Technology) US](mailto:liling@nvidia.com) [Morteza Ramezanali](mailto:mramezanali@nvidia.com)

## 1\) Introduction

**Cosmos-Curate Setup and Usage Instructions**

These instructions guide you through setting up `cosmos-curate` to perform various data curation tasks. This includes:

* Splitting videos.  
* Captioning videos using the `qwen3_v1_235b` model.  
* Sharding data   
* Creating a webdataset format compatible with `predict2.5`. 

## 2\) Setting up the environment and prerequisites

2.1) On your local machine, Install the docker apt repository.

```shell
$ sudo apt update
$ sudo apt install ca-certificates curl
$ sudo install -m 0755 -d /etc/apt/keyrings
$ sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc

$ sudo chmod a+r /etc/apt/keyrings/docker.asc

# add the repository to apt sources
$ sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $(. /etc/os-release && echo "$VERSION_CODENAME")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
EOF

$ sudo apt update
```

2.1.2) Install the docker packages

```shell
$ sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

2.3) Verify docker service starts automatically after installation.

```shell
$ sudo systemctl status docker
```

Some systems may have this behaviour disabled and will require a manual start.

```shell
$ sudo systemctl start docker
```

2.4) Verify the docker installation by running the hello-world image.

```shell
$ sudo docker run hello-world
```

2.5) Install NVIDIA Container Toolkit 1.18.0 prerequisites.

```shell
$ sudo apt-get update && sudo apt-get install -y --no-install-recommends curl gnupg
```

2.6) Configure the production repository

```shell
$ curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg \
  && curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
    sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
    sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
```

2.7) Optionally, configure the repository to use experimental packages.

```shell
$ sudo sed -i -e '/experimental/ s/^#//g' /etc/apt/sources.list.d/nvidia-container-toolkit.list
```

2.8) Update the packages list from the repository.

```shell
$ sudo apt-get update
```

2.9) Install the NVIDIA Container Toolkit Packages.

```shell
$ export NVIDIA_CONTAINER_TOOLKIT_VERSION=1.18.0-1
  sudo apt-get install -y \
      nvidia-container-toolkit=${NVIDIA_CONTAINER_TOOLKIT_VERSION} \
      nvidia-container-toolkit-base=${NVIDIA_CONTAINER_TOOLKIT_VERSION} \
      libnvidia-container-tools=${NVIDIA_CONTAINER_TOOLKIT_VERSION} \
      libnvidia-container1=${NVIDIA_CONTAINER_TOOLKIT_VERSION}
```

2.10) Configure the container runtime by using the `nvidia-ctk` command.

```shell
$ sudo nvidia-ctk runtime configure --runtime=docker
```

2.11) Restart the Docker daemon

```shell
$ sudo systemctl restart docker
```

2.12) Configure the container runtime for docker running in root-less mode

```shell
$ nvidia-ctk runtime configure --runtime=docker --config=$HOME/.config/docker/daemon.json
```

2.13) Restart the docker daemon

```shell
$ sudo systemctl start docker
```

2.14) Configure`/etc/nvidia-container/config.toml` by using `sudo nvidia-ctk` command

```shell
$ sudo nvidia-ctk config --set nvidia-container-cli.no-cgroups --in-place
```

## 

## 3\) Setting up Cosmos-Curate

3.1) On your local machine, clone cosmos-curate github internal repository

```shell
$ git clone --recurse-submodules ssh://git@gitlab-master.nvidia.com:12051/aidot/cosmos-curator-public/cosmos-curate.git
```

~~As of Nov 21, 2025 to use `qwen3_v1_30b` and `qwen3_v1_235b`, please switch your branch to `jbowles/qwen3-vl-235b-a22b-instruct.`~~

```shell
$ git switch jbowles/qwen3-vl-235b-a22b-instruct
```

As of Dec 6, 2025, the qwen3 changes are merged into main branch, no need to switch anymore

3.2) Install the cosmos-curate

```shell
$ cd cosmos-curate
$ uv venv --python=3.10
$ source .venv/bin/activate
$ uv pip install poetry && poetry install --extras=local

# verify you get the cosmos-curate cli working
$ cosmos-curate --help
```

3.3) Build the comos-curate container image

```shell
# build the image; first build can take up to 30 minutes
$ cosmos-curate image build
```

Building the image may take up to 30 minutes. Once complete, you will see a message indicating the successful build. Make sure to record the built Docker image name, for instance, **cosmos-curate:1.0.0**, as you will need it for section 3.10.

```
...
2025-11-21 19:17:00.629 | INFO     | cosmos_curate.client.image_cli.image_app:build:188 - Built docker image: cosmos-curate:1.0.0
```

3.4) To run models locally, you must first get an access token from Hugging Face. Log in to your Hugging Face account, navigate to your profile settings, and then select "Access Token" to obtain the necessary token.

![][image1]

3.5) Generate a new Hugging Face (HF) token, and then create a file named `~/.config/$USER/cosmos_curate/config.yaml` under your home directory. In this new file, you will need to enter your Hugging Face account credentials and API key.

```
huggingface:
    user: "your hugging face username"
    api_key: "your access token"
```

3.6) Download model weights for `TransnetV2`, `Cosmos-Reason1-7B`, and `T5-11B.`

```shell
$ cosmos-curate local launch -- pixi run python -m cosmos_curate.core.managers.model_cli download --models transnetv2,cosmos_reason1,t5_xxl
```

This above command will download all model weights to your cosmos-curate workspace, which by default is at `"${HOME}/cosmos_curate_local_workspace"`.

In case you want to change the workspace location, you can define environment variable `COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX` to change it to `"${COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX}/cosmos_curate_local_workspace”`.

For example

```shell
$ export COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX=~/projects/cosmos_curate_local_workspace
```

As of Nov 21, 2025, if you are using `jbowles/qwen3-vl-235b-a22b-instruct` branch for qwen3\_v1\_30b and qwen3\_v1\_235b, you may use the below command to download qwen weights.

You will require approximately **1.2TB** of local machine storage space. Consult the FAQ for alternative methods to acquire these models.

```shell
cosmos-curate local launch -- pixi run python -m cosmos_curate.core.managers.model_cli download --models transnetv2,cosmos_reason1,t5_xxl,qwen3_vl_30b,qwen3_vl_235b
```

3.7) Preparing `aws` cluster by login to `aws-iad-cs-002-login-01`.

To address the limited storage in the home directory, the local workspace for Cosmos Curate is directed to the `/project/cosmos` directory.

```shell
$ cd ~

$ mkdir -p /project/cosmos/$USER/cosmos_curate_local_workspace
$ ln -s /project/cosmos/$USER/cosmos_curate_local_workspace ./cosmos_curate_local_workspace

$ mkdir -p /project/cosmos/$USER/container_images
$ ln -s /project/cosmos/$USER/container_images ./container_images
```

Append `COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX` to your .bashrc file.

```
# ~/.bashrc

export COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX=$HOME/cosmos_curate_local_workspace
```

Source your .bashrc file on login node.

```shell
$ source ~/.bashrc
```

3.8) This step, executed on your **local machine**, synchronizes configuration, AWS credentials (`~/.aws/credentials`), and models with the AWS cluster. 

```shell
$ cd cosmos-curate
$ source .venv/bin/activate
$ export SLURM_USER_DIR=/home/$USER
$ source examples/slurm/source_me_env_vars.sh
```

Upload configuration.

```shell
# copy ~/.config/cosmos_curate/config.yaml

$ ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p ${SLURM_COSMOS_CURATE_CONFIG_DIR}

$ rsync -avh ~/.config/cosmos_curate/config.yaml aws-iad-cs-002-login-01.nvidia.com:${SLURM_COSMOS_CURATE_CONFIG_DIR}/config.yaml
```

If you have existing AWS credentials, you may skip the step to upload credentials.

```shell
# (optional) copy ~/.aws/credentials if using S3-compatible storage

$ ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p ${SLURM_AWS_CREDS_DIR}

$ rsync -avh ~/.aws/credentials aws-iad-cs-002-login-01.nvidia.com:${SLURM_AWS_CREDS_DIR}/credentials
```

Upload models from local to AWS cluster.

```shell
# copy models

$ ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p ${SLURM_WORKSPACE}/models

$ rsync -avh --progress ${COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX:-$HOME}/cosmos_curate_local_workspace/models/ aws-iad-cs-002-login-01.nvidia.com:${SLURM_WORKSPACE}/models/
```

**Alternatively**, You can also update the `/examples/slurm/sync_config_creds_models.sh` file with the correct AWS login node name. Running this script will then update the **configurations**, **AWS credentials**, and **download the necessary models on the cluste**r.

```shell
if [ -z "${SLURM_COSMOS_CURATE_CONFIG_DIR}" ]; then
    echo "Error: SLURM_COSMOS_CURATE_CONFIG_DIR is not defined"
else
    echo "sync-ing cosmos_curate config yaml"
    ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p "${SLURM_COSMOS_CURATE_CONFIG_DIR}"
    rsync -avh ~/.config/cosmos_curate/config.yaml "aws-iad-cs-002-login-01.nvidia.com:${SLURM_COSMOS_CURATE_CONFIG_DIR}/config.yaml"
fi

if [ -z "${SLURM_AWS_CREDS_DIR}" ]; then
    echo "SLURM_AWS_CREDS_DIR is not defined, skipping AWS creds sync"
elif [ -f ~/.aws/credentials ]; then
    echo "sync-ing aws creds"
    ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p "${SLURM_AWS_CREDS_DIR}"
    rsync -avh ~/.aws/credentials "aws-iad-cs-002-login-01.nvidia.com:${SLURM_AWS_CREDS_DIR}/credentials"
else
    echo "AWS credentials file ~/.aws/credentials not found, skipping AWS creds sync"
fi

if [ -z "${SLURM_AZURE_CREDS_DIR}" ]; then
    echo "SLURM_AZURE_CREDS_DIR is not defined, skipping Azure creds sync"
elif [ -f ~/.azure/credentials ]; then
    echo "sync-ing azure creds"
    ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p "${SLURM_AZURE_CREDS_DIR}"
    rsync -avh ~/.azure/credentials "aws-iad-cs-002-login-01.nvidia.com:${SLURM_AZURE_CREDS_DIR}/credentials"
else
    echo "Azure credentials file ~/.azure/credentials not found, skipping Azure creds sync"
fi

if [ -z "${SLURM_WORKSPACE}" ]; then
    echo "Error: SLURM_WORKSPACE is not defined"
else
    echo "sync-ing models"
    ssh aws-iad-cs-002-login-02.nvidia.com mkdir -p "${SLURM_WORKSPACE}/models"
    rsync -avh --progress "${COSMOS_CURATE_LOCAL_WORKSPACE_PREFIX:-$HOME}/cosmos_curate_local_workspace/models/" \
        "aws-iad-cs-002-login-01.nvidia.com:${SLURM_WORKSPACE}/models/"
fi


```

See [here](https://github.com/nvidia-cosmos/cosmos-curate/blob/main/docs/client/END_USER_GUIDE.md#launch-pipelines-on-slurm) for additional information and troubleshooting.

3.9) On your **local machine**, install [`enroot`](https://github.com/NVIDIA/enroot/blob/main/doc/installation.md).

```shell
$ arch=$(dpkg --print-architecture)

$ curl -fSsL -O https://github.com/NVIDIA/enroot/releases/download/v4.0.1/enroot_4.0.1-1_${arch}.deb

$ curl -fSsL -O https://github.com/NVIDIA/enroot/releases/download/v4.0.1/enroot+caps_4.0.1-1_${arch}.deb

$ sudo apt install -y ./*.deb
```

3.10) Create a .sqsh image of the cosmos-curate docker image that was built in section 3.3. If the image name was not recorded at the time of build, it can be retrieved using the `docker image ls` command.

```shell
$ export COSMOS_CURATE_IMAGE_NAME="cosmos-curate.sqsh"

$ enroot import --output $COSMOS_CURATE_IMAGE_NAME dockerd://cosmos-curate:1.0.0
```

3.11) Copy the .sqsh file to the slurm cluster.

```shell
$ source examples/slurm/source_me_env_vars.sh

$ rsync -avh --progress $COSMOS_CURATE_IMAGE_NAME "aws-iad-cs-002-login-01.nvidia.com:${SLURM_IMAGE_DIR}/"
```

This step might take up to 30 minutes.

3.12) Add the source-code mount to the $CONTAINER\_MOUNTS, this will use the source code that is located at "`${SLURM_SOURCE_DIR}/cosmos_curate/`" on the cluster and will override the source that is inside the container.

```shell
$ source examples/slurm/source_me_source_code_mount.sh
```

3.13) Sync the source code in `cosmos-curate/cosmos_curate` to the Slurm cluster whenever the pipeline code is modified.

```shell
$ ssh aws-iad-cs-002-login-01.nvidia.com mkdir -p ${SLURM_SOURCE_DIR}/cosmos_curate/

$ rsync -avh ./cosmos_curate/ aws-iad-cs-002-login-01.nvidia.com:${SLURM_SOURCE_DIR}/cosmos_curate/
```

3.14) The following example illustrates the procedure for splitting and captioning videos. Please run the commands provided below on your **local machine**.

```shell
$ cd cosmos-curate
$ uv sync
$ source .venv/bin/activate
$ export SLURM_USER_DIR=/home/$USER
$ source examples/slurm/source_me_env_vars.sh
$ export COSMOS_CURATE_IMAGE_NAME=cosmos-curate.sqsh

# perform split and caption
$ cosmos-curate slurm submit \
  --login-node aws-iad-cs-002-login-02.nvidia.com  \
  --username $USER \
  --account dir_cosmos_gen \
  --partition pool0_cosmos \
  --gres=gpu:8 \
  --num-nodes=1 \
  --time=48:00:00 \
  --job-name "bones_20251118_split_qwen3_vl_235b" \
  --container-mounts "${CONTAINER_MOUNTS},/project:/project" \
  --remote-files-path "${SLURM_USER_DIR}/job_info" \
  --container-image "${SLURM_IMAGE_DIR}/${COSMOS_CURATE_IMAGE_NAME}" \
    -- python -m cosmos_curate.pipelines.video.run_pipeline split \
        --input-video-path s3://cosmos_generation/hoi/raw/251118/processed/freya/sorted_output_crop \
        --output-clip-path s3://cosmos_generation/hoi/data/251118/processed/freya/sorted_output_crop_qwen3_235b_curated_tmp/ \
        --no-generate-embeddings \
        --generate-cosmos-predict-dataset predict2 \
        --splitting-algorithm transnetv2 \
        --transnetv2-min-length-frames 60 \
        --transnetv2-threshold 0.3\
        --captioning-sampling-fps 30.0 \
        --captioning-algorithm qwen3_vl_235b \
        --captioning-window-size 256 \
        --limit 0
```

Upon successful submission and completion of the job, the system will output the corresponding job ID.

```
Submitted batch job 1576243
Job submitted with ID: 1576243
```

To view the log on your local machine, run the command below, substituting your submitted job ID for the placeholder.

```shell
$ cosmos-curate slurm job-log \
  --login-node aws-iad-cs-002-login-02.nvidia.com \
  --username $USER \
  --job-id JOB_ID
```

To locate the log directory and view logs from slurm nodes, you must first run the following command from your local machine:

```shell
$ echo $SLURM_LOG_DIR
```

Next, navigate to the slurm node location and use the following command to stream the log:

```shell
$ tail -f /project/cosmos/liling/job_logs/<job_name>_<job_id>.log
```

3.15) The following example illustrates the procedure for **sharding** videos. Please run the commands provided below on your local machine.

```shell
$ cd cosmos-curate
$ uv sync
$ source .venv/bin/activate

$ export SLURM_USER_DIR=/home/$USER
$ source examples/slurm/source_me_env_vars.sh
$ export COSMOS_CURATE_IMAGE_NAME=cosmos-curate.sqsh

# perform sharding
$ cosmos-curate slurm submit \
  --login-node aws-iad-cs-002-login-02.nvidia.com  \
  --username $USER \
  --account dir_cosmos_gen \
  --partition pool0_cosmos \
  --gres=gpu:8 \
  --time=48:00:00 \
  --num-nodes 1 \
  --job-name "liling-test-shard_dominoes_test" \
  --container-mounts "${CONTAINER_MOUNTS},/project:/project" \
  --remote-files-path "${SLURM_USER_DIR}/job_info" \
  --container-image "${SLURM_IMAGE_DIR}/${COSMOS_CURATE_IMAGE_NAME}" \
    -- python -m cosmos_curate.pipelines.video.run_pipeline shard \
        --input-clip-path s3://cosmos_generation/hoi/data/DEx_YCB_curated/ \
        --output-dataset-path s3://cosmos_generation/hoi/data/20251120_DExYCB_default/ \
        --annotation-version v0
```

3.16) ***IMPORTANT***: After Sharding, to create a webdataset compatible with cosmos-predict2p5, please refer to the following script. 

```shell
Cosmos-Curate.md?ref_type=heads#additional-utilities
```

## 4\) FAQ

1) **Question:** I'm unable to download models, such as qwen3, due to their massive size \~550GB locally and then upload them to the Slurm node due to limitations in my storage and internet bandwidth. What's the recommended alternative?

    **Answer:** Symlink the existing models on the Slurm storage into your local Cosmos Curate workspace.

```shell
$ ln -s /project/cosmos/mramezanali/cosmos_curate_local_workspace/models 
/project/cosmos/$USER/cosmos_curate_local_workspace/models
```

2) **Question:** I’m seeing the following error after running a pipeline.  
   `ValueError: Profile default not found in config file /creds/s3_creds`  
   **Answer:** Ensure a `[default]` profile is present in your `~/.aw/credentials` file. This profile must be added either locally or remotely on the Slurm node. If added locally, you will need to sync it with the Slurm node (refer to section 3.8).

```
# ~/.aws/credentials

[default]
aws_access_key_id = team-cosmos
aws_secret_access_key = YOUR_ACCESS_KEY
region = us-east-1
endpoint_url = https://pdx.s8k.io
```

3) **Question:** I’m seeing the following error after running qwen3 captioning pipeline.  
   `ValueError: Model weights Qwen/Qwen3-VL-235B-A22B-Instruct does not exist at /config/models/Qwen/Qwen3-VL-235B-A22B-Instruct`  
   **Answer:** Ensure the `qwen3` model is present within your `cosmos_curate_local_workspace/models` directory. You have two options for this: upload the model to this location or copy it from another existing location on the slurm storage. For further details, refer to FAQ question 1, as well as sections 3.6 and 3.8.

## 5\) References

1) [Curate data for Cosmos Predict Fine-Tuning using Cosmos Curator](https://nvidia-cosmos.github.io/cosmos-cookbook/recipes/data_curation/predict2_data/data_curation.html)  
2) [Launch Cosmos-Curate Pipelines on Slurm](https://github.com/nvidia-cosmos/cosmos-curate/blob/main/docs/client/END_USER_GUIDE.md#launch-pipelines-on-slurm)

[image1]: <data:image/png;base64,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>