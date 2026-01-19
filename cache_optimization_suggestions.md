# Redis MCP缓存优化建议

## 当前缓存设计分析

### ✅ 正确的设计
```python
# Agent特定缓存（正确）
def get_mcp_data(agent_id, placeholder):
    key = f"mcp:{agent_id}:{placeholder}"

# 全局共享缓存（合理）
def get_mcp_servers():
    key = "mcp:server:list"

def get_mcp_tools(server_name):
    key = f"mcp:tools:{server_name}"
```

## 🎯 缓存策略优化建议

### 方案1：分层缓存策略

#### 1. 全局共享层（所有Agent共享）
- **市场概况数据**：`mcp:global:market_overview`
- **指数数据**：`mcp:global:index_daily`
- **板块资金流向**：`mcp:global:sector_flow`
- **市场情绪**：`mcp:global:sentiment`

#### 2. Agent特定层（按Agent区分）
- **个股数据**：`mcp:{agent_id}:stock_{code}`
- **技术指标**：`mcp:{agent_id}:tech_{code}`
- **基本面数据**：`mcp:{agent_id}:fundamental_{code}`

### 方案2：智能缓存键设计

```python
# 缓存键命名规范
class MCP_CACHE_PREFIXES:
    # 全局共享数据
    GLOBAL = "mcp:global:"
    # Agent特定数据
    AGENT = "mcp:agent:"
    # 工具特定数据（按服务名）
    TOOL = "mcp:tool:"

# 示例使用
def get_global_market_data() -> str:
    return f"{MCP_CACHE_PREFIXES.GLOBAL}market_overview"

def get_agent_stock_data(agent_id: str, stock_code: str) -> str:
    return f"{MCP_CACHE_PREFIXES.AGENT}{agent_id}:stock_{stock_code}"

def get_tool_data(tool_name: str) -> str:
    return f"{MCP_CACHE_PREFIXES.TOOL}{tool_name}"
```

## 📊 建议的数据共享分类

### 应该全局共享的数据
1. **市场基础数据**：
   - 大盘指数（上证、深证、创业板）
   - 板块资金流向排行
   - 市场整体情绪指标

2. **技术指标数据**：
   - 主要指数的技术指标
   - 市场整体的KDJ、MACD等

3. **新闻舆情数据**：
   - 市场重大新闻
   - 政策公告

### 应该Agent特定的数据
1. **个股数据**：
   - 具体股票的行情数据
   - 个股基本面分析
   - 个股相关新闻

2. **决策数据**：
   - Agent的持仓信息
   - Agent的历史交易记录
   - Agent的个性化设置

## 🔧 实现建议

### 1. 修改缓存方法
```python
def get_mcp_global_data(placeholder: str) -> Optional[Any]:
    """获取全局MCP数据缓存"""
    key = f"{CacheKeys.MCP_DATA_GLOBAL}{placeholder}"
    return self.get_json(key)

def set_mcp_global_data(placeholder: str, data: Any) -> bool:
    """设置全局MCP数据缓存"""
    key = f"{CacheKeys.MCP_DATA_GLOBAL}{placeholder}"
    ttl = CacheTTL.MCP_GLOBAL_DATA  # 更长的TTL
    return self.set_json(key, data, ttl)
```

### 2. 数据源区分
在MCP服务中根据数据性质决定缓存策略：
```python
# 在MCP数据获取时
if data_type in ["market_overview", "index_daily", "sector_flow"]:
    # 全局共享
    cache_service.set_mcp_global_data(placeholder_name, data)
else:
    # Agent特定
    cache_service.set_mcp_data(agent_id, placeholder_name, data)
```

## 🚀 预期效果

1. **性能提升**：减少重复的全局数据查询
2. **资源节约**：降低数据库压力
3. **数据一致性**：确保所有Agent使用相同的市场基础数据
4. **隔离保持**：保持Agent间的决策数据隔离

## 📝 实施步骤

1. 识别可以全局共享的数据类型
2. 添加全局缓存方法
3. 修改MCP数据获取逻辑
4. 配置适当的TTL策略
5. 监控系统性能和效果