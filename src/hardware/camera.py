from typing import Optional, Callable
import cv2
import numpy as np
from loguru import logger
from datetime import datetime


class CameraInterface:
    def __init__(self, device_id: int = 0, fps: int = 30, resolution: tuple = (640, 480)):
        self.device_id = device_id
        self.fps = fps
        self.resolution = resolution
        self.camera: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.frame_callback: Optional[Callable] = None
    
    def start(self) -> bool:
        try:
            self.camera = cv2.VideoCapture(self.device_id)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            
            if not self.camera.isOpened():
                logger.error(f"Failed to open camera {self.device_id}")
                return False
            
            self.is_running = True
            logger.info(f"Camera started: device {self.device_id}")
            return True
        except Exception as e:
            logger.error(f"Camera start error: {e}")
            return False
    
    def stop(self):
        self.is_running = False
        if self.camera:
            self.camera.release()
            logger.info("Camera stopped")
    
    def capture_frame(self) -> Optional[np.ndarray]:
        if not self.is_running or not self.camera:
            return None
        
        ret, frame = self.camera.read()
        if ret:
            if self.frame_callback:
                self.frame_callback(frame)
            return frame
        return None
    
    def set_frame_callback(self, callback: Callable):
        self.frame_callback = callback
    
    def capture_to_base64(self) -> Optional[str]:
        frame = self.capture_frame()
        if frame is None:
            return None
        
        _, buffer = cv2.imencode('.jpg', frame)
        import base64
        return base64.b64encode(buffer).decode('utf-8')
    
    def get_status(self) -> dict:
        return {
            "is_running": self.is_running,
            "device_id": self.device_id,
            "fps": self.fps,
            "resolution": self.resolution
        }
