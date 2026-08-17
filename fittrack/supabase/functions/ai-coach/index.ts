// supabase/functions/ai-coach/index.ts
// Supabase Edge Function：AI 教练。前端调用它，它再去请求 DeepSeek。
// DeepSeek 密钥存在函数环境变量 DEEPSEEK_API_KEY 中，永远不会暴露到前端。

import { serve } from "https://deno.land/std@0.224.0/http/server.ts";

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

serve(async (req) => {
  // 处理浏览器预检请求
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: CORS });
  }

  try {
    // 登录校验：只放行已登录用户（role === "authenticated"）。
    // anon/publishable key 本身也是合法 JWT，但它的 role 是 "anon"，会被这里拦掉。
    const authHeader = req.headers.get("Authorization") || "";
    const token = authHeader.replace("Bearer ", "").trim();
    try {
      const payload = JSON.parse(atob(token.split(".")[1]));
      if (payload.role !== "authenticated") {
        return json({ error: "请先登录后再使用 AI 教练" }, 401);
      }
    } catch {
      return json({ error: "无效的身份凭证，请重新登录" }, 401);
    }

    const { question, profile, recent } = await req.json();

    if (!question || typeof question !== "string") {
      return json({ error: "缺少 question" }, 400);
    }

    const apiKey = Deno.env.get("DEEPSEEK_API_KEY");
    if (!apiKey) {
      return json({ error: "服务端未配置 DEEPSEEK_API_KEY" }, 500);
    }

    const trainingText = Array.isArray(recent) && recent.length
      ? recent.join("\n")
      : "（暂无训练记录）";

    const systemPrompt =
      "你是一名专业、亲切的健身教练。基于用户的个人资料和最近训练记录，" +
      "给出具体、可执行、安全的建议。涉及卡路里时给出估算范围并说明这是估算。" +
      "回答用中文，简洁有条理，避免空话。";

    const userPrompt =
      `【个人资料】${profile || "未知"}\n` +
      `【最近训练记录】\n${trainingText}\n\n` +
      `【我的问题】${question}`;

    // 调用 DeepSeek（接口与 OpenAI 兼容）
    const resp = await fetch("https://api.deepseek.com/chat/completions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${apiKey}`,
      },
      body: JSON.stringify({
        model: "deepseek-chat",
        messages: [
          { role: "system", content: systemPrompt },
          { role: "user", content: userPrompt },
        ],
        temperature: 0.7,
        max_tokens: 800,
      }),
    });

    if (!resp.ok) {
      const t = await resp.text();
      return json({ error: "DeepSeek 调用失败: " + t }, 502);
    }

    const result = await resp.json();
    const answer = result?.choices?.[0]?.message?.content?.trim() || "";

    return json({ answer });
  } catch (e) {
    return json({ error: String(e?.message || e) }, 500);
  }
});

function json(obj: unknown, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { ...CORS, "Content-Type": "application/json" },
  });
}
