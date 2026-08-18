# 深蹲识别后端(路径 B:姿态估计 + 规则计数)

把「模拟推理」升级成**真实模型推理**的第一版:输入一段深蹲视频,输出真实的
**完成次数 / 每次标准度 / 时间戳**。本地 CPU 即可运行,无需 GPU、无需起服务器。

> 当前版本只做**深蹲**。用姿态估计拿关键点,再用规则算次数和标准度——
> 精确计数、量化标准度这类任务,专用视觉模型比大模型更准、更可解释。

## 链路

```
视频 mp4
  → 抽帧(frame_sampler,默认 6fps,降算力)
  → 姿态估计(pose_estimator,MediaPipe,每帧 33 关键点)
  → 计数 + 标准度(squat_counter,髋-膝-踝角度 + 状态机)
  → 结构化 JSON(analyze.py):次数 / 每次是否标准 / 时间戳 / 检出率
```

## 文件

| 文件 | 职责 |
|---|---|
| `config.py` | 所有可调参数(抽帧率、角度阈值)集中在此 |
| `frame_sampler.py` | 视频抽帧 |
| `pose_estimator.py` | 每帧 → 人体关键点(MediaPipe) |
| `squat_counter.py` | 关键点序列 → 深蹲次数 + 标准度(状态机 + 角度) |
| `analyze.py` | 入口:串起全链路,输出 JSON |

## 安装与运行

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # 建议用虚拟环境
pip install -r requirements.txt

# 跑一段深蹲视频(先用 10~30 秒短视频)
python analyze.py path/to/squat.mp4

# 可调抽帧率、导出 JSON
python analyze.py path/to/squat.mp4 --fps 8 --out result.json
```

## 输出示例

```json
{
  "action": "squat",
  "count": 12,
  "standard_count": 10,
  "standard_rate": 0.833,
  "reps": [
    {"index": 1, "down_time": 1.83, "min_knee_angle": 88.5, "is_standard": true},
    {"index": 8, "down_time": 15.20, "min_knee_angle": 105.2, "is_standard": false}
  ],
  "detect_rate": 0.98,
  "video_meta": {"src_fps": 30.0, "target_fps": 6, "sampled_frames": 180}
}
```

## 参数怎么调(都在 `config.py`)

| 参数 | 含义 | 调整方向 |
|---|---|---|
| `TARGET_FPS` | 每秒抽几帧 | 慢动作 6~8;快动作调到 12~15 |
| `SQUAT_KNEE_ANGLE_DOWN` | 判定"下蹲"的膝角阈值 | 蹲不够深才计数 → 调小 |
| `SQUAT_KNEE_ANGLE_UP` | 判定"站起"的膝角阈值 | — |
| `STANDARD_DEPTH_KNEE_ANGLE` | 判"标准"所需最低膝角 | 要求更严 → 调小 |
| `MIN_REP_DURATION_SEC` | 一次深蹲最短时长 | 抖动误计多 → 调大 |

## 接入评测

`reps` 里每次带 `down_time` 时间戳,可与人工标注真值(GT)按 `±0.5s` 容差对齐,
算计数命中率、标准度混淆矩阵,把「打标 → 评测 → 盲区发现」跑成真实数据闭环。

## 说明

- 只处理预先录制的视频;摄像头实时识别为后续能力。
- 所有推理在本地完成,视频不出本机。
