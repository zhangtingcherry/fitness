"""
深蹲计数 + 标准度判定 —— 路径 B 的核心业务逻辑。

关键点:姿态模型只给"每帧关节坐标",它不知道"什么算一次深蹲"。
这里用一个状态机 + 几何角度,在坐标序列之上算出:
    · 做了几次(rep 计数)
    · 每次发生在什么时间(时间戳,供评测按 ±0.5s 容差对齐)
    · 每次标不标准(最低点膝角是否蹲到位)

这就是"专用视觉模型不会做、必须自己写"的那部分。
"""

import math

from config import (
    SQUAT_KNEE_ANGLE_DOWN,
    SQUAT_KNEE_ANGLE_UP,
    MIN_REP_DURATION_SEC,
    STANDARD_DEPTH_KNEE_ANGLE,
)


def _angle(a, b, c):
    """
    计算 ∠abc 的角度(度)。b 是顶点。
    a/b/c 都是 (x, y)。用向量夹角公式。
    """
    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 == 0 or n2 == 0:
        return 180.0
    cos = max(-1.0, min(1.0, dot / (n1 * n2)))
    return math.degrees(math.acos(cos))


def _knee_angle(kp):
    """取双腿膝关节角度的平均值(髋-膝-踝三点)。kp 是某帧的关键点 dict。"""
    angles = []
    for side in ("left", "right"):
        hip = kp.get(f"{side}_hip")
        knee = kp.get(f"{side}_knee")
        ankle = kp.get(f"{side}_ankle")
        if hip and knee and ankle:
            angles.append(_angle(hip[:2], knee[:2], ankle[:2]))
    if not angles:
        return None
    return sum(angles) / len(angles)


def count_squats(keypoints_seq, timestamps):
    """
    对整段视频的关键点序列做深蹲计数与标准度判定。

    参数:
        keypoints_seq: 每帧的关键点 dict 列表(None 表示该帧没检测到人)
        timestamps:    每帧对应的时间戳(秒),与 keypoints_seq 一一对应

    返回:
        reps: 列表,每个元素是一次深蹲:
              {"index", "down_time", "min_knee_angle", "is_standard"}
        summary: 汇总 {"count", "standard_count", "standard_rate"}
    """
    # 状态机:UP(站立) <-> DOWN(下蹲中)
    state = "UP"
    down_start_time = None      # 本次下蹲进入 DOWN 的时间
    min_angle_in_rep = 180.0    # 本次下蹲过程中的最小膝角(最低点)
    reps = []

    for kp, t in zip(keypoints_seq, timestamps):
        if kp is None:
            continue
        angle = _knee_angle(kp)
        if angle is None:
            continue

        if state == "UP":
            # 膝角变小到阈值以下 → 进入下蹲
            if angle <= SQUAT_KNEE_ANGLE_DOWN:
                state = "DOWN"
                down_start_time = t
                min_angle_in_rep = angle
        elif state == "DOWN":
            # 记录本次下蹲过程中最低点
            min_angle_in_rep = min(min_angle_in_rep, angle)
            # 膝角回到站立阈值以上 → 完成一次
            if angle >= SQUAT_KNEE_ANGLE_UP:
                duration = t - (down_start_time or t)
                # 时长过短视为抖动误触,丢弃
                if duration >= MIN_REP_DURATION_SEC:
                    is_standard = min_angle_in_rep <= STANDARD_DEPTH_KNEE_ANGLE
                    reps.append({
                        "index": len(reps) + 1,
                        "down_time": round(down_start_time, 2),
                        "min_knee_angle": round(min_angle_in_rep, 1),
                        "is_standard": is_standard,
                    })
                state = "UP"

    standard_count = sum(1 for r in reps if r["is_standard"])
    summary = {
        "count": len(reps),
        "standard_count": standard_count,
        "standard_rate": round(standard_count / len(reps), 3) if reps else 0.0,
    }
    return reps, summary
