# Tushare MCP 服务接口文档

## 概述

Tushare MCP Server 是一个基于 Tushare Pro API 的 Model Context Protocol (MCP) 服务，提供全面的中国股票市场数据查询功能。该服务实现了标准的 MCP 协议，可与任何支持 MCP 的客户端集成。

### 服务特点

- **标准化协议**: 遵循 MCP v1 规范
- **丰富数据**: 提供超过30个金融数据工具
- **分类清晰**: 涵盖10大类数据类型
- **易于集成**: 支持多种 MCP 客户端

## 服务启动与配置

### 环境要求
- Python 3.8+
- Tushare Pro Token (需在 [Tushare官网](https://tushare.pro/) 注册获取)

### 启动方式
```bash
# 方式1: 使用启动脚本
python tushare_mcp_runner.py

# 方式2: 作为Python模块运行
python -m tushare_mcp

# 方式3: 后台运行
nohup python tushare_mcp_runner.py > mcp_server.log 2>&1 &
```

### 配置文件
在项目根目录创建 `.env` 文件：
```env
# Tushare Pro API Token (必需)
TUSHARE_TOKEN=your_tushare_pro_token_here

# HTTP 服务器端口 (可选, 默认: 9899)
HTTP_PORT=19899

# 日志级别 (可选, 默认: INFO)
LOG_LEVEL=INFO
```

## MCP 接口规范

服务启动后将在指定端口提供标准 MCP 接口：

- **MCP端点**: `http://localhost:19899/mcp`
- **协议版本**: MCP v1

### 支持的 MCP 方法
- `tools/list` - 列出所有可用工具
- `tools/call` - 调用指定工具
- `prompts/list` - 列出所有提示模板
- `resources/list` - 列出所有资源

## 数据接口分类

### 1. 基础数据工具

#### get_stock_basic_info
获取股票基础信息

**参数**:
- `exchange`: 交易所代码 (SSE/SZSE/BSE/HKEX/NASDAQ/NYSE)
- `list_status`: 上市状态 (L-上市 D-退市 P-暂停上市)
- `fields`: 返回字段，默认为"ts_code,symbol,name,fullname,market,exchange,list_status,list_date,delist_date,is_hs"

**返回值**: 股票基础信息列表

#### get_stock_company_info
获取上市公司信息

**参数**:
- `ts_code`: 股票代码，为空时返回所有股票
- `limit`: 返回记录数量限制
- `offset`: 起始位置

**返回值**: 上市公司详细信息

#### get_registered_capital
获取注册资本信息

**参数**:
- `ts_code`: 股票代码
- `market`: 市场类别 (主板/中小板/创业板)
- `limit`: 返回记录数量限制

**返回值**: 注册资本信息

#### get_stock_management
获取上市公司管理层信息

**参数**:
- `ts_code`: 股票代码
- `limit`: 返回记录数量限制

**返回值**: 管理层信息

### 2. 行情数据工具

#### get_daily_data
获取日线行情数据

**参数**:
- `ts_code`: 证券代码，支持多只股票，用逗号分隔
- `trade_date`: 交易日期 (格式:YYYYMMDD)
- `start_date`: 开始日期 (格式:YYYYMMDD)
- `end_date`: 结束日期 (格式:YYYYMMDD)
- `fields`: 返回字段，默认为"ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount"

**返回值**: 日线行情数据

#### get_daily_basic
获取每日技术指标数据

**参数**:
- `ts_code`: 证券代码
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期
- `fields`: 返回字段，默认为"ts_code,trade_date,turnover_rate,volume_ratio,pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,total_mv,circ_mv"

**返回值**: 每日技术指标数据

#### get_adj_factor
获取复权因子

**参数**:
- `ts_code`: 证券代码
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期

**返回值**: 复权因子数据

#### get_suspended_data
获取停复牌信息

**参数**:
- `ts_code`: 证券代码
- `suspend_type`: 停牌类型 (S-停牌 R-复牌)
- `fields`: 返回字段，默认为"ts_code,suspend_type,suspend_date,resume_date"

**返回值**: 停复牌信息

#### get_hs_const
获取沪深股通标的

**参数**:
- `hs_code`: 沪深通股票代码
- `ts_code`: 证券代码

**返回值**: 沪深股通标的信息

### 3. 基本面数据工具

#### get_income_statement
获取利润表数据

**参数**:
- `ts_code`: 股票代码
- `period`: 报告期 (格式:YYYYMMDD)
- `report_type`: 报告类型 (1-合并报表 2-单季合并)
- `is_publish`: 是否已发布 (1-是 0-否)
- `fields`: 返回字段，默认为"ts_code,ann_date,end_date,report_type,total_revenue,revenue,total_cogs,oper_cost,total_profit,income_tax,net_profit,eps"

**返回值**: 利润表数据

#### get_balance_sheet
获取资产负债表数据

**参数**:
- `ts_code`: 股票代码
- `period`: 报告期
- `report_type`: 报告类型
- `is_publish`: 是否已发布
- `fields`: 返回字段，默认为"ts_code,ann_date,end_date,report_type,total_assets,total_liab,total_hldr_eqy_exc_min_int"

**返回值**: 资产负债表数据

#### get_cash_flow
获取现金流量表数据

**参数**:
- `ts_code`: 股票代码
- `period`: 报告期
- `report_type`: 报告类型
- `is_publish`: 是否已发布
- `fields`: 返回字段，默认为"ts_code,ann_date,end_date,report_type,net_cash_flows_oper_act,net_cash_flows_inv_act,net_cash_flows_fin_act"

**返回值**: 现金流量表数据

#### get_financial_indicators
获取财务指标数据

**参数**:
- `ts_code`: 股票代码
- `period`: 报告期
- `fields`: 返回字段，默认为"ts_code,ann_date,end_date,net_profit_margin,gross_profit_margin,roa,roe,current_ratio,quick_ratio"

**返回值**: 财务指标数据

#### get_express_data
获取快报数据

**参数**:
- `ts_code`: 股票代码
- `period`: 报告期
- `fields`: 返回字段，默认为"ts_code,ann_date,end_date,revenue,oper_profit,total_profit,net_profit,total_assets,total_hldr_eqy,eps,bvps"

**返回值**: 快报数据

### 4. 指数数据工具

#### get_index_basic
获取指数基本信息

**参数**:
- `market`: 指数市场 (E-交易所 I-指数公司)
- `publisher`: 发布商
- `category`: 指数类别
- `fields`: 返回字段，默认为"ts_code,name,market,publisher,category,base_date,base_point,list_date"

**返回值**: 指数基本信息

#### get_index_daily
获取指数日线行情

**参数**:
- `ts_code`: 指数代码
- `trade_date`: 交易日期 (格式: YYYYMMDD)
- `start_date`: 开始日期 (格式: YYYYMMDD)
- `end_date`: 结束日期 (格式: YYYYMMDD)
- `fields`: 返回字段，默认为"ts_code,trade_date,close,open,high,low,pre_close,change,pct_chg,vol,amount"

**返回值**: 指数日线行情数据

#### get_index_weight
获取指数成分股权重

**参数**:
- `index_ts_code`: 指数代码
- `trade_date`: 交易日期 (格式: YYYYMMDD)
- `start_date`: 开始日期 (格式: YYYYMMDD)
- `end_date`: 结束日期 (格式: YYYYMMDD)
- `fields`: 返回字段，默认为"index_ts_code,con_ts_code,trade_date,weight"

**返回值**: 指数成分股权重数据

#### get_index_monthly
获取指数月线数据

**参数**:
- `ts_code`: 指数代码
- `trade_date`: 交易日期 (格式: YYYYMMDD)
- `start_date`: 开始日期 (格式: YYYYMMDD)
- `end_date`: 结束日期 (格式: YYYYMMDD)
- `fields`: 返回字段，默认为"ts_code,trade_date,close,open,high,low,pre_close,change,pct_chg"

**返回值**: 指数月线数据

### 5. 基金数据工具

#### get_fund_basic
获取基金基本信息

**参数**:
- `market`: 市场名称 (E-交易所 F-银行间 C-券商集合)
- `status`: 基金状态 (D-摘牌 L-上市)
- `fields`: 返回字段，默认为"ts_code,name,management,custodian,fund_type,issue_date,delist_date,list_date"

**返回值**: 基金基本信息

#### get_fund_daily
获取场内基金日线行情

**参数**:
- `ts_code`: 基金代码
- `trade_date`: 交易日期 (格式:YYYYMMDD)
- `start_date`: 开始日期 (格式:YYYYMMDD)
- `end_date`: 结束日期 (格式:YYYYMMDD)
- `fields`: 返回字段，默认为"ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,volume,amount,turnover_rate"

**返回值**: 场内基金日线行情

#### get_fund_adj
获取基金复权因子

**参数**:
- `ts_code`: 基金代码
- `trade_date`: 交易日期 (格式:YYYYMMDD)
- `start_date`: 开始日期 (格式:YYYYMMDD)
- `end_date`: 结束日期 (格式:YYYYMMDD)
- `fields`: 返回字段，默认为"ts_code,trade_date,adj_factor"

**返回值**: 基金复权因子

### 6. 新股数据工具

#### get_new_share
获取新股数据

**参数**:
- `ts_code`: 股票代码
- `limit`: 返回记录数量限制

**返回值**: 新股发行数据

#### get_stk_surv
获取股票增发数据

**参数**:
- `ts_code`: 股票代码
- `limit`: 返回记录数量限制

**返回值**: 股票增发数据

### 7. 分红送股工具

#### get_dividend
获取分红送股数据

**参数**:
- `ts_code`: 股票代码
- `ann_date`: 公告日期
- `imp_ann_date`: 实施公告日
- `fields`: 返回字段，默认为"ts_code,divi_type,stk_div,stk_bo_rate,stk_co_rate,cash_div,imp_ann_date,base_date,ex_date,reg_date,pay_date"

**返回值**: 分红送股数据

#### get_bonus_detail
获取分红详情

**参数**:
- `ts_code`: 股票代码
- `bonus_date`: 分红日期
- `fields`: 返回字段，默认为"ts_code,bonus_type,bonus_share,bonus_cash,base_date,ex_date"

**返回值**: 分红详情数据

#### get_share_float
获取流通股本数据

**参数**:
- `ts_code`: 股票代码
- `end_date`: 截止日期
- `limit`: 返回记录数量限制

**返回值**: 流通股本数据

### 8. 融资融券工具

#### get_margin
获取融资融券数据

**参数**:
- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期

**返回值**: 融资融券数据

#### get_margin_detail
获取融资融券明细数据

**参数**:
- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期

**返回值**: 融资融券明细数据

#### get_margin_sse
获取上交所融资融券数据

**参数**:
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期

**返回值**: 上交所融资融券数据

### 9. 龙虎榜工具

#### get_top_list
获取龙虎榜数据

**参数**:
- `trade_date`: 交易日期
- `limit`: 返回记录数量限制

**返回值**: 龙虎榜数据

#### get_top_inst
获取机构龙虎榜数据

**参数**:
- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `start_date`: 开始日期
- `end_date`: 结束日期

**返回值**: 机构龙虎榜数据

#### get_top_holders
获取股东龙虎榜数据

**参数**:
- `ts_code`: 股票代码
- `holder_type`: 股东类型 (1-个人 2-机构)
- `limit`: 返回记录数量限制

**返回值**: 股东龙虎榜数据

### 10. 新闻资讯工具

#### get_news
获取新闻资讯

**参数**:
- `ts_code`: 股票代码
- `start_date`: 开始日期 (格式:YYYYMMDD)
- `end_date`: 结束日期 (格式:YYYYMMDD)
- `limit`: 返回记录数量限制

**返回值**: 新闻资讯数据

## 客户端集成示例

### Python 客户端示例
```python
import asyncio
from mcp import Client

async def main():
    # 创建MCP客户端
    async with Client("http://localhost:19899/mcp") as client:
        # 获取所有可用工具
        tools = await client.list_tools()
        print(f"可用工具数量: {len(tools.tools)}")
        
        # 获取股票基础信息
        result = await client.call_tool(
            "get_stock_basic_info",
            exchange="SSE",
            list_status="L"
        )
        print(f"获取到 {result['count']} 只股票")

if __name__ == "__main__":
    asyncio.run(main())
```

### JavaScript 客户端示例
```javascript
import { Client } from '@modelcontextprotocol/sdk';

async function connectToTushareMCP() {
    const client = new Client({
        name: "my-app",
        version: "1.0.0"
    });

    // 连接到MCP服务器
    await client.connect("http://localhost:19899/mcp");
    
    // 获取可用工具列表
    const tools = await client.listTools();
    console.log(`可用工具: ${tools.tools.length}个`);
    
    // 获取股票基础信息
    const stockInfo = await client.callTool({
        name: "get_stock_basic_info",
        arguments: {
            exchange: "SSE",
            list_status: "L"
        }
    });
    
    console.log(`获取到 ${stockInfo.result.count} 只股票信息`);
}

connectToTushareMCP();
```

## 错误处理

当请求出错时，API会返回如下格式的错误信息:
```json
{
  "error": "错误描述信息",
  "data": []
}
```

常见错误类型:
1. **Tushare连接失败**: 请检查TUSHARE_TOKEN配置
2. **参数错误**: 请检查传入参数格式和取值范围
3. **网络超时**: 请检查网络连接或稍后重试
4. **API限制**: 请遵守Tushare API调用频率限制

## 注意事项

1. **API限制**: Tushare Pro对接口调用有频率限制，请合理使用
2. **数据格式**: 所有日期格式为YYYYMMDD，金额单位为万元
3. **Token安全**: 请妥善保管Tushare Token，不要泄露给他人
4. **网络稳定性**: 建议在网络稳定的环境中使用该服务
5. **版本兼容**: 请定期更新以获得最新功能和修复

## 技术支持

如有问题，请参考以下资源:
- [Tushare官方文档](https://tushare.pro/document/)
- [MCP协议规范](https://spec.modelcontextprotocol.io/)
- [GitHub Issues](https://github.com/your-repo/issues)