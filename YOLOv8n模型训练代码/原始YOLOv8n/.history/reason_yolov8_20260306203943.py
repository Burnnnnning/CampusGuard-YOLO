from ultralytics import YOLO
import cv2

def test_model():
    # 1. 加载模型
    model = YOLO("runs/detect/train2/weights/best.pt")

    # 2. 推理并保存
    # source: 可以是单张图片路径，也可以是包含多张图片的文件夹路径
    results = model.predict(
        source="496.jpg",  # 替换成你的测试图片路径
        conf=0.25,                     # 置信度阈值
        save=True,                     # 关键：设置为 True 会自动保存标注后的图片
        project="my_tests",            # 保存的根目录名（可选）
        name="result_images"           # 保存的子目录名（可选）
    )

    # 3. 打印结果
    print(f"检测完成！结果已保存至: {results[0].save_dir}")

if __name__ == "__main__":
    test_model()

