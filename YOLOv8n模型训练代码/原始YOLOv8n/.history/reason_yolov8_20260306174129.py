from ultralytics import YOLO
import cv2

def test_model():
    # 1. 加载你训练好的模型路径 (请确保路径正确)
    # 默认通常在 runs/detect/train/weights/best.pt
    model = YOLO("runs/detect/train/weights/best.pt")

    # 2. 执行推理
    # source 可以是：图片路径、文件夹路径、视频路径、甚至摄像头(0)
    results = model.predict(
        source="test_images/",  # 替换成你的测试图片路径或文件夹
        conf=0.25,              # 置信度阈值：低于0.25的结果会被过滤掉
        save=True,              # 是否保存预测后的图片
        show=True               # 是否实时弹出窗口显示结果
    )

    # 3. 打印详细结果
    for r in results:
        print(f"检测到物体数量: {len(r.boxes)}")
        # 如果你想获取具体的坐标和类别，可以遍历 r.boxes
        # print(r.boxes.xyxy)  # 边界框坐标
        # print(r.boxes.cls)   # 类别 ID

if __name__ == "__main__":
    test_model()