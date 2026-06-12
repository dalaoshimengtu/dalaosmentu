"""
AI同声传译助手 - 项目配置
"""

# 音频配置
AUDIO_CONFIG = {
    "sample_rate": 16000,       # 采样率 (Whisper要求16kHz)
    "channels": 1,              # 单声道
    "chunk_duration": 3,        # 每段音频时长(秒)
    "device": None,             # None表示使用默认设备
}

# 语音识别配置
RECOGNIZE_CONFIG = {
    "language": "en-US",        # 源语言
}

# 翻译配置
TRANSLATE_CONFIG = {
    "source_lang": "en",        # 源语言
    "target_lang": "zh",        # 目标语言
}

# 字幕窗口配置
SUBTITLE_CONFIG = {
    "width": 800,
    "height": 150,
    "font_size": 24,
    "font_size_en": 16,
    "bg_color": "#1a1a2e",
    "text_color": "#ffffff",
    "text_color_en": "#a0a0b0",
    "opacity": 0.85,
    "max_history": 10,          # 最多显示的历史字幕条数
}
