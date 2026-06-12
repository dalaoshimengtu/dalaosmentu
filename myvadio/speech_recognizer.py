"""
语音识别模块
使用 Vosk 进行离线语音转文字，支持上下文修正
"""

import queue
import threading
import json
import os
import zipfile
import urllib.request
import shutil
from vosk import Model, KaldiRecognizer
from config import RECOGNIZE_CONFIG, AUDIO_CONFIG


# Vosk模型下载镜像列表（按优先级尝试）
VOSK_MODEL_URLS = [
    {
        "url": "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
        "name": "官方源",
    },
    {
        "url": "https://modelscope.cn/models/vosk/vosk-model-small-en-us-0.15/resolve/master/vosk-model-small-en-us-0.15.zip",
        "name": "ModelScope镜像",
    },
    {
        "url": "https://hf-mirror.com/vosk/vosk-model-small-en-us-0.15/resolve/main/vosk-model-small-en-us-0.15.zip",
        "name": "HuggingFace镜像",
    },
]

MODEL_NAME = "vosk-model-small-en-us-0.15"


class SpeechRecognizer:
    """基于Vosk的离线语音识别器"""

    def __init__(self, audio_queue: queue.Queue, result_queue: queue.Queue):
        self.audio_queue = audio_queue
        self.result_queue = result_queue
        self.language = RECOGNIZE_CONFIG["language"]
        self.sample_rate = AUDIO_CONFIG["sample_rate"]
        self.model = None
        self.recognizer = None
        self.is_running = False
        self.thread = None
        # 上下文文本，用于修正之前的识别错误
        self.context_text = ""
        self.max_context_length = 200

    def _download_model(self):
        """下载Vosk模型，尝试多个镜像源"""
        project_dir = os.path.dirname(__file__)
        zip_path = os.path.join(project_dir, f"{MODEL_NAME}.zip")
        model_dir = os.path.join(project_dir, MODEL_NAME)

        for source in VOSK_MODEL_URLS:
            print(f"[语音识别] 尝试从 {source['name']} 下载模型...")
            print(f"[语音识别] 下载地址: {source['url']}")
            print(f"[语音识别] 模型大小约40MB，请耐心等待...")

            try:
                urllib.request.urlretrieve(source['url'], zip_path)

                # 验证下载的文件
                if os.path.getsize(zip_path) < 1000:
                    os.remove(zip_path)
                    print(f"[语音识别] 下载文件过小，可能不是有效模型，尝试下一个源...")
                    continue

                print(f"[语音识别] 下载完成，正在解压...")
                with zipfile.ZipFile(zip_path, 'r') as z:
                    z.extractall(project_dir)

                # 清理zip文件
                os.remove(zip_path)

                if os.path.exists(model_dir):
                    print(f"[语音识别] 模型解压成功")
                    return True
                else:
                    print(f"[语音识别] 解压后未找到模型目录，尝试下一个源...")
                    continue

            except Exception as e:
                print(f"[语音识别] 从 {source['name']} 下载失败: {e}")
                # 清理可能损坏的下载文件
                if os.path.exists(zip_path):
                    try:
                        os.remove(zip_path)
                    except Exception:
                        pass
                continue

        return False

    def load_model(self):
        """加载Vosk模型，如果不存在则自动下载"""
        project_dir = os.path.dirname(__file__)
        model_dir = os.path.join(project_dir, MODEL_NAME)

        # 检查模型是否存在
        if not os.path.exists(model_dir):
            print(f"[语音识别] 未找到本地模型")
            if not self._download_model():
                print(f"[语音识别] 所有镜像源下载均失败")
                print(f"[语音识别] 请手动下载模型并解压到项目目录:")
                print(f"  下载地址: https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip")
                print(f"  解压后文件夹名: {MODEL_NAME}")
                raise FileNotFoundError(f"Vosk模型下载失败")

        print(f"[语音识别] 正在加载 Vosk 模型...")
        self.model = Model(model_dir)
        self.recognizer = KaldiRecognizer(self.model, self.sample_rate)
        self.recognizer.SetWords(True)
        print(f"[语音识别] 模型加载完成")

    def _recognize(self, audio_chunk) -> str:
        """
        识别单段音频
        audio_chunk 是 int16 numpy 数组
        """
        if self.recognizer is None:
            self.load_model()

        # Vosk 需要逐帧处理，这里重置识别器处理新片段
        self.recognizer.Reset()

        if self.recognizer.AcceptWaveform(audio_chunk.tobytes()):
            result = json.loads(self.recognizer.Result())
            text = result.get("text", "").strip()
            return text
        else:
            # 部分结果
            result = json.loads(self.recognizer.PartialResult())
            text = result.get("partial", "").strip()
            return text

    def _update_context(self, new_text: str):
        """更新上下文文本"""
        if new_text:
            self.context_text += " " + new_text
            if len(self.context_text) > self.max_context_length:
                words = self.context_text.split()
                self.context_text = " ".join(words[-20:])

    def _process_loop(self):
        """处理循环：从音频队列取数据，识别后放入结果队列"""
        print("[语音识别] 处理线程已启动")
        chunk_count = 0
        while self.is_running:
            try:
                audio_chunk = self.audio_queue.get(timeout=1.0)
            except queue.Empty:
                continue

            chunk_count += 1
            print(f"[语音识别] 处理第 {chunk_count} 段音频 (长度: {len(audio_chunk)} 样本)")

            try:
                text = self._recognize(audio_chunk)
                if text:
                    print(f"[语音识别] 识别结果: {text}")
                    self._update_context(text)
                    self.result_queue.put({
                        "text": text,
                        "type": "recognize",
                    })
                else:
                    print(f"[语音识别] 第 {chunk_count} 段未识别到语音")
            except Exception as e:
                print(f"[语音识别] 识别错误: {e}")

        print("[语音识别] 处理线程已停止")

    def start(self):
        """启动识别"""
        self.is_running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """停止识别"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
            self.thread = None
