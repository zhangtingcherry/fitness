"""
抽帧模块 —— 把视频"稀疏采样"成一串帧,降低后续姿态模型的计算量。

核心思想:健身动作慢,相邻帧高度冗余;按目标帧率均匀抽样即可,
在几乎不损失计数/角度精度的前提下,把算力降到 1/N。
"""

import cv2  # OpenCV,用于读视频、取帧


def extract_frames(video_path: str, target_fps: float):
    """
    从视频中按 target_fps 均匀抽帧。

    参数:
        video_path: 视频文件路径(mp4 等)
        target_fps: 目标抽帧率(每秒取几帧)

    返回:
        frames:      抽出来的帧列表(每帧是一个 BGR 图像 ndarray)
        timestamps:  每帧对应的时间戳(秒),用于后续 rep 时间对齐
        meta:        视频元信息(原始 fps、总帧数、时长)
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0  # 原始帧率,拿不到时兜底 30
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    # 每隔 step 帧取 1 帧。例:原始 30fps、目标 6fps → step=5
    step = max(1, round(src_fps / target_fps))

    frames, timestamps = [], []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            frames.append(frame)
            timestamps.append(idx / src_fps)  # 该帧在原视频里的真实时间
        idx += 1
    cap.release()

    meta = {
        "src_fps": src_fps,
        "total_frames": total,
        "duration_sec": (total / src_fps) if src_fps else None,
        "sampled_frames": len(frames),
        "target_fps": target_fps,
        "step": step,
    }
    return frames, timestamps, meta
