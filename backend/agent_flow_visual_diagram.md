# Agent决策流程可视化图表

## 🎯 核心决策流程图

```mermaid
graph TD
    A[📅 任务调度触发] --> B{🔍 Agent状态检查}
    
    B -->|❌ 非活跃状态| C[⏭️ 跳过执行]
    B -->|✅ 活跃状态| D[📊 加载Agent & Portfolio数据]
    
    D --> E[🔌 MCP集成准备]
    E --> F{🎯 智能占位符检测}
    
    F -->|📍 发现MCP占位符| G[🤖 智能MCP调用<br/>call_smart_mcp_for_placeholders]
    F -->|❌ 无MCP占位符| H[⚙️ 传统MCP调用<br/>call_mcp_tools_for_agent]
    
    G --> I{📋 数据库映射检查}
    I -->|✅ 有映射配置| J[🔧 调用映射的MCP工具]
    I -->|❌ 无映射配置| K[⚠️ 返回空结果并记录警告]
    
    H --> L[📡 调用传统MCP工具]
    
    J --> M[💾 Redis缓存存储]
    L --> M
    
    M --> N[📝 格式化MCP数据]
    K --> O[📝 记录警告日志]
    
    N --> P[🧠 构建提示词上下文]
    O --> P
    
    P --> Q[📋 渲染模板提示词]
    Q --> LLM[🤖 调用LLM<br/>OpenAI GPT-4]
    
    LLM --> R[📤 接收LLM响应]
    R --> S[🔍 解析决策结果]
    S --> T{✅ 决策验证}
    
    T -->|❌ 验证失败| U[❌ 记录验证错误]
    T -->|✅ 验证成功| V[💾 保存决策到数据库]
    
    V --> W[📋 执行交易订单]
    W --> X[📈 更新持仓状态]
    X --> Y[📝 记录决策日志]
    
    U --> Y
    C --> Z[📝 记录跳过日志]
    
    style A fill:#e1f5fe
    style G fill:#f3e5f5
    style H fill:#fff3e0
    style LLM fill:#e8f5e8
    style V fill:#fff8e1
    style Y fill:#f1f8e9
```

## 🔄 MCP数据获取详细流程

```mermaid
sequenceDiagram
    participant Agent as Agent Manager
    participant MCP as MCP Integration
    participant DB as Database
    participant Redis as Redis Cache
    participant Tushare as Tushare API

    Agent->>MCP: call_smart_mcp_for_placeholders()
    
    MCP->>Redis: 获取占位符映射缓存
    alt 缓存命中
        Redis-->>MCP: 返回映射数据
    else 缓存未命中
        MCP->>DB: 查询 mcp_tools.placeholder_mappings
        DB-->>MCP: 返回映射关系
        MCP->>Redis: 设置缓存(TTL: 1小时)
    end
    
    loop 每个占位符
        MCP->>Tushare: 调用对应的MCP工具
        Tushare-->>MCP: 返回市场数据
        MCP->>Redis: 缓存获取的数据
    end
    
    MCP-->>Agent: 返回格式化的MCP数据
```

## 📅 调度与触发机制

### 调度器触发流程
```mermaid
graph LR
    A[Scheduler定时任务] --> B{检查交易日}
    B -->|❌ 非交易日| C[跳过所有Agent]
    B -->|✅ 交易日| D{检查交易时间}
    
    D -->|❌ 非交易时间| E[等待下次触发]
    D -->|✅ 交易时间| F[创建系统任务]
    
    F --> G[TaskExecutor接收任务]
    G --> H[分发到具体执行器]
    
    H --> I[执行Agent决策]
```

### 手动触发流程
```mermaid
sequenceDiagram
    participant User as 用户
    participant API as API层
    participant Manager as Agent Manager
    participant Lock as 分布式锁
    participant Executor as Task Executor

    User->>API: 触发Agent决策
    API->>Manager: trigger_agent_decision()
    Manager->>Lock: 获取分布式锁
    alt 获取锁成功
        Lock-->>Manager: 返回锁
        Manager->>Executor: 执行决策任务
        Executor-->>Manager: 返回执行结果
        Manager->>Lock: 释放分布式锁
        Manager-->>API: 返回决策结果
        API-->>User: 返回成功响应
    else 获取锁失败
        Lock-->>Manager: 锁已被占用
        Manager-->>API: 返回忙碌错误
        API-->>User: 返回忙碌响应
    end
```

## 🏗️ 数据流架构图

### Agent决策数据流
```mermaid
graph TB
    subgraph "📊 数据源层"
        A1[Tushare API]
        A2[数据库 MySQL]
        A3[Redis缓存]
    end
    
    subgraph "🔧 处理层"
        B1[MCP集成服务]
        B2[Agent管理器]
        B3[LLM客户端]
        B4[决策解析器]
    end
    
    subgraph "🎯 执行层"
        C1[交易执行器]
        C2[订单处理器]
        C3[风险控制器]
    end
    
    subgraph "📝 存储层"
        D1[决策日志]
        D2[交易记录]
        D3[性能指标]
    end
    
    A1 --> B1
    A2 --> B2
    A3 --> B1
    B1 --> B2
    B2 --> B3
    B3 --> B4
    B4 --> C1
    C1 --> C2
    C2 --> C3
    C1 --> D1
    C2 --> D2
    C3 --> D3
```

## 🔄 错误处理与回退机制

### 错误处理流程
```mermaid
graph TD
    A[开始执行] --> B{执行阶段检查}
    
    B -->|Agent状态异常| C[返回状态错误]
    B -->|LLM客户端缺失| D[返回配置错误]
    
    B -->|MCP集成检查| E{ MCP调用}
    
    E -->|智能调用成功| F[使用智能数据]
    E -->|智能调用失败| G[回退到传统调用]
    E -->|传统调用成功| H[使用传统数据]
    E -->|传统调用失败| I[记录MCP错误]
    
    F --> J[继续决策流程]
    G --> H
    H --> J
    I --> J
    
    J --> K{LLM调用}
    K -->|调用成功| L[解析决策]
    K -->|调用失败| M[返回LLM错误]
    
    L --> N{决策验证}
    N -->|验证通过| O[保存执行]
    N -->|验证失败| P[返回验证错误]
    
    O --> Q[执行成功]
    C --> R[记录错误日志]
    D --> R
    M --> R
    P --> R
    Q --> S[记录成功日志]
    
    style C fill:#ffebee
    style D fill:#ffebee
    style M fill:#ffebee
    style P fill:#ffebee
    style Q fill:#e8f5e8
```

## 📈 性能监控指标

### 实时监控面板
```mermaid
graph TB
    subgraph "⚡ 性能指标"
        A1[决策执行时间]
        A2[MCP调用耗时]
        A3[LLM响应时间]
        A4[缓存命中率]
    end
    
    subgraph "📊 业务指标"
        B1[决策成功率]
        B2[Agent收益率]
        B3[交易频次]
        B4[风险控制率]
    end
    
    subgraph "🔧 系统指标"
        C1[并发Agent数]
        C2[内存使用率]
        C3[数据库连接数]
        C4[Redis使用情况]
    end
    
    A1 --> D1[📈 监控仪表板]
    A2 --> D1
    A3 --> D1
    A4 --> D1
    
    B1 --> D2[📊 业务仪表板]
    B2 --> D2
    B3 --> D2
    B4 --> D2
    
    C1 --> D3[⚙️ 系统仪表板]
    C2 --> D3
    C3 --> D3
    C4 --> D3
```

## 🎯 关键配置参数

### Agent配置示例
```json
{
  "agent_id": "agent_001",
  "name": "量化交易助手",
  "status": "ACTIVE",
  "template_id": "trading_template_v1",
  "llm_model": "gpt-4",
  "initial_cash": 20000.00,
  "mcp_enabled": true,
  "schedule_config": {
    "type": "daily",
    "time": "09:30",
    "trading_days_only": true
  },
  "risk_config": {
    "max_position_ratio": 0.3,
    "stop_loss_ratio": 0.1,
    "max_daily_trades": 5
  }
}
```

### 系统配置参数
```yaml
# MCP配置
MCP_TIMEOUT: 30.0          # MCP调用超时时间(秒)
MCP_CACHE_TTL: 3600        # MCP数据缓存TTL(秒)

# LLM配置
LLM_TIMEOUT: 120.0         # LLM调用超时时间(秒)
LLM_MODEL_DEFAULT: "gpt-4" # 默认LLM模型

# 交易时间配置
TRADING_START: "09:20"     # 交易开始时间
TRADING_END: "15:05"       # 交易结束时间
TRADING_DAYS: [1,2,3,4,5]  # 交易日(周一到周五)

# 缓存配置
REDIS_HOST: "localhost"
REDIS_PORT: 6379
REDIS_DB: 0

# 数据库配置
DATABASE_URL: "mysql+pymysql://..."
```

## 📋 决策日志示例

### 完整决策日志
```json
{
  "log_id": "log_20240117_001",
  "agent_id": "agent_001",
  "started_at": "2024-01-17T09:30:00+08:00",
  "completed_at": "2024-01-17T09:31:45+08:00",
  "duration_ms": 105000,
  "status": "success",
  "execution_summary": {
    "mcp_calls": 3,
    "mcp_success": 2,
    "mcp_failed": 1,
    "decisions_generated": 2,
    "decisions_validated": 2,
    "orders_executed": 1
  },
  "data_sources": {
    "market_data": "MCP智能调用",
    "financial_data": "数据库",
    "portfolio_data": "数据库"
  },
  "performance_metrics": {
    "llm_response_time": "2.3s",
    "mcp_total_time": "1.8s",
    "cache_hit_rate": "85%"
  }
}
```

---

**图表总结**: 这套可视化流程图清晰地展示了AI量化交易Agent的完整决策流程，从触发机制、数据获取、MCP集成、LLM推理到决策验证和执行的每个环节。特别突出了智能占位符调用的数据库动态映射机制，以及完善的错误处理和性能监控体系。