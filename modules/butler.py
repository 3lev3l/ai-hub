# -*- coding: utf-8 -*-
"""模块①：桌面管家（总控）。
- 认人：人脸识别 -> 切换偏好/打招呼
- 路由：把用户意图分发给 ②速读 / ③策展 / 大模型闲聊
- 推送：异常/重要事件推微信
"""
import json
import urllib.request

from config import SERVERCHAN_KEY, WAKE_WORD
from core.agent import BaseModule
from modules.study import StudyAssistant
from modules.portfolio import PortfolioCurator
from modules.face import FaceRecognizer


class Butler(BaseModule):
    def __init__(self, llm=None, memory=None):
        super().__init__(llm, memory)
        self.study = StudyAssistant(self.llm, self.memory)
        self.portfolio = PortfolioCurator(self.llm, self.memory)
        self.face = FaceRecognizer()
        self.current_user = None
        self.last_face_result = None  # 最近一次检测结果快照，供"状态"复用，避免两次抓帧对不上

    # ---- 推送 ----
    def push(self, title, desp=""):
        print(f"[推送] {title} {desp}")
        if not SERVERCHAN_KEY:
            return
        url = f"https://sctapi.ftqq.com/{SERVERCHAN_KEY}.send"
        req = urllib.request.Request(
            url,
            data=json.dumps({"text": title, "desp": desp}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                print("[推送] 结果：", json.loads(resp.read().decode()).get("message"))
        except Exception as e:
            print(f"[推送] 失败：{e}")

    # ---- 认人 ----
    def who(self, image_path=None):
        name, conf = self.face.recognize(image_path)
        if self.face.mode == "detection":
            if name == "unknown":
                b = self.face.last_brightness
                if b is not None and b < 50:
                    self.last_face_result = "画面太暗，未检测到人"
                    return (f"画面太暗（亮度 {b}，正常需 >60），人脸检测失效。"
                            "请开灯或面向光源、正对摄像头再试。")
                self.last_face_result = "未检测到人"
                return "没检测到人脸，请正对摄像头、让脸露出来再试。"
            self.last_face_result = f"检测到 {conf} 张脸"
            return f"检测到 {conf} 张人脸。（当前是 opencv 检测模式，不识别具体身份）"
        if self.face.mode == "unavailable":
            return "人脸识别不可用：请 pip install face_recognition 或 opencv-python。"
        self.current_user = name if name != "unknown" else None
        if self.current_user:
            greeting = self.memory.get_pref(f"greeting:{name}", f"{name}，欢迎回来！")
            return f"识别为 {name}（置信度 {conf}）。{greeting}"
        return "未识别到已登记用户。"

    # ---- 意图路由 ----
    def handle(self, text):
        """主入口：判断意图并调用对应模块。返回给用户的文本。"""
        text = text.strip()
        if not text:
            return "说点什么吧。"

        # 学习：导入 / 出题 / 复习
        if text.startswith("总结 "):
            return self.study.ingest(text[3:].strip())
        if text.startswith("出题 "):
            topic = text[3:].strip()
            qs = self.study.quiz(topic)
            if not qs:
                return "出题失败，模型可能没返回标准格式。"
            body = "\n".join(f"{q['id']}. {q['q']}" for q in qs)
            self.memory.append("study", "用户", text)
            return f"已出 {len(qs)} 题（答案在题库，复习时用 看答案 <id>）：\n{body}"
        if text in ("复习", "待复习"):
            due = self.study.due()
            if not due:
                return "今天没有待复习的题。"
            return "\n".join(f"[{q['id']}] {q['q']}" for q in due)
        if text.startswith("记住 "):
            parts = text[3:].strip().split(" ", 1)
            if len(parts) == 2:
                qid = int(parts[0]) if parts[0].isdigit() else None
                if qid is not None:
                    ok = parts[1].strip() in ("会", "记得", "1", "yes")
                    self.study.review(qid, ok)
                    return f"已记录第 {qid} 题的掌握情况。"
            return "用法：记住 <题号> 会/忘"
        if text.startswith("看答案 "):
            qid = int(text[4:].strip()) if text[4:].strip().isdigit() else None
            for q in self.study.db["questions"]:
                if q["id"] == qid:
                    return f"答案：{q['a']}"
            return "没找到该题。"

        # 策展：风格化 / 生成网页
        if text.startswith("风格化 "):
            parts = text[4:].strip().split()
            effect = parts[0] if parts else "pseudo_color"
            src = parts[1] if len(parts) > 1 else ""
            if not src:
                return "用法：风格化 <效果> <图片目录>  效果：pseudo_color/color_segment/fourier_lowpass/rgb_split"
            res = self.portfolio.batch_process(src, effect)
            if isinstance(res, str):
                return res
            return f"已处理 {len(res)} 张图片，输出在 data/gallery/processed。"
        if text.startswith("生成作品集"):
            parts = text.split()
            src = parts[1] if len(parts) > 1 else ""
            out = self.portfolio.build_site(src, "数字媒体作品集")
            return f"作品集网页已生成：{out}"

        # 认人 / 系统
        if text in ("我是谁", "认人", "谁在"):
            return self.who()
        if text == "状态":
            ready = self.llm.is_ready()
            online = "在线" if ready else "离线"
            if self.face.mode == "detection":
                # 读最近一次"我是谁"的结果快照，不重复抓帧，避免两次结果对不上
                last = self.last_face_result or "尚未检测（输「我是谁」测一次）"
                return f"模型 {online}；人脸：opencv检测（只检测人数，不认身份）；最近检测：{last}"
            if self.face.mode == "unavailable":
                return f"模型 {online}；人脸：不可用（未装识别库）"
            return f"模型 {online}；用户：{self.current_user or '未识别'}；人脸：人脸识别；已登记：{self.face.users()}"

        # 默认：大模型闲聊（带上记忆和当前用户）
        history = self.memory.history("chat")
        ctx = ""
        if self.current_user:
            ctx = f"（当前用户是 {self.current_user}。）"
        reply = self.llm.chat(
            f"你是用户的桌面管家助手，说话简洁友好。{ctx}", text, history
        )
        self.memory.append("chat", "用户", text)
        self.memory.append("chat", "助手", reply)
        return reply
