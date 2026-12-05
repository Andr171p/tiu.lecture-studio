ARG PYTORCH_IMAGE=pytorch/pytorch:2.7.1-cuda12.8-cudnn9-runtime
FROM ${PYTORCH_IMAGE} AS dependencies

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl ffmpeg libgl1 libglib2.0-0 libsndfile1 sox \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

ARG FLASHHEAD_REV=95eb6daa3fef29601cd72ac57b5dbc25dbc59f8b
RUN mkdir -p /opt/flashhead \
    && curl --fail --location --retry 5 --output /tmp/flashhead.tar.gz \
        "https://codeload.github.com/Soul-AILab/SoulX-FlashHead/tar.gz/${FLASHHEAD_REV}" \
    && tar -xzf /tmp/flashhead.tar.gz --strip-components=1 -C /opt/flashhead \
    && rm /tmp/flashhead.tar.gz

FROM dependencies AS runtime
RUN sed -i \
      -e 's/COMPILE_MODEL = True/COMPILE_MODEL = False/' \
      -e 's/COMPILE_VAE = True/COMPILE_VAE = False/' \
      -e 's/from_pretrained(model_dir)/from_pretrained(model_dir, torch_dtype=self.param_dtype, low_cpu_mem_usage=True)/' \
      /opt/flashhead/flash_head/src/pipeline/flash_head_pipeline.py \
    && sed -i 's/generated_list.append(video.cpu())/generated_list.append(video.to(device="cpu", dtype=torch.uint8))/' \
      /opt/flashhead/generate_video.py \
    && sed -i '/^from flash_head.utils.cpu_face_handler import CPUFaceHandler$/d; /    face_detector = CPUFaceHandler()/i\    from flash_head.utils.cpu_face_handler import CPUFaceHandler' \
      /opt/flashhead/flash_head/utils/facecrop.py
COPY media.py download-weights.sh ./
ENTRYPOINT ["python", "/app/media.py"]
CMD ["--help"]
