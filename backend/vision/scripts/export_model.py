"""把 YOLOv8n 导出成浏览器能跑的 ONNX。

    pip install ultralytics
    python vision/scripts/export_model.py

会在 vision/models/ 下生成 yolov8n.onnx（约 12MB）。
"""

from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "models"
OUT.mkdir(exist_ok=True)


def main() -> None:
    model = YOLO("yolov8n.pt")          # 首次运行会自动下载权重（约 6MB）
    path = model.export(format="onnx", imgsz=640, opset=12, simplify=False)
    src = Path(path)
    dst = OUT / "yolov8n.onnx"
    if src.resolve() != dst.resolve():
        dst.write_bytes(src.read_bytes())
    print(f"已导出：{dst}  ({dst.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
