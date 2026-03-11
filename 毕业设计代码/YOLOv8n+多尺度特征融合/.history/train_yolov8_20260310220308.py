from ultralytics import YOLO

def main():
    # 1 加载带有BiFPN的自定义模型结构
    # BiFPN (Bidirectional Feature Pyramid Network) 实现可学习的加权特征融合
    # 数学公式: P = (w1 * x1 + w2 * x2) / (w1 + w2 + epsilon)
    # 其中 w1 和 w2 是可学习的权重，epsilon 是数值稳定性常数
    model = YOLO("ultralytics/cfg/models/v8/yolov8n_bifpn.yaml")

    # 2 开始训练
    model.train(
        data="data.yaml",     # 你的数据集yaml
        epochs=10,            # 训练轮数
        imgsz=640,            # 输入图片尺寸
        batch=8,              # batch大小（3050Ti建议8）
        workers=4,            # 数据加载线程
        device=0              # 使用GPU
    )

if __name__ == "__main__":
    main()
