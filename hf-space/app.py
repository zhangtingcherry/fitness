"""
Hugging Face Spaces 入口 —— 上传深蹲视频,自动输出:完成次数 / 每次标准度 / 时间戳。

复用本地后端的同一套模块(抽帧 → 姿态估计 → 计数/标准度),
只是把"命令行入口"换成"网页上传入口"(Gradio)。
用户在浏览器上传视频 → 后端在 Space 的服务器上跑真实推理 → 结果显示在页面上。
"""

import gradio as gr

from config import TARGET_FPS
from frame_sampler import extract_frames
from pose_estimator import PoseEstimator
from squat_counter import count_squats


def analyze(video_path, target_fps):
    """对一段视频跑完整推理链路,返回结构化 dict。"""
    frames, timestamps, meta = extract_frames(video_path, target_fps)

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

    reps, summary = count_squats(keypoints_seq, timestamps)
    detect_rate = round(detected / len(frames), 3) if frames else 0.0

    return {
        "action": "squat",
        "count": summary["count"],
        "standard_count": summary["standard_count"],
        "standard_rate": summary["standard_rate"],
        "reps": reps,
        "detect_rate": detect_rate,
        "video_meta": meta,
    }


def run(video, fps):
    """Gradio 回调:接收上传的视频,返回 (摘要文本, 每次明细表格, 原始 JSON)。"""
    if not video:
        return "请先上传一段深蹲视频。", None, {}

    result = analyze(video, float(fps))

    # 顶部摘要
    summary_md = (
        f"### 识别结果\n"
        f"- **完成次数**:{result['count']} 次\n"
        f"- **标准次数**:{result['standard_count']} 次\n"
        f"- **标准率**:{round(result['standard_rate'] * 100)}%\n"
        f"- **帧检出率**(置信度提示):{round(result['detect_rate'] * 100)}%\n"
    )

    # 每次深蹲明细表
    rows = []
    for r in result["reps"]:
        rows.append([
            r["index"],
            f"{r['down_time']} s",
            f"{r['min_knee_angle']}°",
            "✓ 标准" if r["is_standard"] else "✗ 不够深",
        ])
    if not rows:
        summary_md += "\n> 未检测到完整深蹲,可尝试调低抽帧率或换一段更清晰、正面的视频。"

    return summary_md, rows, result


with gr.Blocks(title="深蹲动作识别 · 真实模型推理") as demo:
    gr.Markdown(
        "# 🦵 深蹲动作识别 · 真实模型推理\n"
        "上传一段深蹲视频,系统用**姿态估计(MediaPipe)+ 规则计数**,"
        "输出真实的完成次数、每次标准度和时间戳。\n\n"
        "> 精确计数、量化标准度这类任务,专用视觉模型比大模型更准、更可解释,还能本地跑不泄露隐私。"
    )
    with gr.Row():
        with gr.Column():
            video_in = gr.Video(label="上传深蹲视频(建议 10~30 秒,正面拍摄)")
            fps_in = gr.Slider(4, 15, value=TARGET_FPS, step=1,
                               label="抽帧率(慢动作 6~8,快动作调高)")
            btn = gr.Button("▶ 开始识别", variant="primary")
        with gr.Column():
            summary_out = gr.Markdown()
            table_out = gr.Dataframe(
                headers=["第几次", "下蹲时间", "最低点膝角", "是否标准"],
                label="每一次深蹲明细",
                interactive=False,
            )
            json_out = gr.JSON(label="原始结构化结果(可对接评测)")

    btn.click(run, inputs=[video_in, fps_in],
              outputs=[summary_out, table_out, json_out])

    gr.Markdown(
        "---\n"
        "**链路**:视频 → 抽帧(降算力)→ 姿态估计逐帧出 33 个关键点 → "
        "髋-膝-踝角度 + 状态机算次数/标准度 → 结构化 JSON。"
    )


if __name__ == "__main__":
    demo.launch()
