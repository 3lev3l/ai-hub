# -*- coding: utf-8 -*-
"""人脸识别：注册用户、认人。基于 face_recognition（dlib），未装则降级为 unknown。
不依赖深度学习模型下载，纯本地，认人速度够用。
"""
import os
import pickle

from config import FACE_DB


class FaceRecognizer:
    def __init__(self):
        self.db_path = FACE_DB
        self.enc_path = os.path.join(FACE_DB, "encodings.pkl")
        os.makedirs(FACE_DB, exist_ok=True)
        self._lib = self._try_import()
        self._cv2, self._cascade = self._try_cv2()
        self.last_brightness = None  # 最近一次抓帧的平均亮度，用于诊断
        if self._lib is not None:
            self.mode = "recognition"
        elif self._cascade is not None:
            self.mode = "detection"
            print("[face] 已切换到 opencv 人脸检测模式（检测有人/几人，不识别身份）")
        else:
            self.mode = "unavailable"

    @staticmethod
    def _try_import():
        try:
            import face_recognition
            return face_recognition
        except Exception:
            return None

    @staticmethod
    def _try_cv2():
        """opencv 自带 Haar 级联分类器，用于降级的人脸检测。"""
        try:
            import cv2
            path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
            if not os.path.exists(path):
                return None, None
            cascade = cv2.CascadeClassifier(path)
            if cascade.empty():
                return None, None
            return cv2, cascade
        except Exception:
            return None, None

    def register(self, name, image_path):
        """把一张人脸照片登记为 name。返回是否成功。"""
        if self._lib is None:
            return "[需要依赖] pip install face_recognition（Windows 建议先装 dlib 轮子）"
        image = self._lib.load_image_file(image_path)
        encs = self._lib.face_encodings(image)
        if not encs:
            return "没检测到人脸，请换一张正面清晰的照片。"
        data = self._load()
        data.setdefault(name, []).extend(encs)
        with open(self.enc_path, "wb") as f:
            pickle.dump(data, f)
        return f"已登记 {name}，累计 {len(data[name])} 张样本。"

    def _load(self):
        if os.path.exists(self.enc_path):
            with open(self.enc_path, "rb") as f:
                return pickle.load(f)
        return {}

    def recognize(self, image_path=None):
        """认人/检测。image_path 为空则用摄像头抓一帧。返回 (name, confidence)。"""
        if self.mode == "detection":
            return self._detect_faces(image_path)
        if self._lib is None:
            return "unknown", 0.0
        data = self._load()
        if not data:
            return "unknown", 0.0

        if image_path:
            image = self._lib.load_image_file(image_path)
        else:
            import cv2
            cap = cv2.VideoCapture(0)
            ok, frame = cap.read()
            cap.release()
            if not ok:
                return "unknown", 0.0
            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        encs = self._lib.face_encodings(image)
        if not encs:
            return "unknown", 0.0

        known_names, known_encs = [], []
        for name, items in data.items():
            for enc in items:
                known_names.append(name)
                known_encs.append(enc)

        matches = self._lib.compare_faces(known_encs, encs[0])
        dists = self._lib.face_distance(known_encs, encs[0])
        if not matches or not any(matches):
            return "unknown", 0.0
        idx = min(range(len(dists)), key=lambda i: dists[i])
        if not matches[idx]:
            return "unknown", 0.0
        return known_names[idx], round(1 - dists[idx], 2)

    def _detect_faces(self, image_path=None):
        """opencv 降级：检测画面里有几张脸，不认身份。返回 (name, count)。"""
        cv2 = self._cv2
        import numpy as np
        from collections import Counter

        def detect(g, mean):
            # 亮光下用严格阈值(5)过滤"照片里的脸/阴影"；暗光放宽(3)并提亮保检出
            mn = 5 if mean >= 90 else 3
            if mean < 90:
                gamma = max(0.3, min(0.9, mean / 100.0 + 0.2))
                lut = np.array([((i / 255.0) ** gamma) * 255 for i in range(256)]).astype("uint8")
                g = cv2.LUT(g, lut)
            # 数摄像头前的所有真人：严格阈值 mn=5 抗误检，
            # 再按面积≥60x60 过滤掉碎片误检（如 49x49 的色块）。
            # 不用位置过滤（近距离脸偏上会被误杀）、也不只取最大（会漏掉后面的人）。
            faces = self._cascade.detectMultiScale(
                g, scaleFactor=1.08, minNeighbors=mn, minSize=(30, 30)
            )
            return [f for f in faces if f[2] >= 60 and f[3] >= 60]

        if image_path:
            img = cv2.imread(image_path)
            if img is None:
                return "unknown", 0
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            mean = float(gray.mean())
            self.last_brightness = round(mean, 1)
            n = len(detect(gray, mean))
            return ("检测到人脸", n) if n else ("unknown", 0)

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self.last_brightness = 0
            return "unknown", 0
        # 关键：摄像头刚打开时自动曝光未收敛，前几帧偏暗。
        # 先丢弃 10 帧让曝光稳定，再抓帧——否则灯开着也会误报"太暗"。
        for _ in range(10):
            cap.read()
        votes, means = [], []
        debug_frame = None
        debug_boxes = []
        for i in range(6):
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean = float(gray.mean())
            means.append(mean)
            # detect 返回过滤后的框，这里用不提亮的灰度图定位画框
            faces = detect(gray, mean)
            votes.append(len(faces))
            if debug_frame is None:
                debug_frame = frame.copy()
                debug_boxes = list(faces)
        cap.release()
        # 亮度取稳定帧的均值，而不是最后一帧（避免单帧曝光抖动误报"太暗"）
        self.last_brightness = round(float(np.mean(means)), 1) if means else 0
        # 保存诊断图：把检测框画上去，用户测试后可直接查看当时画面
        try:
            import os
            out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
            os.makedirs(out_dir, exist_ok=True)
            if debug_frame is not None:
                for (x, y, w, h) in debug_boxes:
                    cv2.rectangle(debug_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.imwrite(os.path.join(out_dir, "last_capture.png"), debug_frame)
        except Exception:
            pass
        if not votes:
            return "unknown", 0
        # 众数投票，平票取小值，抑制单帧误检
        count = Counter(votes)
        top = max(count.values())
        best = min(k for k, v in count.items() if v == top)
        return ("检测到人脸", best) if best else ("unknown", 0)

    def users(self):
        if self.mode == "detection":
            return ["（opencv 检测模式，未登记身份）"]
        if self.mode == "unavailable":
            return ["（人脸识别不可用）"]
        return list(self._load().keys())
