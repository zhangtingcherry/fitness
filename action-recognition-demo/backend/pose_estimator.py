"""
姿态估计模块 —— 把每一帧图像变成人体关键点坐标。

这里用 MediaPipe Pose(Google 出品的轻量姿态模型,CPU 友好,专为端上设计)。
它对每帧输出 33 个人体关键点的 (x, y, 可见度)。
本模块只做"图像 → 关键点",不含任何业务判断(计数/标准度在别的模块)。
"""

import mediapipe as mp

from config import KEYPOINT_CONFIDENCE_MIN

# MediaPipe 关键点索引(我们计数只需要下半身这几个)
# 完整定义见 https://developers.google.com/mediapipe
LM = {
    "left_hip": 23, "right_hip": 24,
    "left_knee": 25, "right_knee": 26,
    "left_ankle": 27, "right_ankle": 28,
}


class PoseEstimator:
    """封装 MediaPipe Pose,提供"逐帧出关键点"的能力。"""

    def __init__(self):
        self._pose = mp.solutions.pose.Pose(
            static_image_mode=False,       # 视频序列模式,内部会用上一帧做平滑
            model_complexity=1,            # 0/1/2,越大越准越慢;1 是 CPU 甜点
            min_detection_confidence=KEYPOINT_CONFIDENCE_MIN,
            min_tracking_confidence=KEYPOINT_CONFIDENCE_MIN,
        )

    def infer(self, frame_bgr):
        """
        对单帧做姿态估计。

        返回:
            一个 dict:关键点名 -> (x, y, visibility),归一化坐标(0~1)。
            若没检测到人,返回 None。
        """
        # MediaPipe 要 RGB,OpenCV 给的是 BGR
        import cv2
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = self._pose.process(rgb)
        if not result.pose_landmarks:
            return None

        lms = result.pose_landmarks.landmark
        out = {}
        for name, i in LM.items():
            p = lms[i]
            out[name] = (p.x, p.y, p.visibility)
        return out

    def close(self):
        self._pose.close()
