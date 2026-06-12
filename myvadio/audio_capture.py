"""
音频捕获模块
使用 sounddevice 捕获系统音频/麦克风，按固定时长分块送入队列
"""

import queue
import numpy as np
import sounddevice as sd
from config import AUDIO_CONFIG


class AudioCapture:
    """音频捕获器"""

    def __init__(self, audio_queue: queue.Queue):
        self.queue = audio_queue
        self.sample_rate = AUDIO_CONFIG["sample_rate"]
        self.channels = AUDIO_CONFIG["channels"]
        self.chunk_duration = AUDIO_CONFIG["chunk_duration"]
        self.chunk_size = int(self.sample_rate * self.chunk_duration)
        self.buffer = np.array([], dtype=np.float32)
        self.is_running = False
        self.stream = None

    def _audio_callback(self, indata, frames, time_info, status):
        """音频流回调函数"""
        if status:
            print(f"[音频捕获] 状态: {status}")

        # 将音频数据添加到缓冲区 (float32 -> int16)
        audio_data = (indata[:, 0] * 32767).astype(np.int16)
        self.buffer = np.concatenate([self.buffer, audio_data])

        # 当缓冲区足够大时，切分并放入队列
        while len(self.buffer) >= self.chunk_size:
            chunk = self.buffer[:self.chunk_size]
            self.buffer = self.buffer[self.chunk_size:]
            self.queue.put(chunk)

    def start(self):
        """开始音频捕获"""
        self.is_running = True
        self.buffer = np.array([], dtype=np.int16)

        device = AUDIO_CONFIG.get("device")
        print(f"[音频捕获] 开始捕获 | 采样率: {self.sample_rate}Hz | 块大小: {self.chunk_duration}s")

        try:
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                device=device,
                callback=self._audio_callback,
                dtype=np.float32,
            )
            self.stream.start()
            print("[音频捕获] 已启动")
        except Exception as e:
            print(f"[音频捕获] 启动失败: {e}")
            self.is_running = False
            raise

    def stop(self):
        """停止音频捕获"""
        self.is_running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        print("[音频捕获] 已停止")

    @staticmethod
    def list_devices():
        """列出所有可用音频设备"""
        devices = sd.query_devices()
        print("\n=== 可用音频设备 ===")
        for i, dev in enumerate(devices):
            input_channels = dev['max_input_channels']
            if input_channels > 0:
                print(f"  [{i}] {dev['name']} (输入通道: {input_channels})")
        print("=" * 20)
        return devices


if __name__ == "__main__":
    AudioCapture.list_devices()
