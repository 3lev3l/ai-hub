# -*- coding: utf-8 -*-
"""文本提取：支持 pdf / txt / md，可选 pypdf。失败给出明确提示。"""
import os


def extract_text(path):
    """从文件抽取纯文本。支持 .pdf/.txt/.md。"""
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"找不到文件「{path}」。\n"
            "请粘贴真实存在的文件路径，支持 .md / .txt / .pdf。\n"
            "取路径方法：文件资源管理器里 Shift+右键文件 → 复制文件地址 → 粘贴到「总结 」后面。\n"
            "想先试功能，可用项目自带样例：总结 C:\\Users\\Administrator\\WorkBuddy\\2026-12-19-17-38-44\\ai-hub\\示例笔记_计网.md"
        )
    ext = os.path.splitext(path)[1].lower()
    if ext in (".txt", ".md"):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            return (
                "[需要 pypdf] 请先 pip install pypdf 再解析 PDF。\n"
                "临时方案：把 PDF 另存为 .txt 后重试。"
            )
        reader = PdfReader(path)
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    return "[不支持的格式] 目前支持 .pdf / .txt / .md。"


def chunk(text, size=3000):
    """按字数切块，避免超出模型上下文。"""
    return [text[i:i + size] for i in range(0, len(text), size)] if text else []
