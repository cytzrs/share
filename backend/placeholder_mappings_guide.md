# 占位符到MCP工具映射 - 数据库动态获取指南

## 概述

本功能实现了占位符到MCP工具的动态映射从数据库`mcp_tools`表获取，替代了硬编码的映射关系。

## 功能特点

1. **动态配置**: 占位符映射关系存储在数据库中，可动态修改
2. **缓存机制**: 支持缓存映射关系，提高性能
3. **向后兼容**: 数据库获取失败时自动回退到默认映射
4. **灵活扩展**: 支持新占位符和工具的添加

## 数据库表结构

### mcp_tools表新增字段

```sql
ALTER TABLE mcp_tools ADD COLUMN placeholder_mappings JSON;
```

### 字段说明

- `placeholder_mappings`: JSON格式存储占位符到工具的映射关系
- 例如：
```json
{
  "market_overview": {
    "tool": "get_index_daily",
    "description": "大盘指数数据"
  },
  "hot_stocks": {
    "tool": "get_stock_basic_info",
    "description": "热门股票数据"
  }
}
```

## 核心组件

### 1. 数据模型更新 (app/db/models.py)

```python
class MCPToolModel(Base):
    """MCP工具定义表"""

    __tablename__ = "mcp_tools"

    # ... 其他字段 ...
    
    # 新增占位符映射字段
    placeholder_mappings = Column(JSON, nullable=True)
    
    # ... 其他字段 ...
```

### 2. MCPRepository新增方法 (app/db/mcp_repository.py)

```python
def get_all_placeholder_mappings(self) -> List[Dict[str, Any]]:
    """获取所有占位符到工具的映射关系"""
    # 查询逻辑...

def update_tool_placeholder_mappings(self, tool_id: int, mappings: Dict[str, Any]) -> bool:
    """更新工具的占位符映射关系"""
    # 更新逻辑...

def bulk_update_placeholder_mappings(self, mappings_dict: Dict[str, Dict[str, Any]]) -> Dict[str, bool]:
    """批量更新占位符映射关系"""
    # 批量更新逻辑...
```

### 3. MCP集成服务更新 (app/services/mcp_temp.py)

```python
async def get_placeholder_mappings_from_db(self, db: Session) -> Dict[str, Dict[str, Any]]:
    """从数据库获取占位符到MCP工具的映射关系"""
    # 1. 先从缓存获取
    # 2. 缓存未命中时从数据库获取
    # 3. 数据库获取失败时回退到默认映射
```

## 使用方法

### 1. 设置占位符映射

#### 通过数据库直接设置
```sql
UPDATE mcp_tools 
SET placeholder_mappings = '{
  "market_overview": {
    "tool": "get_index_daily",
    "description": "大盘指数数据"
  }
}' 
WHERE tool_id = 1;
```

#### 通过API设置
```python
# 使用MCPRepository
mcp_repo = MCPRepository(db)
mappings = {
    "market_overview": {
        "tool": "get_index_daily",
        "description": "大盘指数数据"
    }
}
success = mcp_repo.update_tool_placeholder_mappings(tool_id, mappings)
```

### 2. 使用动态映射

```python
# 在MCPAgentIntegration中
async def call_smart_mcp_for_placeholders(self, agent_id, placeholders, context_data):
    # 从数据库获取占位符映射
    placeholder_mappings = await self.get_placeholder_mappings_from_db(self.db)
    
    # 处理占位符
    for placeholder in placeholders:
        placeholder_name = placeholder.replace("{{", "").replace("}}", "")
        if placeholder_name in placeholder_mappings:
            tool_info = placeholder_mappings[placeholder_name]
            # 调用相应的MCP工具
```

## 缓存策略

### 缓存键
- `mcp:placeholder_mappings`

### 缓存TTL
- 1小时 (3600秒)

### 缓存更新条件
1. 缓存过期
2. 手动清除缓存

### 清除缓存
```python
# 清除占位符映射缓存
cache_service.delete("mcp:placeholder_mappings")
```

## 默认映射后备

如果数据库获取映射失败，系统会自动回退到默认映射：

```python
default_mappings = {
    "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
    "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
    "positions_quotes": {"tool": "get_daily_data", "description": "持仓股票行情"},
    # ... 更多默认映射
}
```

## 测试验证

### 运行测试
```bash
cd /home/studio/adht/share/backend
python test_placeholder_mappings.py
```

### 测试内容
1. Repository占位符映射功能
2. 缓存功能
3. 集成功能

## 数据库迁移

迁移文件: `/home/studio/adht/share/backend/migrations/003_add_placeholder_mappings.sql`

```sql
-- 添加占位符映射字段
ALTER TABLE mcp_tools ADD COLUMN placeholder_mappings JSON;

-- 添加注释
COMMENT ON COLUMN mcp_tools.placeholder_mappings IS '占位符到工具的映射关系，JSON格式存储';
```

## 性能优化

1. **缓存机制**: 减少数据库查询频率
2. **批量操作**: 支持批量更新映射关系
3. **智能回退**: 数据库失败时快速回退到默认值

## 错误处理

1. **数据库连接失败**: 使用默认映射
2. **JSON解析错误**: 跳过该映射记录
3. **缓存设置失败**: 继续使用数据库数据

## 扩展建议

1. **映射关系验证**: 添加JSON Schema验证
2. **映射关系版本控制**: 支持映射关系的版本管理
3. **动态映射热更新**: 支持运行时更新映射关系
4. **映射关系审计**: 记录映射关系变更历史

## 兼容性说明

- **向后兼容**: 现有硬编码映射自动迁移到数据库
- **平滑升级**: 无需修改现有调用代码
- **可选启用**: 可选择启用或禁用动态映射功能

---

**注意**: 该功能需要数据库支持JSON字段类型。对于不支持的数据库，可考虑使用TEXT字段存储JSON字符串。