# Stop any existing Ray cluster first
ray stop

export CUDA_VISIBLE_DEVICES=0,1,2,3

# Start fresh Ray cluster
ray start --head --port=6379

LIST=/home/xuboyu/Projects/ml-mobileclip-dr/reolink_mmr_shards_remain.txt
# python3 scripts/gen.py \
#     --datagen-type embedding \
#     --input "/data/xuboyu/reolink_mmr/20241022/{0..19}.tar"\
#     --output /data/xuboyu/reolink_mmr_dr_test \
#     --output-shard-name-format orig \
#     --mirror-base-dir /data/xuboyu/reolink_mmr \
#     --min-actors 3 \
#     --max-actors 3 \
#     --batch-size 32 \
#     --model-name 'ViT-L-14,ViT-L-14' \
#     --pretrained '/home/xuboyu/Projects/ml-mobileclip-dr/teacher_models/DFN2B-CLIP-ViT-L-14/open_clip_pytorch_model.bin,/home/xuboyu/Projects/ml-mobileclip-dr/teacher_models/DFN2B-CLIP-ViT-L-14-39B/open_clip_pytorch_model.bin' \
#     --num-samples 30 \
#     --syn-text-key-regex "^syn_text$" \
#     --aug-config '{"normalize": {"mean": [0.48145466, 0.4578275, 0.40821073], "std": [0.26862954, 0.26130258, 0.27577711]}, "rand_augment": {"enable": true, "p": 1.0}, "random_resized_crop": {"interpolation": "bicubic", "size": 224}, "to_rgb": {"enable": true}, "to_tensor": {"enable": true}}' \
#     --output-format wds \
#     --verbose \
#     --local \
#     --no-local-timestamp \
#     --checkpoint-upload-freq 2 \

python3 scripts/gen.py \
    --datagen-type embedding \
    --input @"$LIST" \
    --output /data/xuboyu/reolink_mmr_dr \
    --output-shard-name-format orig \
    --mirror-base-dir /data/xuboyu/reolink_mmr \
    --min-actors 4 \
    --max-actors 4 \
    --batch-size 4096 \
    --model-name 'ViT-L-14,ViT-L-14' \
    --pretrained '/home/xuboyu/Projects/ml-mobileclip-dr/teacher_models/DFN2B-CLIP-ViT-L-14/open_clip_pytorch_model.bin,/home/xuboyu/Projects/ml-mobileclip-dr/teacher_models/DFN2B-CLIP-ViT-L-14-39B/open_clip_pytorch_model.bin' \
    --num-samples 30 \
    --syn-text-key-regex "^syn_text$" \
    --aug-config '{"normalize": {"mean": [0.48145466, 0.4578275, 0.40821073], "std": [0.26862954, 0.26130258, 0.27577711]}, "rand_augment": {"enable": true, "p": 1.0}, "random_resized_crop": {"interpolation": "bicubic", "size": 224}, "to_rgb": {"enable": true}, "to_tensor": {"enable": true}}' \
    --output-format wds \
    --verbose \
    --local \
    --no-local-timestamp \
    --checkpoint-upload-freq 1 \
    --bfloat16 \