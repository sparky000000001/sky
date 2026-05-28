# Virtual Companion - 虚拟陪伴伙伴

一个基于神经科学原理的虚拟陪伴伙伴系统。记忆架构模拟人脑860亿神经元通过100万亿突触连接形成的分布式网络——记忆不是"存储数据"，而是"改变连接"。

## 类人脑记忆架构

```
┌─────────────────────────────────────────────────────────────┐
│                      大脑记忆系统                            │
├─────────────┬──────────────┬──────────────┬────────────────┤
│   海马体     │    新皮层     │   前额叶      │    杏仁核      │
│ 记忆索引员   │  永久仓库     │  指挥官       │  情绪放大器    │
├─────────────┼──────────────┼──────────────┼────────────────┤
│ ·情景记忆编码 │ ·视觉皮层存储 │ ·工作记忆7±2  │ ·闪光灯记忆     │
│ ·位置细胞    │ ·听觉皮层存储 │ ·注意力门控   │ ·恐惧条件反射   │
│ ·时间细胞    │ ·体感皮层存储 │ ·选择性抑制   │ ·去甲肾上腺素   │
│ ·CA3自联想   │ ·语义知识存储 │ ·元认知FOK   │ ·皮质醇增强     │
│ ·尖波涟漪    │ ·抽象推理存储 │ ·任务切换     │ ·编码放大100倍  │
├─────────────┼──────────────┼──────────────┼────────────────┤
│  基底神经节  │  巩固引擎     │  小胶质细胞   │  突触可塑性     │
│  习惯教练    │  睡眠模拟     │  主动遗忘     │  物理基础       │
├─────────────┼──────────────┼──────────────┼────────────────┤
│ ·习惯回路   │ ·NREM慢波睡眠 │ ·智能修剪     │ ·赫布定律       │
│ ·互动模式   │ ·REM情绪整合  │ ·遗忘曲线     │ ·LTP长时程增强  │
│ ·自动化反应  │ ·海马→皮层   │ ·间隔重复     │ ·LTD长时程抑制  │
└─────────────┴──────────────┴──────────────┴────────────────┘
```

### 核心模块

| 模块 | 对应脑区 | 功能 |
|------|---------|------|
| `hippocampus.py` | 海马体 CA1-CA3 | 情景记忆编码、位置/时间细胞、时空索引 |
| `neocortex.py` | 新皮层（80%大脑体积） | 多模态分布式长期存储 |
| `prefrontal_cortex.py` | 前额叶皮层 | 工作记忆(7±2)、注意力控制、记忆提取控制 |
| `amygdala.py` | 杏仁核 | 情绪放大（编码效率提升100倍）、闪光灯记忆 |
| `basal_ganglia.py` | 基底神经节+小脑 | 习惯形成、程序性记忆、互动模式自动化 |
| `synaptic_matrix.py` | 突触网络 | 赫布可塑性、LTP/LTD、连接矩阵 |
| `consolidation.py` | 睡眠巩固机制 | NREM/REM模拟、海马→新皮层转移 |
| `microglia.py` | 小胶质细胞 | 智能遗忘、突触修剪、遗忘曲线 |

### 关键机制

- **赫布定律**: "一起放电的神经元，连接在一起"
- **LTP长时程增强**: NMDA受体激活 → Ca²⁺内流 → AMPA增加 → 突触增强
- **记忆重构**: 每次回忆都是再创作，不是精确回放
- **主动遗忘**: 小胶质细胞吞噬弱连接，为新记忆腾出空间
- **睡眠巩固**: 模拟NREM尖波涟漪，海马→新皮层记忆转移

## 特性

- **四种角色类型**: 伙伴(partner)、朋友(friend)、恋人(lover)、家人(family)
- **20种微妙情感**: joy/sadness/anger/fear/love/jealousy/gratitude等
- **本地部署**: 完全在本地运行，保护隐私
- **API接入**: 支持OpenAI、智谱、通义千问等API
- **自主训练角色**: 支持对话数据训练
- **独立思考**: 可观察世界并产生自发的想法和感受
- **记忆重构**: 回忆是重构而非精确回放
- **硬件集成**: 支持摄像头，像人类一样观察世界

## 快速开始

### 安装

```bash
pip install -r requirements.txt
```

### 交互模式

```bash
python main.py --name 小明 --role friend
```

交互命令：
```
/think <内容>   - 让角色独立思考
/observe <内容> - 让角色观察世界
/reflect <主题> - 让角色回忆过去
/emotion        - 查看情感状态
/memory         - 查看记忆系统状态
/brain          - 查看完整大脑状态
/consolidate    - 触发记忆巩固(模拟睡眠)
/forget         - 触发主动遗忘修剪
/focus <主题>   - 设置注意力焦点
```

### API服务器模式

```bash
python main.py --mode server
```

## 使用示例

```python
from src.core.companion import Companion
from src.core.personality import Personality, RoleType

companion = Companion(
    name="小爱",
    role_type=RoleType.LOVER,
    personality=Personality(
        openness=0.8, conscientiousness=0.7,
        extraversion=0.6, agreeableness=0.7,
        neuroticism=0.4
    )
)

# 对话交互
response = companion.chat("今天工作好累啊...")

# 查看完整大脑状态
stats = companion.brain.get_full_stats()
print(f"海马体索引: {stats['hippocampus']['total_indices']}")
print(f"杏仁核闪光灯记忆: {stats['amygdala']['flashbulb_memories']}")

# 独立思考
thought = companion.think("窗外的雨一直下个不停")

# 观察世界
observation = companion.observe("我看到你在揉眼睛，好像很疲惫")

# 回忆过去
memory = companion.reflect_on_past("我们第一次见面")

# 保存/加载记忆
companion.save()
companion.load()
```

## 项目结构

```
virtual-companion/
├── src/
│   ├── core/               # 核心系统
│   │   ├── companion.py    # 陪伴伙伴主类
│   │   ├── personality.py  # 大五人格系统
│   │   └── memory.py       # (旧版，保留兼容)
│   ├── memory/             # 类人脑记忆系统
│   │   ├── memory_system.py    # 统一记忆协调器
│   │   ├── synaptic_matrix.py  # 突触可塑性基础设施
│   │   ├── hippocampus.py      # 海马体：情景索引
│   │   ├── neocortex.py        # 新皮层：分布式存储
│   │   ├── prefrontal_cortex.py# 前额叶：工作记忆
│   │   ├── amygdala.py         # 杏仁核：情绪放大器
│   │   ├── basal_ganglia.py    # 基底神经节：习惯
│   │   ├── consolidation.py    # 睡眠巩固引擎
│   │   └── microglia.py        # 主动遗忘
│   ├── emotion/            # 情感系统
│   │   ├── emotion_engine.py   # 20种情感引擎
│   │   └── emotion_types.py    # 情感类型定义
│   ├── ai/                 # AI模块
│   │   ├── llm.py          # LLM接口(API+本地)
│   │   └── trainer.py      # 角色训练器
│   ├── hardware/           # 硬件接口
│   │   ├── camera.py       # 摄像头
│   │   └── perception.py   # 感知系统
│   └── api/                # REST API
│       └── server.py       # FastAPI服务器
├── config/                 # 配置文件
├── data/                   # 数据存储
│   ├── models/             # 训练模型
│   └── memories/           # 记忆数据
├── tests/                  # 测试
└── docs/                   # 文档
```

## 人脑vs AI记忆对比

| 维度 | 人脑记忆 | 本系统 |
|------|---------|--------|
| 存储本质 | 动态突触连接强度 | SynapticMatrix + 赫布可塑性 |
| 记忆特性 | 每次回忆都被修改 | 记忆重构而非精确回放 |
| 联想能力 | 跨时间跨感官自发联想 | 海马CA3 + 突触扩散激活 |
| 情感影响 | 情绪决定强度和优先级 | 杏仁核编码放大 + 闪光灯机制 |
| 遗忘机制 | 主动+被动，智能筛选 | 小胶质细胞智能修剪 |
| 容量效率 | 有限但极致压缩 | 遗忘曲线 + 间隔重复 |

## 配置说明

详见 [配置文档](docs/configuration.md)

## 许可证

MIT License