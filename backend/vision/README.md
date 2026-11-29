# 物体识别（YOLOv8 · 浏览器本地推理）

摄像头一开就能识别 80 类常见物体，还能**只盯着在动的东西**——挥手、走动、开过的车。

关键是：**全部在你的设备上算，画面不上传**。手机浏览器打开也能用。

## 1. 跑起来

```bash
cd vision
python3 -m http.server 4190
# 打开 http://127.0.0.1:4190
```

也可以从统一入口进：`python3 gateway.py` → http://127.0.0.1:8080/vision/

> 摄像头要求 **https 或 localhost**。用手机访问时，把电脑的 https 隧道地址给手机（或用 `ngrok` 之类的工具），直接开 `http://192.168.x.x` 会被浏览器拦住。

## 2. 它做了什么

| 能力 | 说明 |
|---|---|
| 实时识别 | 摄像头每 ~320ms 推理一帧，画框 + 中文标签 + 置信度 |
| 只看移动物体 | 帧差法找出运动区域，只保留落在运动区域内的检测框 |
| 运动区域可视化 | 虚线绿框标出「哪里在动」 |
| 图片识别 | 上传照片，单帧识别并画框 |
| 前后摄像头 | 手机上一键切换 |
| 阈值可调 | 置信度 0.15~0.75 拖动即生效 |

**为什么要「只看移动」**：静止背景每帧都会被重复识别（椅子、杯子、墙上的画），既费算力又吵。
帧差法先找出「在动的那块」，再只对那块做判断，误报会明显下降——这也是教室里「看谁在举手」最直接的用法。

## 3. 模型从哪来

用的是 Ultralytics 官方发布的 **YOLOv8n** ONNX（12.3MB），已放在 `models/yolov8n.onnx`：

```
https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8n.onnx
```

推理用 **ONNX Runtime Web**（`vendor/` 下，本地化，不依赖 CDN），模型输入 `[1,3,640,640]`，输出 `[1,84,8400]`。

想换模型（比如更准的 YOLOv8s、或者自己训练的班级物品模型）：

```bash
pip install ultralytics
python scripts/export_model.py      # 导出 yolov8n.onnx 到 models/
```

换自训练模型时，改 `detector.js` 顶部的 `COCO_ZH` 标签表即可。

## 4. 文件

```
vision/
├─ index.html        页面（摄像头 / 图片 / 结果列表）
├─ detector.js       YOLO 推理：letterbox 预处理 → 解码 → NMS
├─ motion.js         帧差法 + 连通域，输出运动区域
├─ models/yolov8n.onnx
├─ vendor/           ONNX Runtime Web（ort.min.js + wasm）
├─ scripts/export_model.py
└─ test_detector.js  解码/NMS 单测（node test_detector.js）
```

## 5. 性能与限制

- Mac（Chrome/Safari）单线程 wasm：**单帧约 150~400ms**，所以每 320ms 跑一次，观感是「准实时」；
- 手机上会更慢，建议把间隔调到 500ms 以上，或降低输入尺寸（改 `size` 需要重新导出模型）；
- COCO 只有 80 类，认不出「课本」「粉笔」「我校校服」这类——要认就得自己标数据训练；
- 小目标、逆光、夜间效果会明显下降；
- **不做人脸识别**：只识别「人」这个类别，不判断是谁。

## 6. 自测

```bash
node test_detector.js     # 10 条：IoU/NMS/输出解码/letterbox 还原
```

模型本身验证过：用官方测试图 `bus.jpg` 推理，正确检出 4 个人 + 1 辆公交车（置信度 0.84~0.89），坐标与画面吻合。

## 7. 并进主站

它是纯静态页，三种接法：

1. 链接跳转：`<a href="vision/">`;
2. iframe 嵌进功能页；
3. 把 `detector.js` / `motion.js` 直接搬进你的 SPA，`new YoloDetector()` 调 `detect(video)`。

注意：`vendor/` 里的 wasm 有 11MB，`models/` 有 12MB，**首次打开会下载 23MB**——比赛现场建议先用一次预热，或部署在同一台机器上走本地回环。
