"""
AI同声传译助手 - 主程序
整合音频捕获、语音识别、翻译、字幕显示各模块
"""

import queue
import sys
import signal

from audio_capture import AudioCapture
from speech_recognizer import SpeechRecognizer
from translator import Translator
from subtitle_display import SubtitleWindow


class AISimultaneousInterpreter:
    """AI同声传译助手主类"""

    def __init__(self):
        # 创建队列用于模块间通信
        self.audio_queue = queue.Queue()
        self.result_queue = queue.Queue()
        self.subtitle_queue = queue.Queue()

        # 初始化各模块
        self.audio_capture = AudioCapture(self.audio_queue)
        self.speech_recognizer = SpeechRecognizer(self.audio_queue, self.result_queue)
        self.translator = Translator(self.result_queue, self.subtitle_queue)
        self.subtitle_display = SubtitleWindow(self.subtitle_queue)

    def start(self):
        """启动同声传译助手"""
        print("=" * 50)
        print("       AI同声传译助手 - 启动中...")
        print("=" * 50)

        try:
            # 第一步：预加载模型（阻塞，直到模型下载/加载完成）
            print("\n[1/3] 加载语音识别模型...")
            self.speech_recognizer.load_model()

            print("\n[2/3] 加载翻译模型...")
            self.translator.load_model()

            # 第二步：启动各模块
            print("\n[3/3] 启动服务...")
            print("  - 启动音频捕获...")
            self.audio_capture.start()

            print("  - 启动语音识别...")
            self.speech_recognizer.start()

            print("  - 启动翻译服务...")
            self.translator.start()

            print("  - 启动字幕显示...")
            print("\n" + "=" * 50)
            print("  启动完成! 字幕窗口已打开")
            print("  - 左键拖动窗口")
            print("  - 右键菜单: 清空字幕/退出")
            print("  - 按 Ctrl+C 或在窗口右键退出")
            print("=" * 50 + "\n")

            # 运行字幕窗口（主循环）
            self.subtitle_display.run()

        except KeyboardInterrupt:
            print("\n收到退出信号...")
        except Exception as e:
            print(f"\n启动失败: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.stop()

    def stop(self):
        """停止所有模块"""
        print("\n正在关闭...")
        self.subtitle_display.stop()
        self.audio_capture.stop()
        self.speech_recognizer.stop()
        self.translator.stop()
        print("已关闭。")


def main():
    """主函数"""
    # 处理系统信号
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))

    interpreter = AISimultaneousInterpreter()
    interpreter.start()


if __name__ == "__main__":
    main()
