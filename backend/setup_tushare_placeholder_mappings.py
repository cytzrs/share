#!/usr/bin/env python3
"""
将 tushare MCP 提供的工具映射到占位符 placeholder_mappings

功能：
1. 连接到 tushare MCP 服务器
2. 获取所有可用工具列表
3. 智能映射工具到占位符
4. 更新数据库中的 placeholder_mappings 字段
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

sys.path.append(str(Path(__file__).parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class TushareMCPMapper:
    def __init__(
        self,
        mcp_url: str = "http://127.0.0.1:19899/mcp",
        db_url: str = "mysql+pymysql://root:123456@127.0.0.1:3306/quant_trading?charset=utf8mb4",
    ):
        self.mcp_url = mcp_url
        self.db_url = db_url
        self.session_id = None
        self.request_id_counter = 0

        self._engine = None
        self._session_factory = None
        self._session = None

    def get_db_session(self) -> Session:
        if self._session is None:
            self._engine = create_engine(self.db_url, echo=False)
            self._session_factory = sessionmaker(bind=self._engine)
            self._session = self._session_factory()
        return self._session

    def close_db(self):
        if self._session:
            self._session.close()
        if self._engine:
            self._engine.dispose()

    def _next_request_id(self):
        self.request_id_counter += 1
        return f"mapper-{self.request_id_counter}"

    async def _send_mcp_request(
        self, method: str, params: dict = None, headers: dict = None
    ) -> dict:
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": method,
            "params": params or {},
        }

        logger.info(f"发送MCP请求: {method}")

        request_headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            request_headers["mcp-session-id"] = self.session_id
        if headers:
            request_headers.update(headers)

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.mcp_url,
                json=request,
                headers=request_headers,
            )

            if response.status_code != 200:
                raise Exception(f"MCP请求失败: {response.status_code} - {response.text}")

            if self.session_id is None and "mcp-session-id" in response.headers:
                self.session_id = response.headers["mcp-session-id"]
                logger.info(f"获取到 session_id: {self.session_id}")

            return self._parse_sse_response(response.text)

    def _parse_sse_response(self, response_text: str) -> dict:
        lines = response_text.strip().split("\n")
        for line in lines:
            if line.startswith("data: "):
                json_data = line[6:]
                try:
                    return json.loads(json_data)
                except json.JSONDecodeError as e:
                    raise Exception(f"SSE JSON解析失败: {e}")
        raise Exception("未找到SSE数据行")

    async def initialize_mcp(self) -> bool:
        try:
            logger.info(f"初始化MCP连接: {self.mcp_url}")
            init_result = await self._send_mcp_request(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "TushareMapper", "version": "1.0.0"},
                },
            )

            if "error" in init_result:
                raise Exception(f"MCP初始化失败: {init_result['error']}")

            server_info = init_result["result"]["serverInfo"]
            logger.info(f"✅ 成功连接到 {server_info['name']} v{server_info['version']}")
            return True

        except Exception as e:
            logger.error(f"❌ MCP初始化失败: {e}")
            return False

    async def get_tushare_tools(self) -> List[Dict[str, Any]]:
        try:
            logger.info("获取 tushare 工具列表...")
            tools_result = await self._send_mcp_request("tools/list")

            if "error" in tools_result:
                raise Exception(f"获取工具列表失败: {tools_result['error']}")

            tools = tools_result["result"]["tools"]
            logger.info(f"✅ 获取到 {len(tools)} 个工具")

            for i, tool in enumerate(tools, 1):
                logger.info(
                    f"  {i:2d}. {tool['name']:30s} - {tool.get('description', '无描述')[:60]}"
                )

            return tools

        except Exception as e:
            logger.error(f"❌ 获取工具列表失败: {e}")
            return []

    def create_tool_mapping(
        self, tool_name: str, tool_desc: str, placeholder_name: str
    ) -> Dict[str, Any]:
        return {
            "tool": tool_name,
            "description": tool_desc,
            "placeholder": placeholder_name,
            "mapped_at": datetime.now().isoformat(),
        }

    def map_tools_to_placeholders(self, tools: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        mappings = {}

        placeholder_definitions = {
            "market_overview": {
                "keywords": ["index", "daily", "overview", "market"],
                "preferred_tools": ["get_index_daily", "get_daily", "get_market"],
                "description": "大盘指数日线数据",
            },
            "hot_stocks": {
                "keywords": ["basic", "stock", "list", "hot"],
                "preferred_tools": ["get_stock_basic", "get_stock_list"],
                "description": "热门/基础股票列表",
            },
            "positions_quotes": {
                "keywords": ["daily", "quote", "price", "trade"],
                "preferred_tools": ["get_daily", "get_daily_data", "get_quote"],
                "description": "持仓股票行情数据",
            },
            "financial_data": {
                "keywords": ["income", "financial", "statement", "report"],
                "preferred_tools": ["get_income", "get_financial"],
                "description": "财务数据（利润表）",
            },
            "balance_data": {
                "keywords": ["balance", "sheet", "assets"],
                "preferred_tools": ["get_balance", "get_balancesheet"],
                "description": "资产负债表数据",
            },
            "cashflow_data": {
                "keywords": ["cashflow", "cash", "flow"],
                "preferred_tools": ["get_cashflow", "get_cash_flow"],
                "description": "现金流量表数据",
            },
            "tech_indicators": {
                "keywords": ["basic", "indicator", "pe", "pb"],
                "preferred_tools": ["get_daily_basic", "get_basic"],
                "description": "技术指标（PE/PB等）",
            },
            "financial_indicator": {
                "keywords": ["fina_indicator", "indicator"],
                "preferred_tools": ["get_fina_indicator"],
                "description": "财务指标数据",
            },
            "north_fund": {
                "keywords": ["hs_const", "north", "fund", "hk"],
                "preferred_tools": ["get_hs_const", "get_north"],
                "description": "北向资金/沪股通",
            },
            "news_sentiment": {
                "keywords": ["news", "article", "report"],
                "preferred_tools": ["get_news", "get_article"],
                "description": "新闻/研报数据",
            },
        }

        for tool in tools:
            tool_name = tool.get("name", "")
            tool_desc = tool.get("description", "")
            tool_name_lower = tool_name.lower()
            tool_desc_lower = tool_desc.lower() if tool_desc else ""

            for placeholder_name, definition in placeholder_definitions.items():
                if placeholder_name in mappings:
                    continue

                keywords = definition["keywords"]
                preferred_tools = definition["preferred_tools"]

                if any(
                    keyword in tool_name_lower or keyword in tool_desc_lower for keyword in keywords
                ):
                    mappings[placeholder_name] = self.create_tool_mapping(
                        tool_name, tool_desc or definition["description"], placeholder_name
                    )
                    logger.info(
                        f"✅ 映射: {placeholder_name:20s} -> {tool_name:30s} ({definition['description']})"
                    )
                    break

        for placeholder_name, definition in placeholder_definitions.items():
            if placeholder_name not in mappings:
                logger.warning(
                    f"⚠️  未找到匹配工具: {placeholder_name} (关键词: {definition['keywords']})"
                )

        return mappings

    def update_database_mappings(
        self, mappings: Dict[str, Dict[str, Any]], tushare_server_id: Optional[int] = None
    ) -> bool:
        try:
            session = self.get_db_session()

            if tushare_server_id is None:
                result = session.execute(
                    text(
                        "SELECT server_id FROM mcp_servers WHERE qualified_name LIKE '%tushare%' OR display_name LIKE '%tushare%' AND is_deleted = 0 LIMIT 1"
                    )
                )
                row = result.fetchone()
                if row:
                    tushare_server_id = row[0]
                    logger.info(f"找到 tushare 服务器 ID: {tushare_server_id}")
                else:
                    logger.error("❌ 未找到 tushare MCP 服务器")
                    return False

            result = session.execute(
                text("SELECT tool_id, name FROM mcp_tools WHERE server_id = :server_id"),
                {"server_id": tushare_server_id},
            )

            tool_name_to_id = {row[1]: row[0] for row in result.fetchall()}

            updated_count = 0
            for placeholder_name, mapping_info in mappings.items():
                tool_name = mapping_info["tool"]
                if tool_name in tool_name_to_id:
                    tool_id = tool_name_to_id[tool_name]

                    placeholder_map = {
                        placeholder_name: {
                            "tool": mapping_info["tool"],
                            "description": mapping_info["description"],
                            "mapped_at": mapping_info["mapped_at"],
                        }
                    }

                    session.execute(
                        text(
                            "UPDATE mcp_tools SET placeholder_mappings = :mappings WHERE tool_id = :tool_id"
                        ),
                        {"mappings": json.dumps(placeholder_map), "tool_id": tool_id},
                    )

                    updated_count += 1
                    logger.info(
                        f"✅ 更新工具 {tool_name} (ID: {tool_id}) 的 placeholder_mappings: {placeholder_name}"
                    )
                else:
                    logger.warning(
                        f"⚠️  工具 {tool_name} 不存在于数据库中，跳过映射 {placeholder_name}"
                    )

            session.commit()
            logger.info(f"✅ 成功更新 {updated_count} 个工具的 placeholder_mappings")
            return True

        except Exception as e:
            logger.error(f"❌ 更新数据库失败: {e}")
            if session:
                session.rollback()
            return False

    def display_final_mappings(self):
        try:
            session = self.get_db_session()
            result = session.execute(
                text(
                    "SELECT t.name, t.placeholder_mappings FROM mcp_tools t JOIN mcp_servers s ON t.server_id = s.server_id WHERE (s.qualified_name LIKE '%tushare%' OR s.display_name LIKE '%tushare%') AND t.placeholder_mappings IS NOT NULL AND s.is_deleted = 0"
                )
            )

            logger.info("\n" + "=" * 80)
            logger.info("📋 最终数据库中的占位符映射")
            logger.info("=" * 80)

            for row in result.fetchall():
                tool_name = row[0]
                placeholder_mappings = row[1]

                if placeholder_mappings:
                    if isinstance(placeholder_mappings, str):
                        try:
                            placeholder_mappings = json.loads(placeholder_mappings)
                        except:
                            placeholder_mappings = {}

                    if isinstance(placeholder_mappings, dict):
                        for placeholder, info in placeholder_mappings.items():
                            logger.info(f"\n🔗 {placeholder:20s} -> 工具: {tool_name}")
                            if isinstance(info, dict):
                                logger.info(f"   描述: {info.get('description', 'N/A')}")
                                logger.info(f"   映射时间: {info.get('mapped_at', 'N/A')}")

            logger.info("\n" + "=" * 80)

        except Exception as e:
            logger.error(f"❌ 显示映射失败: {e}")

    async def run(self):
        try:
            logger.info("🚀 开始 tushare MCP 占位符映射流程")
            logger.info("=" * 80)

            if not await self.initialize_mcp():
                return False

            tools = await self.get_tushare_tools()
            if not tools:
                return False

            logger.info("\n" + "=" * 80)
            logger.info("🔍 开始智能映射工具到占位符")
            logger.info("=" * 80)

            mappings = self.map_tools_to_placeholders(tools)

            if not mappings:
                logger.error("❌ 没有生成任何映射")
                return False

            logger.info("\n" + "=" * 80)
            logger.info(f"✅ 生成了 {len(mappings)} 个占位符映射")
            logger.info("=" * 80)

            logger.info("\n" + "=" * 80)
            logger.info("💾 更新数据库")
            logger.info("=" * 80)

            success = self.update_database_mappings(mappings)
            if not success:
                return False

            logger.info("\n" + "=" * 80)
            logger.info("📋 显示最终映射结果")
            logger.info("=" * 80)

            self.display_final_mappings()

            logger.info("\n" + "=" * 80)
            logger.info("🎉 tushare MCP 占位符映射完成！")
            logger.info("=" * 80)

            return True

        except Exception as e:
            logger.error(f"❌ 运行失败: {e}")
            import traceback

            traceback.print_exc()
            return False

        finally:
            self.close_db()


async def main():
    mapper = TushareMCPMapper()
    success = await mapper.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
