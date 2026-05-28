# 配置文档

## 配置文件说明

项目使用 `config.yaml` 进行配置，首次运行时请复制 `config.example.yaml` 为 `config.yaml`：

```bash
cp config.example.yaml config.yaml
```

## 配置项详解

### 应用配置 (app)

```yaml
app:
  name: "Virtual Companion"  # 应用名称
  version: "0.1.0"           # 版本号
  debug: false               # 是否开启调试模式
```

### AI模型配置 (ai)

#### API模式

```yaml
ai:
  mode: "api"  # 使用API模式
  
  api:
    provider: "openai"        # API提供商: openai, zhipu, qwen等
    api_key: "your-api-key"   # API密钥
    base_url: "https://api.openai.com/v1"  # API基础URL
    model: "gpt-4"            # 模型名称
    temperature: 0.8          # 创造性 (0-1，越高越有创意)
    max_tokens: 2000          # 最大回复长度
```

**支持的API提供商：**
- OpenAI: `https://api.openai.com/v1`
- 智谱AI: `https://open.bigmodel.cn/api/paas/v4`
- 通义千问: `https://dashscope.aliyuncs.com/compatible-mode/v1`
- 其他兼容OpenAI格式的API

#### 本地模型模式

```yaml
ai:
  mode: "local"  # 使用本地模型
  
  local:
    model_path: "data/models/local_model"  # 模型路径
    device: "cpu"  # 运行设备: cpu 或 cuda
```

### 角色配置 (companion)

```yaml
companion:
  default_role: "friend"  # 默认角色类型
  
  # 大五人格配置
  personality:
    openness: 0.7            # 开放性 (0-1)
    conscientiousness: 0.6   # 尽责性 (0-1)
    extraversion: 0.5        # 外向性 (0-1)
    agreeableness: 0.5       # 宜人性 (0-1)
    neuroticism: 0.3         # 神经质 (0-1)
  
  # 情感系统配置
  emotion:
    enabled: true           # 是否启用情感系统
    intensity: 0.7          # 情感强度 (0-1)
    decay_rate: 0.1         # 情感衰减速率
```

**角色类型：**
- `friend`: 朋友
- `partner`: 伙伴
- `lover`: 恋人
- `family`: 家人

**人格特征说明：**
- **开放性**: 高值表示富有想象力和创造力，低值表示务实和传统
- **尽责性**: 高值表示有条理和负责任，低值表示随性和灵活
- **外向性**: 高值表示外向和热情，低值表示内向和安静
- **宜人性**: 高值表示友善和同情心，低值表示直接和挑战性
- **神经质**: 高值表示情绪敏感，低值表示情绪稳定

### 记忆系统配置 (memory)

```yaml
memory:
  enabled: true
  storage_path: "data/memories"  # 记忆存储路径
  max_history: 1000              # 最大历史消息数
  summary_interval: 50           # 每N条消息生成一次摘要
```

### 硬件配置 (hardware)

```yaml
hardware:
  camera:
    enabled: false        # 是否启用摄像头
    device_id: 0          # 设备ID
    fps: 30               # 帧率
    resolution: [640, 480]  # 分辨率
  
  microphone:
    enabled: false        # 是否启用麦克风
    sample_rate: 16000    # 采样率
```

### API服务器配置 (server)

```yaml
server:
  host: "0.0.0.0"        # 监听地址
  port: 8000             # 监听端口
  cors_origins: ["*"]    # 允许的跨域来源
```

## 环境变量

也可以通过环境变量覆盖配置：

```bash
# API密钥
export COMPANION_AI_API_KEY="your-api-key"

# 服务器端口
export COMPANION_SERVER_PORT=8000
```

## 示例配置

### 最小配置

```yaml
ai:
  mode: "api"
  api:
    api_key: "your-api-key"
    model: "gpt-4"
```

### 完整配置

参见 `config.example.yaml`
