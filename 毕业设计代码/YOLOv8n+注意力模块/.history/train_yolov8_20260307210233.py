from ultralytics import YOLO

def main():
    # 1 加载 CBAM 改进模型
    model = YOLO("ultralytics/cfg/models/v8/yolov8n_cbam.yaml")

    # 2 开始训练
    model.train(
        data="data.yaml",     # 你的数据集yaml
        epochs=30,            # 训练轮数
        imgsz=640,            # 输入图片尺寸
        batch=8,              # batch大小（3050Ti建议8）
        workers=4,            # 数据加载线程
        device=0              # 使用GPU
    )

if __name__ == "__main__":
    main()
