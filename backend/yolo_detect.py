# -*- coding: utf-8 -*-
"""
YOLO目标检测脚本
对单张图片进行快速目标检测，支持可视化输出
"""
import os
import sys
import argparse
import cv2
import numpy as np
from ultralytics import YOLO
from PIL import Image, ImageDraw, ImageFont


MODEL_CLASSES = {
    'fall down': '摔倒',
    'stand person': '站立人员'
}

FONT_PATHS = [
    'C:/Windows/Fonts/simhei.ttf',
    'C:/Windows/Fonts/msyh.ttc',
    'C:/Windows/Fonts/simsun.ttc',
    '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/System/Library/Fonts/PingFang.ttc',
]


class YOLODetector:
    """YOLO目标检测器"""

    def __init__(self, model_path: str, confidence: float = 0.5, device: str = 'auto'):
        self.model_path = model_path
        self.confidence = confidence
        self.device = self._get_device(device)
        self.model = None
        self.font = None
        self._load_model()
        self._load_font()

    def _get_device(self, device: str) -> str:
        if device == 'auto':
            import torch
            return 'cuda:0' if torch.cuda.is_available() else 'cpu'
        return device

    def _load_model(self):
        try:
            import torch
            original_load = torch.load

            def safe_load(*args, **kwargs):
                if 'weights_only' not in kwargs:
                    kwargs['weights_only'] = False
                return original_load(*args, **kwargs)

            torch.load = safe_load
            self.model = YOLO(self.model_path)
            self.model.to(self.device)
            self.model.fuse()

            if self.device.startswith('cuda'):
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

            print(f"[INFO] 模型加载成功: {self.model_path}")
            print(f"[INFO] 计算设备: {self.device}")

            torch.load = original_load
        except Exception as e:
            print(f"[ERROR] 模型加载失败: {e}")
            raise

    def _load_font(self, font_size: int = 20):
        for font_path in FONT_PATHS:
            if os.path.exists(font_path):
                try:
                    self.font = ImageFont.truetype(font_path, font_size)
                    print(f"[INFO] 中文字体加载成功: {font_path}")
                    return
                except Exception as e:
                    print(f"[WARN] 字体加载失败 {font_path}: {e}")

        print("[WARN] 使用默认字体，中文可能无法正常显示")
        self.font = ImageFont.load_default()

    def detect(self, image_path: str) -> list:
        if self.model is None:
            print("[ERROR] 模型未加载")
            return []

        img = cv2.imread(image_path)
        if img is None:
            print(f"[ERROR] 无法读取图片: {image_path}")
            return []

        results = self.model.predict(
            img,
            conf=self.confidence,
            device=self.device,
            verbose=False
        )

        detections = []
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                class_idx = int(box.cls[0])
                class_name = result.names[class_idx]
                confidence = float(box.conf[0])

                detections.append({
                    'bbox': [int(x1), int(y1), int(x2), int(y2)],
                    'class_name': class_name,
                    'class_name_cn': MODEL_CLASSES.get(class_name, class_name),
                    'confidence': confidence
                })

        return detections

    def draw_results(self, image_path: str, detections: list, output_path: str = None):
        img = cv2.imread(image_path)
        if img is None:
            print(f"[ERROR] 无法读取图片: {image_path}")
            return

        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)

        colors = {
            'fall down': (255, 0, 0),
            'stand person': (0, 255, 0)
        }

        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            class_name = det['class_name']
            confidence = det['confidence']
            class_name_cn = det['class_name_cn']

            color = colors.get(class_name, (0, 255, 255))

            draw.rectangle([x1, y1, x2, y2], outline=color, width=3)

            label = f"{class_name_cn} {confidence:.2f}"
            if self.font:
                bbox = draw.textbbox((x1, y1), label, font=self.font)
            else:
                bbox = draw.textbbox((x1, y1), label)

            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            draw.rectangle([x1, y1 - text_height - 4, x1 + text_width + 4, y1], fill=color)

            if self.font:
                draw.text((x1 + 2, y1 - text_height - 2), label, fill=(255, 255, 255), font=self.font)
            else:
                draw.text((x1 + 2, y1 - text_height - 2), label, fill=(255, 255, 255))

        result_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        if output_path:
            cv2.imwrite(output_path, result_img)
            print(f"[INFO] 可视化结果已保存: {output_path}")

        return result_img

    def print_results(self, detections: list):
        if not detections:
            print("[INFO] 未检测到任何目标")
            return

        print("\n" + "=" * 60)
        print("检测结果")
        print("=" * 60)
        print(f"{'序号':<6}{'类别':<15}{'中文名称':<10}{'置信度':<10}{'边界框'}")
        print("-" * 60)

        for i, det in enumerate(detections, 1):
            bbox = det['bbox']
            bbox_str = f"[{bbox[0]}, {bbox[1]}, {bbox[2]}, {bbox[3]}]"
            print(f"{i:<6}{det['class_name']:<15}{det['class_name_cn']:<10}{det['confidence']:.4f}     {bbox_str}")

        print("-" * 60)
        print(f"共检测到 {len(detections)} 个目标")
        print("=" * 60 + "\n")


def parse_arguments():
    parser = argparse.ArgumentParser(
        description='YOLO目标检测脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python yolo_detect.py -i input.jpg -o output.jpg
  python yolo_detect.py -i input.jpg -o output.jpg -m best.pt -c 0.5
  python yolo_detect.py -i input.jpg --no-display
        """
    )

    parser.add_argument(
        '-i', '--input',
        required=True,
        help='输入图片路径'
    )

    parser.add_argument(
        '-o', '--output',
        default=None,
        help='输出结果图片路径（可选，默认不保存）'
    )

    parser.add_argument(
        '-m', '--model',
        default='models/best.pt',
        help='YOLO模型权重文件路径（默认: models/best.pt）'
    )

    parser.add_argument(
        '-c', '--confidence',
        type=float,
        default=0.3,
        help='置信度阈值（默认: 0.3）'
    )

    parser.add_argument(
        '-d', '--device',
        default='auto',
        choices=['auto', 'cpu', 'cuda:0', 'cuda:1'],
        help='计算设备（默认: auto）'
    )

    parser.add_argument(
        '--no-display',
        action='store_true',
        help='不显示可视化结果'
    )

    parser.add_argument(
        '--no-save',
        action='store_true',
        help='不保存可视化结果'
    )

    return parser.parse_args()


def main():
    args = parse_arguments()

    if not os.path.exists(args.input):
        print(f"[ERROR] 输入图片不存在: {args.input}")
        sys.exit(1)

    model_path = args.model
    if not os.path.isabs(model_path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(script_dir, model_path)

    if not os.path.exists(model_path):
        print(f"[ERROR] 模型文件不存在: {model_path}")
        sys.exit(1)

    print("[INFO] 初始化检测器...")
    detector = YOLODetector(
        model_path=model_path,
        confidence=args.confidence,
        device=args.device
    )

    print(f"[INFO] 检测图片: {args.input}")
    detections = detector.detect(args.input)

    detector.print_results(detections)

    if not args.no_save or not args.no_display:
        output_path = args.output
        if output_path is None and not args.no_save:
            input_name = os.path.basename(args.input)
            name_without_ext = os.path.splitext(input_name)[0]
            output_path = os.path.join(
                os.path.dirname(args.input),
                f"{name_without_ext}_result.jpg"
            )

        if output_path:
            detector.draw_results(args.input, detections, output_path)

    if not args.no_display:
        print("[INFO] 按 'q' 键退出，按 's' 键保存当前结果")

        result_img = detector.draw_results(args.input, detections)

        cv2.namedWindow('YOLO Detection', cv2.WINDOW_NORMAL)
        cv2.imshow('YOLO Detection', result_img)

        save_path = args.output
        while True:
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s') and save_path is None:
                save_path = 'detection_result.jpg'
                cv2.imwrite(save_path, result_img)
                print(f"[INFO] 结果已保存: {save_path}")

        cv2.destroyAllWindows()

    print("[INFO] 检测完成")


if __name__ == '__main__':
    main()
