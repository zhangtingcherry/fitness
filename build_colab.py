"""生成一个自包含的 Colab 笔记本:把五个 py 文件的内容嵌进去,用户无需手动上传文件。"""
import json

SRC = "hf-space"
files = ["config.py", "frame_sampler.py", "pose_estimator.py", "squat_counter.py"]

# 读取四个后端模块内容
file_contents = {}
for fn in files:
    with open(f"{SRC}/{fn}", encoding="utf-8") as f:
        file_contents[fn] = f.read()


def code_cell(src_lines):
    return {
        "cell_type": "code",
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": src_lines,
    }


def md_cell(src_lines):
    return {"cell_type": "markdown", "metadata": {}, "source": src_lines}


cells = []

# --- 标题说明 ---
cells.append(md_cell([
    "# 🦵 深蹲动作识别 · 一键运行\n",
    "\n",
    "**用法:菜单栏「代码执行程序 → 全部运行」(Runtime → Run all),等最后一格打印出 `https://xxxx.gradio.live` 链接即可分享。**\n",
    "\n",
    "全程无需手动上传任何文件,代码已内置。\n",
]))

# --- 第 1 格:装依赖 ---
cells.append(code_cell([
    "# 第 1 步:安装依赖(约 1~2 分钟)\n",
    "!pip -q install gradio==4.44.0 mediapipe==0.10.14 opencv-python-headless numpy\n",
]))

# --- 第 2 格:把四个后端模块写到磁盘 ---
write_lines = [
    "# 第 2 步:自动生成后端代码文件(无需手动上传)\n",
    "import os, textwrap\n",
    "\n",
    "FILES = {}\n",
]
# 用 repr 把每个文件内容安全地嵌进去
for fn, content in file_contents.items():
    write_lines.append(f"FILES[{fn!r}] = {content!r}\n")
write_lines += [
    "\n",
    "for name, body in FILES.items():\n",
    "    with open(name, 'w', encoding='utf-8') as f:\n",
    "        f.write(body)\n",
    "print('已生成:', list(FILES.keys()))\n",
]
cells.append(code_cell(write_lines))

# --- 第 3 格:app 主程序(内联,直接启动 Gradio 并生成公开链接) ---
app_lines = [
    "# 第 3 步:启动网页(跑完会打印一条 https://xxxx.gradio.live 公开链接)\n",
    "import gradio as gr\n",
    "from config import TARGET_FPS\n",
    "from frame_sampler import extract_frames\n",
    "from pose_estimator import PoseEstimator\n",
    "from squat_counter import count_squats\n",
    "\n",
    "\n",
    "def analyze(video_path, target_fps):\n",
    "    frames, timestamps, meta = extract_frames(video_path, target_fps)\n",
    "    estimator = PoseEstimator()\n",
    "    keypoints_seq, detected = [], 0\n",
    "    try:\n",
    "        for fr in frames:\n",
    "            kp = estimator.infer(fr)\n",
    "            keypoints_seq.append(kp)\n",
    "            if kp is not None:\n",
    "                detected += 1\n",
    "    finally:\n",
    "        estimator.close()\n",
    "    reps, summary = count_squats(keypoints_seq, timestamps)\n",
    "    detect_rate = round(detected / len(frames), 3) if frames else 0.0\n",
    "    return {\n",
    "        'action': 'squat', 'count': summary['count'],\n",
    "        'standard_count': summary['standard_count'],\n",
    "        'standard_rate': summary['standard_rate'],\n",
    "        'reps': reps, 'detect_rate': detect_rate, 'video_meta': meta,\n",
    "    }\n",
    "\n",
    "\n",
    "def run(video, fps):\n",
    "    if not video:\n",
    "        return '请先上传一段深蹲视频。', None, {}\n",
    "    result = analyze(video, float(fps))\n",
    "    summary_md = (\n",
    "        f\"### 识别结果\\n\"\n",
    "        f\"- **完成次数**:{result['count']} 次\\n\"\n",
    "        f\"- **标准次数**:{result['standard_count']} 次\\n\"\n",
    "        f\"- **标准率**:{round(result['standard_rate'] * 100)}%\\n\"\n",
    "        f\"- **帧检出率**:{round(result['detect_rate'] * 100)}%\\n\"\n",
    "    )\n",
    "    rows = []\n",
    "    for r in result['reps']:\n",
    "        rows.append([r['index'], f\"{r['down_time']} s\",\n",
    "                     f\"{r['min_knee_angle']}\\u00b0\",\n",
    "                     '\\u2713 \\u6807\\u51c6' if r['is_standard'] else '\\u2717 \\u4e0d\\u591f\\u6df1'])\n",
    "    if not rows:\n",
    "        summary_md += '\\n> 未检测到完整深蹲,可尝试调低抽帧率或换一段更清晰、正面的视频。'\n",
    "    return summary_md, rows, result\n",
    "\n",
    "\n",
    "with gr.Blocks(title='深蹲动作识别') as demo:\n",
    "    gr.Markdown('# 🦵 深蹲动作识别 · 真实模型推理\\n上传一段深蹲视频,系统用**姿态估计(MediaPipe)+ 规则计数**输出完成次数、每次标准度和时间戳。')\n",
    "    with gr.Row():\n",
    "        with gr.Column():\n",
    "            video_in = gr.Video(label='上传深蹲视频(建议 10~30 秒,正面拍摄)')\n",
    "            fps_in = gr.Slider(4, 15, value=TARGET_FPS, step=1, label='抽帧率(慢动作 6~8,快动作调高)')\n",
    "            btn = gr.Button('▶ 开始识别', variant='primary')\n",
    "        with gr.Column():\n",
    "            summary_out = gr.Markdown()\n",
    "            table_out = gr.Dataframe(headers=['第几次', '下蹲时间', '最低点膝角', '是否标准'], label='每一次深蹲明细', interactive=False)\n",
    "            json_out = gr.JSON(label='原始结构化结果(可对接评测)')\n",
    "    btn.click(run, inputs=[video_in, fps_in], outputs=[summary_out, table_out, json_out])\n",
    "\n",
    "# share=True 会生成一条公开链接,可直接发给朋友\n",
    "demo.launch(share=True)\n",
]
cells.append(code_cell(app_lines))

nb = {
    "nbformat": 4,
    "nbformat_minor": 0,
    "metadata": {
        "colab": {"provenance": []},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python"},
    },
    "cells": cells,
}

with open("深蹲识别_Colab一键运行.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)

print("OK 已生成 深蹲识别_Colab一键运行.ipynb")
