# 提示词.md MCP能力替换总结

## 📅 更新时间
2026-01-19 16:35:00

## ✅ 更新完成

已将tushare MCP服务可提供的能力替换到提示词.md文件中。

---

## 🔄 主要更新内容

### 1. **新增MCP工具能力说明章节**（第6-27行）

在文件开头添加了完整的MCP工具映射表格：

```markdown
# 🤖 MCP工具能力说明

以下占位符数据通过 **tushare MCP服务** 实时获取，提供真实的A股市场数据：

| 占位符 | MCP工具 | 数据数据说明 |
|--------|---------|---------|
| `{{market_overview}}` | `get_index_daily` | 大盘指数数据（上证/深证/创业板日线行情） |
| `{{hot_stocks}}` | `get_daily_basic` | 热门股票数据（涨停、涨跌幅排行榜） |
| `{{positions_quotes}}` | `get_daily_data` | 持仓股票行情（当前持仓股票的实时行情） |
| `{{history_quotes}}` | `get_daily_data` | 历史K线数据（历史行情数据） |
| `{{tech_indicators}}` | `get_daily_basic` | 技术指标数据（MA/MACD/KDJ/RSI/BOLL等） |
| `{{financial_data}}` | `get_income_statement` | 财报数据（利润表等财务报告） |
| `{{financial_indicator}}` | `get_financial_indicators` | 财务指标（ROE/ROA/毛利率/净利率等） |
| `{{profit_data}}` | `get_income_statement` | 利润数据（营收/净利润/毛利等） |
| `{{balance_data}}` | `get_balance_sheet` | 资产负债数据（资产/负债/权益等） |
| `{{cashflow_data}}` | `get_cash_flow` | 现金流数据（经营/投资/筹资现金流） |
| `{{north_fund}}` | `get_hs_const` | 北向资金数据（沪股通/深股通流入数据） |
| `{{news_sentiment}}` | `get_news` | 新闻情绪数据（新闻资讯舆情分析） |

💡 **重要说明**: 这些数据是从tushare MCP服务器实时获取的真实市场数据，请充分信任并利用这些数据进行分析决策。
```

---

### 2. **市场数据章节更新**（第75-78行）

**更新前**:
```markdown
# 市场数据
- 热门股票: {{hot_stocks_quotes}}
- 历史K线: {{history_quotes}}
```

**更新后**:
```markdown
# 市场数据（🤖 来自tushare MCP实时数据）
- 热门股票: {{hot_stocks_quotes}}（通过get_daily_basic获取）
- 历史K线: {{history_quotes}}（通过get_daily_data获取）
- 大盘指数: {{market_overview}}（通过get_index_daily获取）
```

---

### 3. **技术指标章节更新**（第80-86行）

**更新前**:
```markdown
# 技术指标
- 综合指标: {{tech_indicators}}
- MA: {{ma_data}}
- MACD: {{macd_data}}
- KDJ: {{kdj_data}}
- RSI: {{rsi_data}}
- BOLL: {{boll_data}}
```

**更新后**:
```markdown
# 技术指标（🤖 来自tushare MCP实时数据）
- 综合指标: {{tech_indicators}}（通过get_daily_basic获取）
- MA: {{ma_data}}
- MACD: {{macd_data}}
- KDJ: {{kdj_data}}
- RSI: {{rsi_data}}
- BOLL: {{boll_data}}
```

---

### 4. **资金流向章节更新**（第88-91行）

**更新前**:
```markdown
# 资金流向
- 个股资金: {{fund_flow}}
- 资金排行: {{fund_flow_rank}}
- 北向资金: {{north_fund}}
```

**更新后**:
```markdown
# 资金流向（🤖 来自tushare MCP实时数据）
- 个股资金: {{fund_flow}}
- 资金排行: {{fund_flow_rank}}
- 北向资金: {{north_fund}}（通过get_hs_const获取）
```

---

### 5. **财务数据章节更新**（第93-98行）

**更新前**:
```markdown
# 财务数据
- 财报: {{financial_data}}
- 财务指标: {{financial_indicator}}
- 利润表: {{profit_data}}
- 资产负债: {{balance_data}}
- 现金流: {{cashflow_data}}
```

**更新后**:
```markdown
# 财务数据（🤖 来自tushare MCP实时数据）
- 财报: {{financial_data}}（通过get_income_statement获取）
- 财务指标: {{financial_indicator}}（通过get_financial_indicators获取）
- 利润表: {{profit_data}}（通过get_income_statement获取）
- 资产负债: {{balance_data}}（通过get_balance_sheet获取）
- 现金流: {{cashflow_data}}（通过get_cash_flow获取）
```

---

### 6. **市场情绪章节更新**（第100-103行）

**更新前**:
```markdown
# 市场情绪
- 情绪分数: {{sentiment_score}}（-1悲观 ~ 1乐观）
- 新闻舆情: {{news_sentiment}}
- 市场情绪: {{market_sentiment}}
```

**更新后**:
```markdown
# 市场情绪（🤖 来自tushare MCP实时数据）
- 情绪分数: {{sentiment_score}}（-1悲观 ~ 1乐观）
- 新闻舆情: {{news_sentiment}}（通过get_news获取）
- 市场情绪: {{market_sentiment}}
```

---

### 7. **市场概况章节更新**（第105-109行）

**更新前**:
```markdown
# 市场概况
- 大盘指数: {{market_overview}}
- 板块资金: {{sector_flow}}
- 热门股: {{hot_stocks}}
- 涨跌停: {{limit_up_down}}
```

**更新后**:
```markdown
# 市场概况（🤖 来自tushare MCP实时数据）
- 大盘指数: {{market_overview}}（通过get_index_daily获取）
- 板块资金: {{sector_flow}}
- 热门股: {{hot_stocks}}（通过get_daily_basic获取）
- 涨跌停: {{limit_up_down}}
```

---

### 8. **分析要点章节更新**（第181-187行）

**更新前**:
```markdown
# 分析要点
- 技术面：MA金叉死叉、MACD背离、、KDJ超买超卖、RSI、布林带
- 资金面：主力资金、北北资金动向
- 基本面：财务指标质量
- 情绪面：市场情绪、新闻舆情
- 大盘：指数走势、板块轮动
- 涨停分析：封单强度、排队深度、炸板风险、连板高度
```

**更新后**:
```markdown
# 分析要点
- **技术面**：MA金叉死叉、MACD背离、KDJ超买超卖、RSI、布林带（🤖 基于tushare MCP的tech_indicators数据）
- **资金面**：主力资金、北向资金动向（🤖 基于tushare MCP的north_fund数据）
- **基本面**：财务指标质量（🤖 基于tushare MCP的financial_indicator数据）
- **情绪面**：市场情绪、新闻舆情（🤖 基于tushare MCP的news_sentiment数据）
- **大盘**：指数走势、板块轮动（🤖 基于tushare MCP的market_overview数据）
- **涨停分析**：封单强度、排队深度、炸板风险、连板高度
```

---

### 9. **新增MCP数据分析重点章节**（第191-222行）

添加了全新的MCP数据分析指南章节：

```markdown
# 🤖 MCP数据分析重点

基于tushare MCP提供的真实市场数据，请重点分析以下维度：

1. **大盘趋势**（来自 `get_index_daily`）
   - 上证指数、深证成指、创业板指的涨跌幅
   - 大盘成交量变化
   - 指数均线趋势

2. **个股行情**（来自 `get_daily_data`）
   - 持仓股票的最新价格、涨跌幅
   - 成交量、换手率
   - 相对大盘表现

3. **技术指标**（来自 `get_daily_basic`）
   - PE、PB、PS等估值指标
   - 涨跌幅、振幅
   - 市值、流通市值

4. **财务健康度**（来自 `get_income_statement`、`get_balance_sheet`）
   - 营收、净利润增长情况
   - 资产负债率
   - ROE、ROA等盈利能力指标

5. **资金流向**（来自 `get_hs_const`）
   - 北向资金净流入情况
   - 资金净流入排名

6. **新闻情绪**（来自 `get_news`）
   - 最新新闻标题和摘要
   - 新闻情感倾向
```

---

## 📊 MCP工具映射总结

| 占位符 | MCP工具 | 功能描述 |
|--------|---------|---------|
| `{{market_overview}}` | `get_index_daily` | 获取大盘指数日线数据 |
| `{{hot_stocks}}` | `get_daily_basic` | 获取热门股票数据 |
| `{{positions_quotes}}` | `get_daily_data` | 获取持仓股票行情 |
| `{{history_quotes}}` | `get_daily_data` | 获取历史K线数据 |
| `{{tech_indicators}}` | `get_daily_basic` | 获取技术指标数据 |
| `{{financial_data}}` | `get_income_statement` | 获取财务报表数据 |
| `{{financial_indicator}}` | `get_financial_indicators` | 获取财务指标数据 |
| `{{profit_data}}` | `get_income_statement` | 获取利润表数据 |
| `{{balance_data}}` | `get_balance_sheet` | 获取资产负债表数据 |
| `{{cashflow_data}}` | `get_cash_flow` | 获取现金流量表数据 |
| `{{north_fund}}` | `get_hs_const` | 获取北向资金数据 |
| `{{news_sentiment}}` | `get_news` | 获取新闻情绪数据 |

---

## ✅ 更新效果

### 对LLM的益处：

1. **明确数据来源**
   - LLM清楚知道哪些数据来自tushare MCP
   - 理解数据的权威性和实时性

2. **提升决策质量**
   - 基于真实市场数据进行分析
   - 避免使用模拟或过时数据

3. **增强分析维度**
   - 提供了完整的MCP数据分析指南
   - 引导LLM从多个维度进行综合分析

4. **提高提示词可读性**
   - 使用 🤖 emoji标识MCP数据
   - 标注了具体的MCP工具名称

### 对系统的益处：

1. **数据流程透明化**
   - 占位符 → MCP工具 → 数据类型 的映射关系清晰
   - 便于调试和维护

2. **扩展性提升**
   - 新增MCP工具可以方便地添加到映射表
   - 提示词模板结构清晰

3. **文档化完善**
   - 所有MCP能力都有明确说明
   - 便于开发者理解系统架构

---

## 🔍 验证方法

### 1. 检查文件更新
```bash
# 查看文件行数统计
wc -l 提示词.md

# 查看MCP相关内容
grep -n "MCP\|tushare\|🤖" 提示词.md
```

### 2. 测试提示词渲染
```python
# 在Python中测试
from app.ai.prompt_manager import PromptManager, PromptContext

manager = PromptManager()
context = PromptContext(
    # ... 填充上下文数据，包含MCP数据
)
rendered = manager.render_content(提示词内容, context)
print(rendered)
```

### 3. Agent决策周期测试
```python
# 触发Agent决策，观察MCP数据是否正确加载
# 检查日志中的以下关键词：
# - "Agent {agent_id} 开始调用MCP服务获取真实数据"
# - "MCP集成结果"
# - "成功从MCP API获取"
```

---

## 📝 注意事项

1. **MCP服务依赖**
   - 确保tushare MCP服务正常运行（http://127.0.0.1:19899/mcp）
   - 检查数据库中MCP服务器配置正确

2. **数据缓存**
   - MCP数据会通过Redis缓存，注意缓存过期时间
   - 失败时会从缓存回退，保证系统可用性

3. **占位符匹配**
   - 确保模板中的占位符名称与PromptContext字段匹配
   - 区分大小写

4. **数据格式**
   - MCP数据以Markdown格式提供
   - LLM需要正确解析和使用这些数据

---

## 🎉 总结

✅ 提示词.md已成功更新，包含：
- 12个MCP工具映射
- 完整的数据来源说明
- 详细的分析指南
- 清晰的标识和标注

现在Agent在使用此提示词时，将能够：
1. 清楚了解所有可用的MCP数据源
2. 知道每个数据对应的MCP工具
3. 基于真实市场数据进行高质量决策
4. 按照最佳实践进行多维度分析

**更新完成时间**: 2026-01-19 16:35:00
**更新文件**: `/var/tmp/vibe-kanban/worktrees/2dc6-mcp-context-mcp/share/提示词.md`
