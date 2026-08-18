# 作品集 · Portfolio

面向 **内容理解 / AI 产品经理** 方向的个人作品集。收录了从 0 到 1 独立完成的产品原型,涵盖**需求定义(PRD)→ 前端实现 → 后端集成 → 部署上线**的完整链路。

---

## 📦 项目一览

| 项目 | 一句话简介 | 关键词 | 在线体验 |
|---|---|---|---|
| [**FitTrack · 健身打卡**](./fittrack) | 本地优先的健身打卡 Web App,含云同步与 AI 教练 | local-first、Supabase、RLS、Edge Function、LLM 集成 | [Live Demo](https://fitness-zhangting.netlify.app) |
| [**深蹲动作识别 Demo**](./action-recognition-demo) | 上传视频跑真实推理:姿态估计 + 规则计数,输出次数/标准度/时间戳 | 内容理解、姿态估计(MediaPipe)、动作计数、结构化输出 | 命令行 `python analyze.py` / 网页版 Gradio |

## 🧭 怎么看这个作品集

- **FitTrack** 体现**工程落地与架构能力**:单文件前端、BaaS 云端、行级安全、零密钥的 LLM 后端代理、静态托管部署
- **深蹲动作识别 Demo** 体现**内容理解的技术判断**:用姿态估计 + 自研规则计数跑真实推理,并说清「为什么用专用视觉模型而不是大模型」——精确计数、可解释、本地隐私、零推理成本

每个子目录内都有独立的 `README.md`,进去看更详细的说明与架构。

## 📌 说明

均为个人学习 / 作品集用途。所有涉及的密钥仅使用可公开的 anon key(配合 RLS),**service_role / 第三方 API 密钥均不入库、不落前端**。
