---
title: 深蹲动作识别
emoji: 🦵
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
---

# 深蹲动作识别 · 真实模型推理

上传一段深蹲视频,用姿态估计(MediaPipe)+ 规则计数,输出真实的完成次数、每次标准度和时间戳。

**链路**:视频 → 抽帧 → 姿态估计(33 关键点)→ 髋-膝-踝角度 + 状态机 → 结构化 JSON。
