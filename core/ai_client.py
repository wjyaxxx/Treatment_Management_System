from __future__ import annotations

import json
import os
from urllib import request


DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")


def enabled() -> bool:
    return bool(DEEPSEEK_API_KEY)


def _chat(messages, temperature=0.2, max_tokens=420):
    if not enabled():
        return None
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    req = request.Request(
        DEEPSEEK_BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=18) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        return f"AI服务暂不可用，已使用本地规则兜底。原因：{type(exc).__name__}"


def enrich_recommendations(patient_profile, recommendations):
    compact = [
        {
            "doctor": r["doctor_name"],
            "slot": r["slot_label"],
            "department": r["department"],
            "wait": r["estimated_wait"],
            "remaining": r["remaining"],
            "reason": r["recommend_reason"],
            "score": r["score"],
        }
        for r in recommendations[:3]
    ]
    content = _chat(
        [
            {
                "role": "system",
                "content": "你是智慧医院门诊排班系统的AI助手。请用简洁、专业、面向患者的中文解释推荐结果，不要编造不存在的数据。",
            },
            {
                "role": "user",
                "content": "患者画像："
                + json.dumps(patient_profile, ensure_ascii=False)
                + "\n推荐结果："
                + json.dumps(compact, ensure_ascii=False)
                + "\n请输出三条以内建议，强调候诊时间、错峰、医生匹配和患者体验。",
            },
        ],
        temperature=0.25,
        max_tokens=360,
    )
    return content or "AI未启用：当前推荐由本地规则模型生成，主要依据为等待时间、号源余量、医生负载和时段拥挤程度。"


def management_advice(dashboard):
    content = _chat(
        [
            {
                "role": "system",
                "content": "你是医院门诊运营管理助手。请根据指标给出可执行、管理化的排班和诊室调度建议。",
            },
            {
                "role": "user",
                "content": "门诊驾驶舱指标："
                + json.dumps(dashboard, ensure_ascii=False)
                + "\n请给出3条以内管理建议，围绕患者等待、高峰分流、诊室利用率和医生负载。",
            },
        ],
        temperature=0.2,
        max_tokens=420,
    )
    if not content:
        return []
    if content.startswith("AI服务暂不可用"):
        return [content]
    return [line.strip(" -•\t") for line in content.splitlines() if line.strip()][:4]

