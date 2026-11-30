#!/usr/bin/env python3
"""从手机拍的视频/照片里抽出硬负样本帧。

为什么不直接拍照：
  一段 10 秒视频 = 20~30 张不同角度的帧，比一张张摆拍省力，多样性也更好。

用法：
    python notebooks/extract_frames.py <输入目录> [输出目录] [--fps 1] [--max 40]

输入目录里放：视频（.mp4/.mov）和/或照片（.jpg/.png）
输出：抽出的 jpg 帧，文件名带来源，方便追溯

筛选逻辑：
  - 按 --fps 抽帧（默认每秒 1 帧）
  - 丢掉过暗/过亮/过糊的帧（避免无效样本）
  - 按 --max 限制总数，均匀采样
"""

import sys
from pathlib import Path

import cv2
import numpy as np

VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".m4v"}
IMAGE_EXT = {".jpg", ".jpeg", ".png"}


def quality_ok(frame):
    """过滤掉过糊/过暗/过亮的帧。"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean = float(gray.mean())
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if mean < 25 or mean > 235:      # 太暗 / 过曝
        return False
    if sharp < 30:                    # 太糊
        return False
    return True


def main(argv):
    src = Path(argv[1])
    fps = 1.0
    cap_n = 40
    if "--fps" in argv:
        fps = float(argv[argv.index("--fps") + 1])
    if "--max" in argv:
        cap_n = int(argv[argv.index("--max") + 1])

    out = Path(argv[2]) if len(argv) > 2 and not argv[2].startswith("--") else src / "_frames"
    out.mkdir(parents=True, exist_ok=True)

    picked = []
    for f in sorted(src.iterdir()):
        if f.suffix.lower() in VIDEO_EXT:
            vc = cv2.VideoCapture(str(f))
            src_fps = vc.get(cv2.CAP_PROP_FPS) or 30.0
            step = max(1, int(round(src_fps / fps)))
            idx = 0
            n = 0
            while True:
                ok, frame = vc.read()
                if not ok:
                    break
                if idx % step == 0 and quality_ok(frame):
                    picked.append((f.stem, n, frame))
                    n += 1
                idx += 1
            vc.release()
            print(f"  {f.name}: 抽到 {n} 帧")
        elif f.suffix.lower() in IMAGE_EXT:
            img = cv2.imread(str(f))
            if img is not None and quality_ok(img):
                picked.append((f.stem, 0, img))
                print(f"  {f.name}: 1 张")
            else:
                print(f"  {f.name}: 质量不合格，跳过")

    if not picked:
        print("没有抽到任何帧")
        return 1

    # 均匀采样到 cap_n
    if len(picked) > cap_n:
        idxs = np.linspace(0, len(picked) - 1, cap_n).astype(int)
        picked = [picked[i] for i in idxs]

    for k, (stem, n, frame) in enumerate(picked):
        # 统一缩到最长边 1280，减少体积
        h, w = frame.shape[:2]
        if max(h, w) > 1280:
            s = 1280.0 / max(h, w)
            frame = cv2.resize(frame, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(out / f"{stem}_{k:03d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])

    print(f"\n共输出 {len(picked)} 张 -> {out}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv))
