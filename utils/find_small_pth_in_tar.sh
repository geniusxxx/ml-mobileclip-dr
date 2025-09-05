# python3 find_small_pth_in_tar.py \
#     --list reolink_mmr_dr_shards.txt \
#     --out small_pths.txt \
#     --threshold-kb 5

python3 find_small_pth_in_tar.py \
    /data/xuboyu/reolink_mmr_dr/20250126/{0..55}.tar \
    --out small_pths_0_55.txt \
    --threshold-kb 5