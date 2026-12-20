# Ollama 推理实测流程（RTX 5060 8GB 定制版）

本文档只解决一件事：把 ai-hub 的本地大模型推理跑通。按顺序做，每步都有验证命令。

## 你的环境实测结果

| 项目 | 状态 |
|---|---|
| 显卡 | NVIDIA GeForce RTX 5060，8GB 显存 —— 跑 7b 量化模型够用 |
| Python | 3.13.14 |
| Ollama | 未安装（需装） |
| 服务 11434 端口 | 未运行（装完会自动起） |

> 7b 的 q4 量化模型约 4.7GB，8GB 显存装得下，还有余量给上下文。不用降级到 3b。

---

## 第 1 步：安装 Ollama（一次性）

方式 A —— 官网安装包：
1. 打开 https://ollama.com/download ，下载 Windows 版 `OllamaSetup.exe`，双击安装。
2. 装完后台自动运行，任务栏右下角托盘会出现羊驼图标。

方式 B —— 国内镜像手动下载（浏览器地址栏打开，速度更快，实测可用）：
```
https://cnb.cool/hex/ollama/-/releases/latest/download/OllamaSetup.exe
```

方式 C —— winget 命令行（国内常因 GitHub 超时失败，不推荐）：
```
winget install Ollama.Ollama
```

验证安装成功（新开一个终端）：
```
ollama --version
```
能打印版本号即可。

## 第 2 步：拉取模型（一次性，约 4.7GB）

> 若拉模型很慢，建 `%USERPROFILE%\.ollama\config.json` 写入：
> ```json
> {"registry": {"mirrors": {"registry.ollama.ai": "https://ollama.modelscope.cn"}}}
> ```
> 改完重启 Ollama（托盘右键 Quit 再打开）。

```
ollama pull qwen2.5:7b-instruct
```

验证：
```
ollama list
```
输出里应能看到 `qwen2.5:7b-instruct`。

## 第 3 步：确认模型用上独显

先跑一句对话触发加载：
```
ollama run qwen2.5:7b-instruct "用一句话说明什么是 IP 地址"
```
能返回中文说明就说明推理本身没问题。输入 `/bye` 退出交互。

在另一个终端看模型是否被放进显存：
```
ollama ps
```
看到模型名、大小、处理器显示 GPU 即为正常。

## 第 4 步：跑一键自检脚本（关键）

在 PyCharm 里把 `ai-hub` 设为项目根目录，右键运行 `selfcheck_ollama.py`。
脚本依次检查 5 项，任何一项失败都会明确告诉你卡在哪：

| 检查项 | 通过标志 | 失败时怎么修 |
|---|---|---|
| 1. 服务在线 | 打印已装模型列表 | 确认 Ollama 托盘图标在运行 |
| 2. 模型已拉取 | 模型已就绪 | 执行 `ollama pull qwen2.5:7b-instruct` |
| 3. API 直调 | 打印一句中文回复+耗时 | 检查模型名、显存是否够 |
| 4. ai-hub 封装 | `LocalLLM.chat()` 正常 | 检查 `config.py` 的 HOST/MODEL |
| 5. 模块联动 | 出题成功 | 多半是模型没按格式返回，重试即可 |

前 4 项全绿，说明推理链路打通。

## 第 5 步：端到端联调主程序

运行 `main.py`，试这几条命令：

```
你> 状态                          # 应显示"模型 在线"
你> TCP 和 UDP 的区别是什么         # 大模型闲聊
你> 出题 子网划分                   # ② 速读出题（模型联动）
```

能正常回复即整条链路（管家 → 大脑 → Ollama）全部跑通。

---

## 常见问题

| 现象 | 原因 | 解决 |
|---|---|---|
| 自检第 1 项连不上 127.0.0.1:11434 | Ollama 没启动 / 系统代理拦截 localhost | 确认托盘图标；脚本已自动绕过本机代理，若仍失败检查防火墙 |
| 下载模型很慢或中断 | 网络波动 | Ollama 支持断点续传，重跑 `ollama pull` 即可 |
| 显存不足 / 推理很慢 | 上下文太长或显存被占 | 关掉占显存的程序；仍不够把 `config.py` 的 `OLLAMA_MODEL` 改成 `qwen2.5:3b-instruct` 并重新 pull |
| 回复以 `[模型未就绪]` 开头 | 服务没起或模型名错 | 对照 `ollama list` 的名字检查 `config.py` |
| 出题返回"出题失败" | 模型没严格按 `Q:/A:` 格式输出 | 重试一次；偶尔格式飘属正常 |

## 加速与调参（可选）

- 想让回答更稳：把 `core/llm.py` 里 `temperature` 从 0.8 调到 0.3。
- 想让回答更长：调大 `max_tokens`。
- 想确认 GPU 加速生效：`ollama ps` 看处理器类型；8GB 显存跑 7b-q4 通常全部在 GPU。
- 首次加载模型到显存会慢几秒，之后同模型常驻，推理会明显变快。

## 依赖说明

Ollama 推理只需要 `config.py` + `core/llm.py`，用 Python 标准库 `urllib` 调用，
**不需要额外 pip 包**。之前的 `requirements.txt` 里 websockets 是给游戏项目用的，
ai-hub 跑通推理这一步可以先不装。
