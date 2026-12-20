# ai-hub · 微型个人 AI 系统

三个模块，串成一条线：**②速读助手** 和 **③作品集策展** 是两只手，
**①桌面管家** 是大脑，统一听你说话、认人、分发任务。全部本地运行，大模型用 Ollama。

## 能力一览

| 模块 | 能做什么 | 复用你的已有基础 |
|---|---|---|
| ② 速读助手 | 导入 PDF/笔记→总结、出题、按艾宾浩斯曲线提醒复习 | 计网等课程考试复习 |
| ③ 作品集策展 | 批量风格化图片、按主题归类、生成作品集网页 | RGB分离/伪彩色/颜色分割/傅里叶实验 + 古建筑主题 |
| ① 桌面管家 | 摄像头认人、统一意图路由、异常情绪/事件推微信 | 总控大脑，串起②③ |

## 运行（PyCharm）

1. 装 Ollama 并拉模型：`ollama pull qwen2.5:7b-instruct`
2. 最小依赖：`pip install websockets`（聊天/总结只需这个；Ollama 用 urllib 调用）
3. 按需装增强依赖：
   ```
   pip install pypdf                          # ② 解析 PDF
   pip install opencv-python numpy            # ③ 图像处理 + ① 摄像头
   pip install face_recognition               # ① 人脸识别（Windows 先装 dlib 轮子）
   ```
4. 把 `ai-hub` 设为 PyCharm 项目根目录，运行 `main.py`。
5. 按提示输入命令，输入 `帮助` 看全部指令，`quit` 退出。

> 没装可选库也能跑：聊天走大模型；人脸识别降级为 unknown；图像处理会给安装提示。

## 典型流程

```
你> 总结 D:\课程\计算机网络.pdf      # ② 导入并总结
你> 出题 子网划分                     # ② 生成 5 道填空题
你> 复习                             # ② 今天该复习的题
你> 风格化 pseudo_color D:\照片\故宫  # ③ 批量伪彩色处理
你> 生成作品集 D:\照片                # ③ 产出 data/gallery/index.html
你> 我是谁                           # ① 摄像头认人
你> 明天考试提醒我                    # ① 闲聊+记忆（填 SendKey 后可推微信）
```

## 目录结构

```
ai-hub/
├── config.py          # 所有配置集中在这里
├── main.py            # 命令行入口
├── core/
│   ├── llm.py         # Ollama 本地大模型封装
│   ├── memory.py      # 偏好/对话/长期事实记忆
│   └── agent.py       # 模块基类
├── modules/
│   ├── extract.py     # 文本提取
│   ├── study.py       # ② 速读助手
│   ├── vision.py      # ③ 图像处理实验
│   ├── portfolio.py   # ③ 策展 + 生成网页
│   ├── face.py        # ① 人脸识别
│   └── butler.py      # ① 桌面管家（总控+路由）
└── data/              # 运行时生成：题库、人脸库、作品集网页
```

## 说明

- 所有 Python 文件已通过语法校验。但 Ollama 推理、摄像头、图像处理属于**真实环境功能**，
  我这里没装相关依赖，未实测；按上面步骤跑一遍，报错发我。
- 想扩展：加新模块就继承 `core.agent.BaseModule`，在 `butler.handle()` 里加一个意图分支即可。
