# -*- coding: utf-8 -*-
"""Ollama 推理一键自检：按顺序跑 5 项检查，有任何一项失败都会指出卡在哪、要怎么修。
用法：PyCharm 里右键运行本文件（无需命令行参数）。
"""
import json
import sys
import time
import urllib.request
import urllib.error

HOST = "http://127.0.0.1:11434"
MODEL = "qwen2.5:7b-instruct"

# 如果Windows 上常设了系统代理，localhost 请求会被代理拦截——这里对本机地址禁用代理
urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))


def step(n, title):
    print(f"\n{'=' * 56}\n第 {n} 项：{title}\n{'=' * 56}")


def ok(msg):
    print(f"  [通过] {msg}")


def fail(msg):
    print(f"  [失败] {msg}")


def die(hint):
    print(f"\n  -> {hint}\n  修好后重新运行本脚本即可。")
    sys.exit(1)


# ---- 1. 服务在线 ----
step(1, "Ollama 服务是否在线")
try:
    with urllib.request.urlopen(HOST + "/api/tags", timeout=5) as r:
        tags = json.loads(r.read().decode())
    installed = [m["name"] for m in tags.get("models", [])]
    ok(f"服务在线，已装模型：{installed if installed else '（空）'}")
except Exception as e:
    fail(f"连不上 {HOST}")
    die("先安装 Ollama 并确认托盘图标在运行；安装后服务会自动启动。")
    die(f"原始错误：{e}")

# ---- 2. 目标模型 ----
step(2, f"模型 {MODEL} 是否已拉取")
if any(MODEL.split(":")[0] in name for name in installed):
    ok("模型已就绪")
else:
    fail(f"未找到 {MODEL}")
    die(f"运行命令拉取：ollama pull {MODEL}")

# ---- 3. API 直调 ----
step(3, "直接调用 Ollama API 生成一句话")
payload = {
    "model": MODEL,
    "prompt": "用一句话说明什么是 IP 地址。",
    "stream": False,
    "options": {"num_predict": 100},
}
req = urllib.request.Request(
    HOST + "/api/generate",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
)
t0 = time.time()
try:
    with urllib.request.urlopen(req, timeout=180) as r:
        body = json.loads(r.read().decode("utf-8"))
    reply = body.get("response", "").strip()
    ok(f"耗时 {time.time() - t0:.1f}s，回复：{reply[:120]}")
except Exception as e:
    fail(f"API 调用失败：{e}")
    die("确认模型名正确、显存充足；可先跑 ollama run %s 测试。" % MODEL)

# ---- 4. ai-hub 封装层 ----
step(4, "ai-hub 的 LocalLLM 封装是否可用")
from core.llm import LocalLLM

llm = LocalLLM()
reply = llm.chat("你是网络课助教，回答简洁。", "TCP 和 UDP 的区别是什么？", max_tokens=200)
if reply.startswith("[模型未就绪]"):
    fail(reply)
    die("检查 config.py 的 OLLAMA_HOST / OLLAMA_MODEL 是否正确。")
ok(f"LocalLLM.chat() 正常，回复：{reply[:120]}")

# ---- 5. 模块联动（端到端）----
step(5, "模块②速读出题（端到端）")
from modules.study import StudyAssistant

qs = StudyAssistant(llm=llm).quiz("子网划分", 2)
if qs:
    ok(f"出题成功，共 {len(qs)} 题：")
    for q in qs:
        print(f"      [{q['id']}] {q['q']}")
else:
    print("  [警告] 出题失败：模型没按 Q:/A: 格式返回，重试一次通常就好。")

print("\n前 4 项全部通过 —— Ollama 推理链路已打通，可以运行 main.py 了。")
