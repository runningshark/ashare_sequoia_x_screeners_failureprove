# -*- coding: utf-8 -*-
"""下载第八轮用的A股日线：chenditc/investment_data 在 GitHub 发布的 qlib 格式数据，固定用 2026-12-01 这一版。
文件约 570 MB，不随仓库转发。下载后核对 SHA-256，解压到 data/qlib_bin。"""
import hashlib, os, sys, tarfile, urllib.request

URL = "https://github.com/chenditc/investment_data/releases/download/2026-12-01/qlib_bin.tar.gz"
SHA = "f75568b476c2d9e12d6d2326ac38c9894cd6d90944a12b2373a771ffa6c686a4"
H = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(H, "data")
os.makedirs(D, exist_ok=True)
f = os.path.join(D, "qlib_bin.tar.gz")
if not os.path.exists(f):
    print("下载", URL)
    urllib.request.urlretrieve(URL, f)
h = hashlib.sha256()
with open(f, "rb") as fh:
    for b in iter(lambda: fh.read(1 << 20), b""):
        h.update(b)
if h.hexdigest() != SHA:
    sys.exit("SHA-256 不一致：%s（应为 %s）" % (h.hexdigest(), SHA))
if not os.path.exists(os.path.join(D, "qlib_bin", "calendars", "day.txt")):
    with tarfile.open(f) as t:
        t.extractall(D, filter="data")
print("数据就绪：", os.path.join(D, "qlib_bin"))
