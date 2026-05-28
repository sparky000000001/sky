# Virtual Companion - 虚拟陪伴伙伴

一个开源的虚拟陪伴伙伴系统，支持本地部署、自主训练角色、API接入，以及硬件系统集成。

## 特性

- **多种角色类型**: 伙伴、朋友、恋人、家人
- **本地部署**: 完全在本地运行，保护隐私
- **自主训练**: 用户可以训练和定制自己的角色
- **API接入**: 支持接入各种大语言模型API
- **复杂情感系统**: 产生多种微妙复杂的情感
- **独立思考**: 有自己的见解，不会一味迎合用户
- **硬件集成**: 支持摄像头等硬件，像人类一样观察世界

## 快速开始

### 环境要求

- Python 3.10+
- 可选：GPU支持（用于本地模型推理）

### 安装

```bash
# 克隆项目
git clone https://gitee.com/your-username/virtual-companion.git
cd virtual-companion

# 安装依赖
pip install -r requirements.txt

# 运行
python main.py
```

### 配置

复制 `config.example.yaml` 为 `config.yaml` 并修改配置：

```bash
cp config.example.yaml config.yaml
```

## 项目结构

```
virtual-companion/
├── src/
│   ├── core/              # 核心系统
│   │   ├── companion.py   # 陪伴伙伴主类
│   │   ├── personality.py # 人格系统
│   │   └── memory.py      # 记忆系统
│   ├── emotion/           # 情感系统
│   │   ├── emotion_engine.py
│   │   └── emotion_types.py
│   ├── ai/                # AI模块
│   │   ├── llm.py         # 大语言模型接口
│   │   └── trainer.py     # 角色训练器
│   ├── hardware/          # 硬件接口
│   │   ├── camera.py      # 摄像头
│   │   └── sensor.py      # 传感器
│   └── api/               # API接口
│       └── server.py      # Web API服务器
├── config/                # 配置文件
├── data/                  # 数据存储
│   ├── models/            # 训练模型
│   └── memories/          # 记忆数据
├── tests/                 # 测试
└── docs/                  # 文档
```

## 使用示例

### 创建角色

```python
from src.core.companion import Companion

# 创建一个朋友角色
friend = Companion(
    name="小明",
    role_type="friend",
    personality={
        "openness": 0.8,
        "conscientiousness": 0.7,
        "extraversion": 0.6,
        "agreeableness": 0.5,
        "neuroticism": 0.3
    }
)

# 交互
response = friend.chat("你好，今天过得怎么样？")
print(response)
```

### 训练角色

```python
from src.ai.trainer import RoleTrainer

trainer = RoleTrainer(companion=friend)

# 使用对话数据训练
trainer.train_from_conversations("data/conversations.json")

# 保存模型
trainer.save_model("data/models/friend_v1.pkl")
```

## 配置说明

详见 [配置文档](docs/configuration.md)

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

MIT License
