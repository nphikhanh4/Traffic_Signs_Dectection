from pathlib import Path
from typing import Any

from PIL import Image


class TrafficSignDetector:
    def __init__(
        self,
        model_path: Path,
        confidence_threshold: float,
        iou_threshold: float,
        max_detections: int,
        image_size: int,
        augment: bool,
        agnostic_nms: bool,
        save: bool,
        save_txt: bool,
        project_dir: Path,
        run_name: str,
    ) -> None:
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.iou_threshold = iou_threshold
        self.max_detections = max_detections
        self.image_size = image_size
        self.augment = augment
        self.agnostic_nms = agnostic_nms
        self.save = save
        self.save_txt = save_txt
        self.project_dir = project_dir
        self.run_name = run_name
        self.model = None

    def load(self) -> None:
        if self.model is not None:
            return
        if not self.model_path.exists():
            raise FileNotFoundError(f"YOLO model not found: {self.model_path}")

        from ultralytics import YOLO

        self.model = YOLO(str(self.model_path))

    def detect(self, image: Image.Image) -> list[dict[str, Any]]:
        self.load()
        assert self.model is not None

        results = self.model.predict(
            source=image,
            conf=self.confidence_threshold,
            iou=self.iou_threshold,
            imgsz=self.image_size,
            max_det=self.max_detections,
            augment=self.augment,
            agnostic_nms=self.agnostic_nms,
            save=self.save,
            save_txt=self.save_txt,
            project=str(self.project_dir),
            name=self.run_name,
            exist_ok=True,
            verbose=False,
        )

        detections: list[dict[str, Any]] = []
        names = self.model.names

        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                class_id = int(box.cls.item())
                label = str(names.get(class_id, class_id))
                confidence = float(box.conf.item())
                bbox = [round(float(value), 2) for value in box.xyxy[0].tolist()]
                detections.append(
                    {
                        "label": label,
                        "confidence": round(confidence, 4),
                        "bbox": bbox,
                    }
                )

        detections.sort(key=lambda item: item["confidence"], reverse=True)
        return detections
