# -*- coding: utf-8 -*-
"""全局配置：模型、路径、推送、各模块参数。改这里即可。"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---- 本地大模型（Ollama）----
OLLAMA_HOST = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen2.5:7b-instruct"

# ---- 数据路径 ----
DATA_DIR = os.path.join(BASE_DIR, "data")
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")
STUDY_DB = os.path.join(DATA_DIR, "study.json")        # ② 速读：题库 + 复习计划
FACE_DB = os.path.join(DATA_DIR, "faces")              # ① 管家：人脸库
GALLERY_OUT = os.path.join(DATA_DIR, "gallery")        # ③ 策展：输出网页

# ---- ② 速读助手 ----
REVIEW_INTERVALS = [1, 2, 4, 7, 15, 30]   # 艾宾浩斯复习间隔（天）
QUIZ_COUNT = 5                             # 每次默认出题数

# ---- ③ 作品集策展 ----
EXPECTED_TOPICS = ["故宫", "长城", "天坛", "苏州园林"]
THUMB_SIZE = (480, 270)                    # 缩略图尺寸

# ---- ① 桌面管家 ----
SERVERCHAN_KEY = ""                        # Server 酱 SendKey，填了才推微信
WAKE_WORD = "小熊"                         # 唤醒词（预留）
