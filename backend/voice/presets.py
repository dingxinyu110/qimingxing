"""变声预设：音调 / 语速 / 金属音 / 回声。

每个预设只描述「怎么处理」，不关心怎么合成语音，
所以换 TTS 引擎（say / Edge-TTS / 火山）时这里不用改。
"""

PRESETS = [
    {
        "id": "original", "label": "原声", "icon": "🎙", "desc": "不做处理，最清晰",
        "pitch": 0, "stretch": 1.0, "robot": 0.0, "echo": 0.0,
    },
    {
        "id": "loli", "label": "萝莉音", "icon": "🎀", "desc": "音调 +7，轻快明亮",
        "pitch": 7, "stretch": 1.0, "robot": 0.0, "echo": 0.0,
    },
    {
        "id": "boy", "label": "正太音", "icon": "🧒", "desc": "音调 +4，少年感",
        "pitch": 4, "stretch": 1.0, "robot": 0.0, "echo": 0.0,
    },
    {
        "id": "uncle", "label": "大叔音", "icon": "🧔", "desc": "音调 -5，低沉厚实",
        "pitch": -5, "stretch": 1.0, "robot": 0.0, "echo": 0.0,
    },
    {
        "id": "elder", "label": "老爷爷", "icon": "👴", "desc": "音调 -3，语速放慢",
        "pitch": -3, "stretch": 0.88, "robot": 0.0, "echo": 0.12,
    },
    {
        "id": "robot", "label": "机器人", "icon": "🤖", "desc": "金属调制音",
        "pitch": 0, "stretch": 1.0, "robot": 0.85, "echo": 0.0,
    },
    {
        "id": "echo", "label": "山谷回音", "icon": "🏔", "desc": "空间感回声",
        "pitch": 0, "stretch": 1.0, "robot": 0.0, "echo": 0.38,
    },
    {
        "id": "cartoon", "label": "卡通音", "icon": "🐭", "desc": "音调 +6 + 轻微金属",
        "pitch": 6, "stretch": 1.0, "robot": 0.35, "echo": 0.0,
    },
]

PRESET_MAP = {p["id"]: p for p in PRESETS}

# 音色的中文名（找不到就用系统原名）
VOICE_LABELS = {
    "Tingting": ("婷婷", "标准女声"),
    "Meijia": ("美佳", "台湾腔女声"),
    "Eddy": ("艾迪", "俏皮男声"),
    "Flo": ("芙洛", "轻快女声"),
    "Grandma": ("奶奶", "年长女声"),
    "Grandpa": ("爷爷", "年长男声"),
    "Reed": ("里德", "青年男声"),
    "Rocko": ("洛克", "低沉男声"),
    "Sandy": ("桑迪", "活泼女声"),
    "Shelley": ("雪莉", "清亮女声"),
}
