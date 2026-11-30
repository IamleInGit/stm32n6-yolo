#!/usr/bin/env python3
"""生成 person_v3 数据集：coco128 正样本 + 自己拍的硬负样本。

和 v2 的区别：
  v2 的负样本是 coco128 里随机的「无 person 图」——属于**简单负样本**，模型本来就不会错，
     实验证明加了反而更差（见 docs/04-baseline-pipeline.md §6）
  v3 的负样本是**自己拍的硬负样本**——手、海报人脸、手办、包装图案等「像人但不是人」的东西

用法：
    python notebooks/make_dataset_v3.py [--hardneg 目录] [--max-neg 30]

    --hardneg  硬负样本图片目录，默认 D:\\STM32N6\\yolo-baseline\\datasets\\hardneg_frames
    --max-neg  最多用多少张负样本（控制正负比例，建议 25~33%）

输出：D:\\STM32N6\\yolo-baseline\\datasets\\person_v3
"""

import random
import shutil
import sys
from pathlib import Path

PERSON_CLASS = 0
SPLIT = 0.8
SEED = 0
DEF_HARDNEG = r"D:\STM32N6\yolo-baseline\datasets\hardneg_frames"
OUT_ROOT = Path(r"D:\STM32N6\yolo-baseline\datasets\person_v3")

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def main(argv):
    hardneg_dir = Path(DEF_HARDNEG)
    max_neg = 30
    if "--hardneg" in argv:
        hardneg_dir = Path(argv[argv.index("--hardneg") + 1])
    if "--max-neg" in argv:
        max_neg = int(argv[argv.index("--max-neg") + 1])

    from ultralytics.data.utils import check_det_dataset

    info = check_det_dataset("coco128.yaml")
    src_root = Path(info["path"])
    img_dir = src_root / "images" / "train2017"
    lbl_dir = src_root / "labels" / "train2017"

    # ---- 正样本 ----
    pos, n_box = [], 0
    for lbl in sorted(lbl_dir.glob("*.txt")):
        lines = []
        for raw in lbl.read_text(encoding="utf-8").splitlines():
            p = raw.split()
            if len(p) == 5 and int(p[0]) == PERSON_CLASS:
                lines.append("0 " + " ".join(p[1:]))
        if not lines:
            continue
        img = img_dir / (lbl.stem + ".jpg")
        if img.exists():
            pos.append((img, lines))
            n_box += len(lines)
    print(f"正样本(coco128 含 person): {len(pos)} 张 / {n_box} 个框")

    # ---- 硬负样本 ----
    neg = []
    if hardneg_dir.exists():
        for f in sorted(hardneg_dir.iterdir()):
            if f.suffix.lower() in IMG_EXT:
                neg.append((f, []))
    print(f"硬负样本目录: {hardneg_dir}")
    print(f"  找到 {len(neg)} 张")

    rng = random.Random(SEED)
    rng.shuffle(neg)
    if len(neg) > max_neg:
        print(f"  只取前 {max_neg} 张（控制负样本比例）")
        neg = neg[:max_neg]
    if neg:
        ratio = len(neg) / (len(pos) + len(neg)) * 100
        print(f"  负样本占比: {ratio:.0f}%（建议 20~33%）")

    items = pos + neg
    rng.shuffle(items)
    n_train = int(len(items) * SPLIT)
    splits = {"train": items[:n_train], "val": items[n_train:]}

    # 清空旧输出，避免 train/val 数据泄漏
    if OUT_ROOT.exists():
        for stale in ("images", "labels"):
            p = OUT_ROOT / stale
            if p.exists():
                shutil.rmtree(p)
                print(f"  已清空旧目录: {p.name}/")
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        (OUT_ROOT / sub).mkdir(parents=True, exist_ok=True)

    for split, rows in splits.items():
        n_pos = sum(1 for _, l in rows if l)
        for i, (img, lines) in enumerate(rows):
            name = f"{img.stem}.jpg"
            dst = OUT_ROOT / "images" / split / name
            shutil.copy2(img, dst)
            (OUT_ROOT / "labels" / split / (Path(name).stem + ".txt")).write_text(
                ("\n".join(lines) + "\n") if lines else "", encoding="utf-8")
        print(f"  {split}: {len(rows)} 张（正样本 {n_pos}，负样本 {len(rows) - n_pos}）")

    yaml_path = OUT_ROOT / "person_v3.yaml"
    yaml_path.write_text(
        f"path: {OUT_ROOT.as_posix()}\ntrain: images/train\nval: images/val\nnc: 1\nnames: ['person']\n",
        encoding="utf-8")
    print(f"\n数据集: {OUT_ROOT}")
    print(f"配置  : {yaml_path}")
    print(f"\n校验：训练日志里 'Val: Images N' 应等于 {len(splits['val'])}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main(sys.argv))
