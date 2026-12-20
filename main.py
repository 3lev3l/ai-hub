# -*- coding: utf-8 -*-
"""ai-hub 主入口：命令行桌面管家。启动后直接说话，Ctrl+C 退出。"""
import sys

from modules.butler import Butler

HELP = """==================================================
  ai-hub 桌面管家（②速读 + ③策展 + ①管家）
--------------------------------------------------
  普通聊天         直接输入文字，交给本地大模型
  总结 <文件路径>  ② 导入 PDF/TXT/MD 并总结
  出题 <主题>      ② 生成填空题
  复习             ② 列出今天该复习的题
  看答案 <题号>    ② 查看某题答案
  记住 <题号> 会   ② 标记掌握，推进复习计划
  风格化 <效果> <目录>  ③ 批量风格化图片
  生成作品集 <目录>     ③ 生成作品集网页
  我是谁 / 认人    ① 摄像头识别用户
  状态             ① 查看系统与模型状态
  帮助             显示本说明
  quit             退出
=================================================="""


def main():
    print("正在初始化桌面管家（首次识别人脸会加载库，稍候）...")
    butler = Butler()
    print(HELP)

    if not butler.llm.is_ready():
        print("[提示] 未检测到 Ollama。聊天/总结/出题会失败，请先运行 ollama serve 并拉取模型。\n")

    while True:
        try:
            text = input("你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break
        if not text:
            continue
        if text.lower() in ("quit", "exit", "q"):
            print("再见。")
            break
        if text == "帮助":
            print(HELP)
            continue
        try:
            reply = butler.handle(text)
        except FileNotFoundError as e:
            reply = f"[提示] {e}"
        except Exception as e:
            reply = f"[出错] {type(e).__name__}: {e}"
        print("管家>", reply, "\n")


if __name__ == "__main__":
    main()
