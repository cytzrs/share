# AI量化交易Agent决策流程总结

## 📊 Agent决策流程概览

### 🔄 核心流程图

```mermaid
flowchart TD
    A[任务调度触发] --> B{检查Agent状态}
    B -->|非活跃| C[跳过执行]
    B -->|活跃| D[加载Agent和Portfolio数据]
    
    D --> E[MCP集成数据获取]
    E --> F{智能占位符调用}
    F -->|检测到MCP占位符| G[call_smart_mcp_for_placeholders]
    F -->|无占位符| H[传统MCP调用]
    
    G --> I[MCP数据缓存]
    H --> I
    
    I --> J[构建提示词上下文]
    J --> K[渲染模板提示词]
    K --> L[调用LLM获取决策]
    
    L --> M[解析决策结果]
    M --> N{决策验证}
    N -->|验证失败| O[记录错误]
    N -->|验证成功| P[保存决策到数据库]
    
    P --> Q[执行交易订单]
    Q --> R[更新持仓状态]
    R --> S[记录决策日志]
    
    O --> S
    C --> T[记录跳过日志]
    
    style A fill:#e1f5fe
    style E fill:#fff3e0
    style G fill:#f3e5f5
    style L fill:#e8f5e8
    style P fill:#fff8e1
```

## 🔍 详细流程步骤

### 1. 触发阶段 (Task Trigger)
- **调度器触发**: 通过`Scheduler`按计划触发
- **手动触发**: API调用`trigger_agent_decision`
- **任务执行器**: `TaskExecutor.execute_task()`

### 2. 准备阶段 (Preparation)
```python
# 检查Agent状态
if agent.status != AgentStatus.ACTIVE:
    return DecisionResult(success=False, error_message=f"Agent状态不是活跃: {agent.status}")

# 检查LLM客户端
if self.llm_client is None:
    return DecisionResult(success=False, error_message="LLM客户端未配置")
```

### 3. 数据收集阶段 (Data Collection)

#### 3.1 MCP集成数据获取
```python
# 检查Agent是否启用MCP
agent_mcp_enabled = (
    getattr(agent, "mcp_enabled", True)
    or getattr(agent, "use_mcp_integration", True)
    or getattr(agent, "enable_mcp", True)
)

if self.mcp_integration and agent_mcp_enabled:
    # 智能占位符调用
    smart_mcp_result = await self.mcp_integration.call_smart_mcp_for_placeholders(
        agent_id=agent.agent_id,
        placeholders=mcp_placeholders,  # 从模板提取的占位符
        context_data={...}
    )
```

#### 3.2 占位符检测逻辑
```python
# 从模板中提取占位符
placeholder_pattern = r"\{\{([^}]+)\}\}"
mcp_placeholders = []
for match in re.finditer(placeholder_pattern, template_content):
    placeholder = match.group(1)
    if any(keyword in placeholder.lower() for keyword in [
        "market_overview", "hot_stocks", "positions_quotes", 
        "financial_data", "tech_indicators", "news_sentiment"
    ]):
        mcp_placeholders.append(f"{{{{{placeholder}}}}}")
```

### 4. MCP数据处理阶段 (MCP Data Processing)

#### 4.1 数据库动态映射
- **完全依赖数据库**: 占位符映射从`mcp_tools.placeholder_mappings`字段获取
- **无硬编码**: 移除所有硬编码映射字典
- **缓存机制**: 1小时TTL的Redis缓存

#### 4.2 智能调用 vs 传统调用
```python
# 智能调用（优先级）
if smart_mcp_result.get("success") and smart_mcp_result.get("data"):
    mcp_integration_results = format_smart_mcp_data(smart_mcp_result)
else:
    # 传统调用（回退）
    mcp_results = await self.mcp_integration.call_mcp_tools_for_agent(...)
    mcp_integration_results = self.mcp_integration.format_mcp_results_for_agent(mcp_results)
```

### 5. 提示词构建阶段 (Prompt Construction)

#### 5.1 上下文数据准备
```python
context = PromptContext(
    current_market=market_data,
    financial_data=financial_data,
    portfolio_status=self._portfolio_to_dict(portfolio),
    sentiment_score=sentiment_score,
    # 扩展字段
    cash=cash,
    market_value=market_value,
    total_assets=total_assets,
    return_rate=return_rate,
    positions=positions_list,
    # 系统时间
    current_time=datetime.now(CHINA_TZ).strftime("%H:%M:%S"),
    current_date=datetime.now(CHINA_TZ).strftime("%Y-%m-%d"),
    # MCP数据
    mcp_integration_results=mcp_integration_results,
)
```

#### 5.2 模板渲染
```python
if agent.template_id:
    prompt = self.prompt_manager.render(agent.template_id, context)
else:
    prompt = self._build_default_prompt(context)
```

### 6. LLM调用阶段 (LLM Inference)
```python
response = await self.llm_client.chat_simple(
    prompt=prompt,
    model=agent.llm_model,  # 如 "gpt-4"
)
```

### 7. 决策解析阶段 (Decision Parsing)
```python
# 支持多决策解析
decisions = self.decision_parser.parse_decisions(response)
if not decisions:
    return DecisionResult(success=False, error_message="无法解析LLM响应")
```

### 8. 决策验证阶段 (Decision Validation)
```python
valid_decisions = []
for decision in decisions:
    validation = self.decision_parser.validate_decision(
        decision,
        portfolio=portfolio,
    )
    if validation.is_valid:
        valid_decisions.append(decision)
```

### 9. 结果处理阶段 (Result Processing)
```python
result = DecisionResult(
    success=True,
    decision=valid_decisions[0],  # 兼容旧代码
    decisions=valid_decisions,    # 所有有效决策
    validation_result=ValidationResult(is_valid=True),
    raw_response=response,
)
```

## 🔄 关键流程变体

### MCP集成流程变体

```mermaid
flowchart LR
    A[开始MCP调用] --> B{智能占位符检测}
    B -->|发现占位符| C[call_smart_mcp_for_placeholders]
    B -->|无占位符| D[call_mcp_tools_for_agent]
    
    C --> E{数据库映射检查}
    E -->|有映射| F[调用映射的工具]
    E -->|无映射| G[返回空结果]
    
    D --> H[传统MCP工具调用]
    
    F --> I[缓存数据到Redis]
    H --> I
    
    I --> J[格式化Agent可读数据]
    G --> K[记录警告日志]
    
    J --> L[MCP集成完成]
    K --> L
```

## 📊 性能优化点

### 1. 缓存策略
- **占位符映射缓存**: 1小时TTL
- **MCP数据缓存**: 根据数据类型智能选择缓存策略
- **Agent数据缓存**: 决策期间内存缓存

### 2. 错误处理
- **超时保护**: MCP调用30秒超时
- **优雅降级**: 智能调用失败时回退到传统调用
- **错误日志**: 详细记录每个阶段的错误信息

### 3. 并发控制
- **分布式锁**: 防止同一Agent并发决策
- **任务队列**: 任务执行器的队列管理

## 🛠️ 核心技术栈

### 后端组件
- **Agent管理器**: `ModelAgentManager`
- **MCP集成**: `MCPAgentIntegration`
- **提示词管理**: `PromptManager`
- **LLM客户端**: `LLMClient`
- **决策解析**: `DecisionParser`
- **任务执行**: `TaskExecutor`

### 数据存储
- **数据库**: MySQL (Agent, Portfolio, Decision数据)
- **缓存**: Redis (MCP数据缓存)
- **日志**: 数据库 (执行日志)

### 外部集成
- **MCP服务**: 动态获取市场数据
- **LLM服务**: OpenAI GPT-4
- **数据源**: Tushare等金融数据API

## 📈 监控指标

### 执行指标
- **决策成功率**: 验证通过率
- **MCP调用成功率**: 智能调用 vs 传统调用
- **执行时间**: 每个阶段的耗时
- **缓存命中率**: Redis缓存使用效果

### 业务指标
- **Agent收益率**: 资金回报率
- **交易频次**: 决策生成频率
- **持仓分布**: 股票持仓分散度
- **风险控制**: 验证失败率

## 🔧 配置管理

### Agent配置
```python
@dataclass
class AgentConfig:
    name: str
    initial_cash: Decimal = Decimal("20000.00")
    template_id: Optional[str] = None
    llm_model: str = "gpt-4"
    schedule_type: str = "daily"
    mcp_enabled: bool = True
```

### 系统配置
```python
# settings.py
MCP_TIMEOUT = 30.0  # MCP调用超时
CACHE_TTL = 3600    # 缓存TTL
TRADING_HOURS = {...}  # 交易时间配置
```

---

**总结**: AI量化交易Agent决策流程是一个复杂的多阶段系统，核心是数据驱动的智能决策生成，通过MCP集成获取实时市场数据，结合LLM生成交易决策，并进行严格验证后执行。整个流程注重性能优化、错误处理和可扩展性。