# -*- coding: utf-8 -*-
"""模块②：速读助手。
- ingest(file)：抽取文本 -> 大模型总结 -> 存入题库/笔记
- quiz(topic)：出题（填空题，含答案）
- due()：按艾宾浩斯曲线返回今天该复习的题
- review(qid, remembered)：反馈记忆结果，推进复习阶段
"""
import json
import os
from datetime import date, timedelta

from config import STUDY_DB, REVIEW_INTERVALS, QUIZ_COUNT
from core.agent import BaseModule
from modules.extract import extract_text, chunk


class StudyAssistant(BaseModule):
    def __init__(self, llm=None, memory=None):
        super().__init__(llm, memory)
        self.db = self._load_db()

    # ---- 持久化 ----
    def _load_db(self):
        if os.path.exists(STUDY_DB):
            try:
                with open(STUDY_DB, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"notes": [], "questions": [], "next_id": 1}

    def _save_db(self):
        os.makedirs(os.path.dirname(STUDY_DB), exist_ok=True)
        with open(STUDY_DB, "w", encoding="utf-8") as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)

    # ---- ②-1 导入并总结 ----
    def ingest(self, path, title=None):
        raw = extract_text(path)
        if raw.startswith("["):
            return raw
        title = title or os.path.splitext(os.path.basename(path))[0]
        parts = chunk(raw, 3000)[:8]  # 最多 8 块，够一节课/一章
        summaries = []
        for i, part in enumerate(parts, 1):
            prompt = (
                "你是学习助手。请把下面的材料压缩成中文要点，保留关键概念、公式和结论，"
                "用编号列表输出，不超过 300 字。\n\n材料：\n" + part
            )
            summaries.append(self.llm.chat("简洁准确，不要编造。", prompt, max_tokens=500))
        summary = "\n".join(summaries)
        self.db["notes"].append({"title": title, "source": path, "summary": summary})
        self._save_db()
        self.memory.add_fact(f"学习资料：{title}")
        return f"《{title}》已导入（{len(parts)} 块），总结：\n{summary}"

    # ---- ②-2 出题 ----
    def quiz(self, topic, count=QUIZ_COUNT):
        prompt = (
            f"围绕主题「{topic}」出 {count} 道中文填空题，用于自测。\n"
            "严格按如下格式，每题一段，不要多余文字：\n"
            "Q: 题目（用____表示空）\nA: 答案"
        )
        text = self.llm.chat("你是出题老师，题目要覆盖核心知识点。", prompt, max_tokens=800)
        blocks = self._parse_quiz(text)
        saved = []
        for q, a in blocks[:count]:
            qid = self.db["next_id"]
            self.db["next_id"] += 1
            item = {
                "id": qid, "topic": topic, "q": q, "a": a,
                "stage": 0, "due": date.today().isoformat(),
            }
            self.db["questions"].append(item)
            saved.append(item)
        self._save_db()
        return saved

    @staticmethod
    def _parse_quiz(text):
        result = []
        q = None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("Q:"):
                q = line[2:].strip()
            elif line.startswith("A:") and q:
                result.append((q, line[2:].strip()))
                q = None
        return result

    # ---- ②-3 复习提醒 ----
    def due(self):
        today = date.today().isoformat()
        return [q for q in self.db["questions"] if q["due"] <= today]

    def review(self, qid, remembered):
        """remembered=True 推进到下一阶段；False 退回第 0 阶段，明天重来。"""
        for q in self.db["questions"]:
            if q["id"] == qid:
                if remembered:
                    q["stage"] = min(q["stage"] + 1, len(REVIEW_INTERVALS) - 1)
                else:
                    q["stage"] = 0
                days = REVIEW_INTERVALS[q["stage"]]
                q["due"] = (date.today() + timedelta(days=days)).isoformat()
                self._save_db()
                return q
        return None
