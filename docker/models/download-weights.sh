#!/bin/sh
set -eu

download() {
    repo=$1
    revision=$2
    target=$3
    shift 3
    for file in "$@"; do
        path="$target/$file"
        [ -s "$path" ] && continue
        mkdir -p "$(dirname "$path")"
        curl --fail --silent --show-error --location --retry 5 --retry-all-errors --connect-timeout 15 \
            --continue-at - --output "$path.part" "$repo/resolve/$revision/$file?download=true"
        mv "$path.part" "$path"
    done
}

silero() {
    mkdir -p "$root/silero"
    if [ ! -s "$root/silero/v5_6_ru.pt" ]; then
        curl --fail --silent --show-error --location --retry 5 --retry-all-errors --connect-timeout 15 \
            --output "$root/silero/v5_6_ru.pt.part" \
            "${SILERO_WEIGHTS_URL:-https://models.silero.ai/models/tts/ru/v5_6_ru.pt}"
        mv "$root/silero/v5_6_ru.pt.part" "$root/silero/v5_6_ru.pt"
    fi
}

aligner() {
    download "$hub/Qwen/Qwen3-ForcedAligner-0.6B" c7cbfc2048c462b0d63a45797104fc9db3ad62b7 \
        "$root/aligner" chat_template.json config.json generation_config.json merges.txt model.safetensors \
        preprocessor_config.json tokenizer_config.json vocab.json
}

avatar() {
    download "$hub/Soul-AILab/SoulX-FlashHead-1_3B" 74d81686a7bd750b276ec1ade295bc4077c5868a \
        "$root/flashhead" Model_Pro/config.json Model_Pro/diffusion_pytorch_model.safetensors VAE_Wan/Wan2.1_VAE.pth
    download "$hub/facebook/wav2vec2-base-960h" 22aad52d435eb6dbaf354bdad9b0da84ce7d6156 \
        "$root/wav2vec2" config.json model.safetensors preprocessor_config.json \
        special_tokens_map.json tokenizer_config.json vocab.json
}

root=${MODEL_ASSETS_DIR:-/weights}
hub=${HF_ENDPOINT:-https://huggingface.co}
case "${1:-all}" in
    silero) silero ;;
    aligner) aligner ;;
    avatar) avatar ;;
    all)
        silero & speech_pid=$!
        aligner & align_pid=$!
        avatar & avatar_pid=$!
        status=0
        for pid in "$speech_pid" "$align_pid" "$avatar_pid"; do
            wait "$pid" || status=1
        done
        exit "$status"
        ;;
    *) exit 2 ;;
esac
