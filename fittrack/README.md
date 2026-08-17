# FitTrack · 健身打卡

一款 **本地优先(local-first)的健身打卡 Web App** —— 打开即用、离线可记录、可选云端同步跨设备,并内置 **AI 训练教练**。核心是单文件 SPA(`index.html`),无需构建、无需服务器即可运行。

> 🔗 在线体验(Live Demo):https://fitness-zhangting.netlify.app

---

## ✨ 功能

- **训练记录**:记录动作、组数、重量、次数,支持编辑与删除
- **卡路里估算**:基于 MET 模型,结合体重换算消耗
- **身体数据**:体重曲线、身高体重设置、个人资料页
- **本地优先**:所有数据默认存浏览器 `localStorage`,断网也能用
- **云同步(可选)**:接入 Supabase,登录后跨设备同步,数据按账号隔离
- **AI 训练教练**:结合训练记录 + 个人资料,生成个性化训练/饮食建议(密钥在服务端,不暴露前端)
- **邀请码验证**:注册默认走邀请码(不跳外网),也可切换为邮箱验证
- **邮箱防错**:注册时二次确认 + 常见域名拼写纠错

## 🛠 技术栈

| 层 | 选型 |
|---|---|
| 前端 | 原生 HTML / CSS / JavaScript(零依赖,单文件 SPA) |
| 存储 | 浏览器 `localStorage`(本地优先) |
| 云端 | [Supabase](https://supabase.com)(Auth + Postgres + RLS 行级安全) |
| AI | Supabase Edge Function(Deno)代理调用 DeepSeek,密钥仅存服务端 |
| 部署 | 静态托管(Netlify / GitHub Pages / Vercel 均可) |

## 🏗 架构要点

- **本地优先(Local-first)**:核心功能不依赖网络,云同步是增量能力
- **行级安全(RLS)**:每个用户只能读写 `auth.uid() = user_id` 的数据,即便 anon key 公开也无法越权
- **半后端邀请码**:邀请码存在 Supabase `invite_codes` 表,前端只读校验,不硬编码在源码里
- **零密钥前端的 AI 调用**:浏览器 → Supabase Edge Function(持有 `DEEPSEEK_API_KEY`)→ DeepSeek。前端从不接触第三方密钥,且函数内校验 JWT `role === "authenticated"`,未登录无法调用

```
浏览器(前端,只有公开 anon key)
   │  sb.functions.invoke('ai-coach')  ← 携带登录用户 JWT
   ▼
Supabase Edge Function: ai-coach
   │  校验 role === "authenticated"
   │  用服务端环境变量 DEEPSEEK_API_KEY
   ▼
DeepSeek API(密钥全程不落前端)
```

## 🚀 本地运行

因为是单文件应用,直接用浏览器打开 `index.html` 即可使用本地(离线)功能。

> ⚠️ **云同步 / AI 教练** 需要通过 **https 链接**访问(如 Netlify 部署地址)。用 `file://` 直接打开本地文件会被浏览器 CORS 拦截,无法连接 Supabase。

## ☁️ 启用云同步(可选)

1. 在 [Supabase](https://supabase.com) 建项目
2. 创建数据表并开启 RLS
3. 把项目 URL 和 **anon / publishable key** 填入应用「高级配置」(anon key 是公钥,配合 RLS 可安全公开)

## 🤖 启用 AI 教练(可选)

1. 部署 Edge Function:源码见 [`supabase/functions/ai-coach/index.ts`](supabase/functions/ai-coach/index.ts)
2. 在 Supabase 的 Edge Function Secrets 里配置 `DEEPSEEK_API_KEY`(你的 DeepSeek 密钥)
3. 登录后即可在「训练指导 → AI 教练」中使用

## 📁 目录结构

```
fittrack/
├── index.html                          # 应用入口(单文件 SPA)
├── README.md
├── .gitignore
├── docs/
│   └── prd.html                        # 产品需求文档(PRD)
└── supabase/
    └── functions/
        └── ai-coach/
            └── index.ts                # AI 教练 Edge Function(代理 DeepSeek)
```

## 📌 安全说明

本项目为个人作品集 / 学习用途。

- 云同步使用的 **anon / publishable key** 为公开密钥,已配合 RLS 保护数据,可安全放入前端
- **service_role / secret key、DeepSeek 密钥严禁提交到仓库或写进前端**——DeepSeek 密钥只存在 Supabase Edge Function 的环境变量里
