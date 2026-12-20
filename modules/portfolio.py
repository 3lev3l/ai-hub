# -*- coding: utf-8 -*-
"""模块③：作品集智能策展。
- classify(filename)：按关键词给图打标签（故宫/长城/天坛/苏州园林）
- batch_process(dir, effect)：批量风格化，输出到 data/gallery/processed
- build_site(dir, title)：生成静态作品集网页（含缩略图、标签、滤镜）
"""
import os
import html
import base64
from collections import defaultdict

from config import GALLERY_OUT, EXPECTED_TOPICS, THUMB_SIZE
from core.agent import BaseModule
from modules import vision

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


class PortfolioCurator(BaseModule):
    def classify(self, filename):
        """按文件名关键词归类；命中多个取第一个，未命中归 '其他'。"""
        name = os.path.basename(filename)
        for topic in EXPECTED_TOPICS:
            if topic in name:
                return topic
        return "其他"

    def batch_process(self, src_dir, effect="pseudo_color", **kwargs):
        """批量对目录里的图片施加效果。返回 (原图路径, 输出路径) 列表。"""
        if effect not in vision.EFFECTS:
            return f"[未知效果] 可选：{', '.join(vision.EFFECTS)}"
        if not os.path.isdir(src_dir):
            return (
                f"[提示] 找不到图片目录「{src_dir}」。\n"
                "请粘贴真实存在的目录路径（Shift+右键文件夹 → 复制文件地址）。\n"
                "想先试功能，可用项目自带样例目录：风格化 pseudo_color "
                "C:\\Users\\Administrator\\WorkBuddy\\2026-12-19-17-38-44\\ai-hub\\data\\sample_photos"
            )
        imgs = [f for f in os.listdir(src_dir) if f.lower().endswith(IMG_EXT)]
        if not imgs:
            return f"[提示] 目录「{src_dir}」里没有图片（支持 png/jpg/jpeg/bmp/webp）。"
        out_root = os.path.join(GALLERY_OUT, "processed")
        os.makedirs(out_root, exist_ok=True)

        results = []
        for fname in os.listdir(src_dir):
            if not fname.lower().endswith(IMG_EXT):
                continue
            src = os.path.join(src_dir, fname)
            topic_dir = os.path.join(out_root, self.classify(fname))
            os.makedirs(topic_dir, exist_ok=True)
            try:
                if effect == "rgb_split":
                    outs = vision.rgb_split(src, topic_dir)
                    results.append((src, outs[0]))
                else:
                    out = os.path.join(topic_dir, fname)
                    vision.EFFECTS[effect](src, out, **kwargs)
                    results.append((src, out))
            except ImportError:
                return "[需要依赖] 请先 pip install opencv-python numpy"
            except Exception as e:
                results.append((src, f"[失败] {e}"))
        return results

    def build_site(self, src_dir, title="数字媒体作品集"):
        """生成一个自包含 HTML 作品集（图片转 base64，无需服务器）。"""
        if not os.path.isdir(src_dir):
            return (
                f"[提示] 找不到图片目录「{src_dir}」。\n"
                "请粘贴真实存在的目录路径（Shift+右键文件夹 → 复制文件地址）。\n"
                "想先试功能，可用项目自带样例目录：生成作品集 "
                "C:\\Users\\Administrator\\WorkBuddy\\2026-12-19-17-38-44\\ai-hub\\data\\sample_photos"
            )
        os.makedirs(GALLERY_OUT, exist_ok=True)
        groups = defaultdict(list)
        for fname in sorted(os.listdir(src_dir)):
            if fname.lower().endswith(IMG_EXT):
                groups[self.classify(fname)].append(os.path.join(src_dir, fname))
        if not groups:
            return f"[提示] 目录「{src_dir}」里没有图片（支持 png/jpg/jpeg/bmp/webp）。"

        try:
            import cv2
        except ImportError:
            return "[需要依赖] 生成作品集需要缩略图，请先 pip install opencv-python numpy"

        def thumb_b64(path):
            img = cv2.imread(path)
            if img is None:
                return ""
            h, w = THUMB_SIZE[1], THUMB_SIZE[0]
            img = cv2.resize(img, (w, h))
            ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if not ok:
                return ""
            return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()

        sections = []
        for topic in EXPECTED_TOPICS + ["其他"]:
            items = groups.get(topic, [])
            if not items:
                continue
            cards = "".join(
                f'<figure><img src="{thumb_b64(p)}" alt="{html.escape(os.path.basename(p))}"/>'
                f'<figcaption>{html.escape(os.path.basename(p))}</figcaption></figure>'
                for p in items
            )
            sections.append(f'<section><h2>{html.escape(topic)}</h2><div class="grid">{cards}</div></section>')

        page = self._template(title, sections, len(groups))
        out = os.path.join(GALLERY_OUT, "index.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        return out

    @staticmethod
    def _template(title, sections, total):
        return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:"PingFang SC","Microsoft YaHei",sans-serif;background:#0f1115;color:#eee}}
header{{padding:48px 24px;text-align:center}}
header h1{{margin:0 0 8px;font-size:32px;font-weight:500}}
header p{{color:#9aa0aa;font-size:14px}}
section{{max-width:1100px;margin:0 auto;padding:24px}}
h2{{font-size:18px;font-weight:500;border-left:3px solid #6c8cff;padding-left:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}}
figure{{margin:0;background:#1a1d24;border-radius:10px;overflow:hidden}}
figure img{{width:100%;height:150px;object-fit:cover;display:block}}
figcaption{{padding:10px;font-size:12px;color:#9aa0aa}}
footer{{text-align:center;color:#666;padding:32px;font-size:12px}}
</style></head><body>
<header><h1>{html.escape(title)}</h1><p>共 {total} 个主题 · 自动生成</p></header>
{''.join(sections)}
<footer>由 ai-hub 模块③ 策展生成</footer>
</body></html>"""
