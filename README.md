# 深蹲动作识别 · 真实模型推理 Demo

一个跑**真实模型推理**的动作识别 Demo:上传一段深蹲视频,系统用**姿态估计(MediaPipe Pose)+ 规则计数**,输出完成次数、每次动作的标准度和时间戳,结果以结构化 JSON 呈现,可直接对接下游评测。

> ✅ 这是**真实推理**,不是前端模拟:视频经抽帧 → 姿态估计 → 几何角度 + 状态机计数,全程本地运行,不依赖大模型、不上传数据。

---

## 为什么用「姿态估计 + 规则」而不是大模型

识别类任务的核心不在「能不能看出这是深蹲」,而在「**做了几次、每次标不标准、发生在什么时刻**」——这些要精确、可解释、可量化。

- **姿态模型只给坐标,不懂业务**:MediaPipe 输出每帧 33 个关节点坐标,但它不知道「什么算一次深蹲」。
- **业务逻辑必须自己写**:用髋-膝-踝三点算膝关节角度,配合 UP/DOWN 状态机做计数,再用最低点膝角判断是否蹲到位。这部分正是「专用视觉模型不会做、必须自己写」的地方。
- **相比大模型的优势**:计数更准、判定可解释(每次给出角度和时间戳)、本地运行数据不出端、无推理成本。

## 推理链路

```
视频 → 抽帧(TARGET_FPS≈6) → 姿态估计(MediaPipe Pose, 33 关键点)
     → 取髋/膝/踝 6 个下肢关键点 → 计算膝关节角度
     → UP/DOWN 状态机计数 + 最低点膝角判定标准度
     → 结构化 JSON 输出
```

## 输出示例(真实运行结果)

一段 1280×720 / 30fps / 7.1s 的深蹲视频,实测输出:

- **完成次数**:2 次
- **标准率**:100%
- **帧检出率**:100%
- **明细**:第 1 次 down_time 2.0s(最低点膝角 46.4°)、第 2 次 5.07s(74.5°)

结构化结果字段:`count / standard_count / standard_rate / reps[{index, down_time, min_knee_angle, is_standard}] / detect_rate / video_meta`,可直接对接下游评测。

## 目录结构

| 路径 | 说明 |
|------|------|
| `backend/` | 真实推理核心:`analyze.py`(入口)、`frame_sampler.py`(抽帧)、`pose_estimator.py`(MediaPipe 姿态估计)、`squat_counter.py`(计数 + 标准度)、`config.py`(阈值参数) |
| `hf-space/` | 同一套后端 + Gradio 网页界面,可部署到 Hugging Face Spaces / Colab,上传视频在浏览器里出结果 |
| `index.html` | 早期纯前端交互原型,仅演示「打标 → 评测 → 盲区发现」的流程界面,不做真实推理 |

## 本地运行(命令行,最快验证)

```bash
cd backend
pip install -r requirements.txt
python analyze.py squat.mp4          # 结果写入 result.json
```

## 网页版运行(Gradio,可分享)

```bash
cd hf-space
pip install -r requirements.txt
python app.py                        # 本地打开;或部署到 Colab / HF Spaces 生成公开链接
```

## 技术栈

- Python + MediaPipe Pose(姿态估计)
- OpenCV(视频抽帧)、NumPy(数值计算)
- 计数与标准度判定为自研规则逻辑(状态机 + 几何角度)
- 网页界面基于 Gradio

## 说明

不含任何敏感数据;推理全程本地运行,视频不上传第三方。
