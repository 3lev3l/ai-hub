# -*- coding: utf-8 -*-
"""图像处理实验集合：复用课堂学过的 RGB 分离 / 伪彩色 / 颜色分割 / 傅里叶。
依赖 opencv-python + numpy，未安装时导入不报错，调用才提示。
"""
import os


def _load(path):
    import cv2
    img = cv2.imread(path)
    if img is None:
        raise ValueError(f"无法读取图片：{path}")
    return img


def _save(img, out_path):
    import cv2
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cv2.imwrite(out_path, img)
    return out_path


def rgb_split(path, out_dir):
    """RGB 通道分离：保存 R/G/B 三张灰度图。"""
    import cv2
    img = _load(path)
    b, g, r = cv2.split(img)
    base = os.path.splitext(os.path.basename(path))[0]
    outs = []
    for name, ch in (("R", r), ("G", g), ("B", b)):
        outs.append(_save(ch, os.path.join(out_dir, f"{base}_{name}.png")))
    return outs


def pseudo_color(path, out_path, palette="jet"):
    """伪彩色：灰度映射为彩色查找表。palette: jet / hot / cool。"""
    import cv2
    import numpy as np
    gray = cv2.cvtColor(_load(path), cv2.COLOR_BGR2GRAY)
    lut = None
    if palette == "jet":
        lut = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
    elif palette == "hot":
        lut = cv2.applyColorMap(gray, cv2.COLORMAP_HOT)
    elif palette == "cool":
        lut = cv2.applyColorMap(gray, cv2.COLORMAP_COOL)
    else:
        raise ValueError(f"未知配色：{palette}")
    return _save(lut, out_path)


def color_segment(path, out_path, lower=(0, 0, 0), upper=(180, 255, 255)):
    """颜色分割：HSV 阈值提取目标区域，返回掩膜结果。"""
    import cv2
    img = _load(path)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, lower, upper)
    result = cv2.bitwise_and(img, img, mask=mask)
    return _save(result, out_path)


def fourier_lowpass(path, out_path, radius=60):
    """傅里叶变换 + 频域低通滤波：保留低频、平滑图像。"""
    import cv2
    import numpy as np
    gray = cv2.cvtColor(_load(path), cv2.COLOR_BGR2GRAY)
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    crow, ccol = gray.shape[0] // 2, gray.shape[1] // 2
    fshift[crow - radius:crow + radius, ccol - radius:ccol + radius] = 0
    inv = np.fft.ifftshift(fshift)
    back = np.fft.ifft2(inv)
    mag = np.abs(back)
    mag = cv2.normalize(mag, None, 0, 255, cv2.NORM_MINMAX).astype("uint8")
    return _save(mag, out_path)


EFFECTS = {
    "pseudo_color": pseudo_color,
    "color_segment": color_segment,
    "fourier_lowpass": fourier_lowpass,
    "rgb_split": rgb_split,
}
