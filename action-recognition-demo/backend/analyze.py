"""
分析入口 —— 串起"抽帧 → 姿态估计 → 计数/标准度",输出结构化结果。

用法(本地 CPU 直接跑,无需起服务器):
    python analyze.py path/to/squat.mp4
    python analyze.py path/to/squat.mp4 --fps 8 --out result.json

输出的 JSON 结构对齐前端 Demo 的字段:
    动作类别 / 完成次数 / 每次标准度 / 置信度提示 + 评测所需的时间戳。
"""

import argparse
import json
import sys

from config import TARGET_FPS
from frame_sampler import extract_frames
from pose_estimator import PoseEstimator
from squat_counter import count_squats


def analyze(video_path: str, target_fps: float = TARGET_FPS) -> dict:
    # 1) 抽帧:把视频稀疏采样成一串帧
    frames, timestamps, meta = extract_frames(video_path, target_fps)

    # 2) 姿态估计:每帧 → 关键点
    estimator = PoseEstimator()
    keypoints_seq = []
    detected = 0
    try:
        for f in frames:
            kp = estimator.infer(f)
            keypoints_seq.append(kp)
            if kp is not None:
                detected += 1
    finally:
        estimator.close()

    # 3) 计数 + 标准度:在关键点序列上跑状态机
    reps, summary = count_squats(keypoints_seq, timestamps)

    # 有效检出率:多少抽样帧真的检测到了人(粗略的"置信度"提示)
    detect_rate = round(detected / len(frames), 3) if frames else 0.0

    return {
        "action": "squat",                 # 本版本只做深蹲
        "count": summary["count"],         # 完成次数
        "standard_count": summary["standard_count"],
        "standard_rate": summary["standard_rate"],  # 标准率
        "reps": reps,                      # 每次的时间戳+膝角+是否标准(供评测对齐)
        "detect_rate": detect_rate,        # 帧检出率(置信度提示)
        "video_meta": meta,                # 抽帧/视频元信息,便于复现
    }


def main():
    ap = argparse.ArgumentParser(description="深蹲动作识别(路径 B:姿态估计 + 规则计数)")
    ap.add_argument("video", help="输入视频路径(mp4 等)")
    ap.add_argument("--fps", type=float, default=TARGET_FPS,
                    help=f"抽帧率,默认 {TARGET_FPS}。慢动作 6~8,快动作调高")
    ap.add_argument("--out", default=None, help="结果 JSON 输出路径;不填则打印到屏幕")
    args = ap.parse_args()

    result = analyze(args.video, args.fps)
    text = json.dumps(result, ensure_ascii=False, indent=2)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"已写入 {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    sys.exit(main())
