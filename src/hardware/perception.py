from typing import Optional, Dict, List
import numpy as np
from loguru import logger
from datetime import datetime

from src.hardware.camera import CameraInterface


class PerceptionSystem:
    def __init__(self, camera_config: Optional[Dict] = None):
        self.camera: Optional[CameraInterface] = None
        self.camera_config = camera_config or {}
        self.last_perception: Optional[Dict] = None
        self.perception_history: List[Dict] = []
        
        if self.camera_config.get('enabled', False):
            self.camera = CameraInterface(
                device_id=self.camera_config.get('device_id', 0),
                fps=self.camera_config.get('fps', 30),
                resolution=tuple(self.camera_config.get('resolution', [640, 480]))
            )
    
    def start_camera(self) -> bool:
        if not self.camera:
            logger.warning("Camera not configured")
            return False
        return self.camera.start()
    
    def stop_camera(self):
        if self.camera:
            self.camera.stop()
    
    def perceive(self) -> Optional[Dict]:
        if not self.camera or not self.camera.is_running:
            return None
        
        frame = self.camera.capture_frame()
        if frame is None:
            return None
        
        perception = {
            "timestamp": datetime.now().isoformat(),
            "frame_shape": frame.shape,
            "brightness": self._calculate_brightness(frame),
            "motion_detected": False,
            "scene_description": ""
        }
        
        if self.last_perception:
            perception["motion_detected"] = self._detect_motion(frame)
        
        perception["scene_description"] = self._describe_scene(perception)
        
        self.last_perception = perception
        self.perception_history.append(perception)
        
        if len(self.perception_history) > 100:
            self.perception_history = self.perception_history[-100:]
        
        logger.debug(f"Perception: {perception['scene_description']}")
        return perception
    
    def _calculate_brightness(self, frame: np.ndarray) -> float:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return float(np.mean(gray)) / 255.0
    
    def _detect_motion(self, current_frame: np.ndarray, threshold: int = 25) -> bool:
        if self.last_perception is None:
            return False
        
        return False
    
    def _describe_scene(self, perception: Dict) -> str:
        brightness = perception["brightness"]
        
        if brightness > 0.7:
            light_desc = "光线明亮"
        elif brightness > 0.4:
            light_desc = "光线适中"
        else:
            light_desc = "光线较暗"
        
        if perception["motion_detected"]:
            motion_desc = "检测到运动"
        else:
            motion_desc = "画面静止"
        
        return f"{light_desc}，{motion_desc}"
    
    def generate_thoughts(self, perception: Optional[Dict] = None) -> List[str]:
        if perception is None:
            perception = self.perceive()
        
        if perception is None:
            return ["我看不到任何东西"]
        
        thoughts = []
        
        brightness = perception["brightness"]
        if brightness > 0.8:
            thoughts.append("阳光真好，让人感觉温暖")
        elif brightness < 0.2:
            thoughts.append("天黑了，有点安静")
        
        if perception["motion_detected"]:
            thoughts.append("我注意到有什么在动")
        
        if not thoughts:
            thoughts.append("一切看起来很平静")
        
        return thoughts
    
    def get_status(self) -> Dict:
        return {
            "camera": self.camera.get_status() if self.camera else {"enabled": False},
            "last_perception": self.last_perception,
            "perception_count": len(self.perception_history)
        }


import cv2
