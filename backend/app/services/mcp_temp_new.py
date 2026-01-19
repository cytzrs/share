"""MCP服务集成模块

提供Agent运行时自动调用所有启用的MCP服务功能。
根据Agent的需求和配置，动态调用相关MCP工具并整合结果到决策上下文中。
"""

import asyncio
import logging
import json
import httpx
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.services.mcp_service import MCPService, MCPServerNotFoundError, MCPToolNotFoundError
from app.db.models import MCPServerModel, MCPToolModel
from app.api.schemas import MCPServerResponse

logger = logging.getLogger(__name__)


class MCPIntegrationError(Exception):
    """MCP集成错误基类"""

    pass


class MCPAgentIntegration:
    """
    MCP与Agent集成管理器

    负责在Agent决策周期中自动调用合适的MCP服务，
    并将结果整合到决策上下文中。
    """

    def __init__(self, db: Session):
        """
        初始化MCP集成管理器

        Args:
            db: 数据库会话
        """
        self.db = db
        self.mcp_service = MCPService(db)

        # 缓存启用的MCP服务器列表，避免重复查询
        self._enabled_servers_cache: Optional[List[MCPServerResponse]] = None
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl_seconds = 300  # 5分钟缓存

    async def get_enabled_mcp_servers(self) -> List[MCPServerResponse]:
        """
        获取所有启用的MCP服务器（带缓存）

        Returns:
            List[MCPServerResponse]: 启用的MCP服务器列表
        """
        now = datetime.now()

        # 检查缓存
        if (
            self._enabled_servers_cache is not None
            and self._cache_timestamp is not None
            and (now - self._cache_timestamp).total_seconds() < self._cache_ttl_seconds
        ):
            return self._enabled_servers_cache

        # 获取启用的服务器
        try:
            servers, _ = self.mcp_service.list_servers({}, 1, 100)
            enabled_servers = [s for s in servers if s.is_enabled]

            # 更新缓存 - 存储 MCPServerResponse 对象而不是 MCPServerModel
            self._enabled_servers_cache = enabled_servers
            self._cache_timestamp = now

            logger.info(f"获取到 {len(enabled_servers)} 个启用的MCP服务器")
            return enabled_servers

        except Exception as e:
            logger.error(f"获取启用的MCP服务器失败: {e}")
            return []

    async def call_mcp_tools_for_agent(
        self,
        agent_id: str,
        agent_type: str = "trading",
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        为指定Agent调用相关的MCP工具

        Args:
            agent_id: Agent ID
            agent_type: Agent类型 (trading, analysis, etc.)
            context_data: 决策上下文数据

        Returns:
            Dict[str, Any]: MCP工具调用结果
        """
        results = {
            "mcp_tools_called": [],
            "tool_results": {},
            "errors": [],
            "call_summary": {
                "total_servers": 0,
                "successful_calls": 0,
                "failed_calls": 0,
                "total_duration_ms": 0,
            },
        }

        start_time = datetime.now()

        try:
            # 获取启用的MCP服务器
            enabled_servers = await self.get_enabled_mcp_servers()
            results["call_summary"]["total_servers"] = len(enabled_servers)

            if not enabled_servers:
                logger.info(f"Agent {agent_id}: 没有启用的MCP服务器")
                return results

            # 根据Agent类型筛选相关服务器
            relevant_servers = self._filter_servers_by_agent_type(
                enabled_servers, agent_type, context_data
            )

            logger.info(f"Agent {agent_id}: 找到 {len(relevant_servers)} 个相关的MCP服务器")

            # 调用相关的MCP工具
            for server in relevant_servers:
                try:
                    server_result = await self._call_server_tools(server, agent_id, context_data)

                    if server_result["success"]:
                        results["tool_results"][server.display_name] = server_result
                        results["mcp_tools_called"].append(
                            {
                                "server_id": server.server_id,
                                "server_name": server.display_name,
                                "tools_called": server_result.get("tools_called", []),
                                "duration_ms": server_result.get("duration_ms", 0),
                            }
                        )
                        results["call_summary"]["successful_calls"] += 1
                    else:
                        results["errors"].append(
                            {
                                "server_id": server.server_id,
                                "server_name": server.display_name,
                                "error": server_result.get("error", "未知错误"),
                            }
                        )
                        results["call_summary"]["failed_calls"] += 1

                except Exception as e:
                    error_msg = f"调用MCP服务器 {server.display_name} 失败: {e}"
                    logger.error(error_msg)
                    results["errors"].append(
                        {
                            "server_id": server.server_id,
                            "server_name": server.display_name,
                            "error": str(e),
                        }
                    )
                    results["call_summary"]["failed_calls"] += 1

        except Exception as e:
            error_msg = f"MCP工具调用过程出错: {e}"
            logger.error(error_msg)
            results["errors"].append({"general_error": error_msg})

        finally:
            # 计算总耗时
            end_time = datetime.now()
            results["call_summary"]["total_duration_ms"] = int(
                (end_time - start_time).total_seconds() * 1000
            )

        return results

    def _filter_servers_by_agent_type(
        self,
        servers: List[MCPServerResponse],
        agent_type: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> List[MCPServerResponse]:
        """
        根据Agent类型筛选相关的MCP服务器

        Args:
            servers: MCP服务器列表
            agent_type: Agent类型
            context_data: 上下文数据

        Returns:
            List[MCPServerResponse]: 筛选后的服务器列表
        """
        # 基础筛选逻辑 - 可以根据实际需求扩展
        relevant_servers = []

        # 交易Agent相关的MCP服务器关键词
        trading_keywords = [
            "交易",
            "trading",
            "stock",
            "market",
            "quote",
            "data",
            "tushare",
            "证券",
            "金融",
            "finance",
            "financial",
        ]
        analysis_keywords = ["分析", "analysis", "research", "report"]

        for server in servers:
            server_name = server.display_name.lower()
            server_desc = (server.description or "").lower()
            qualified_name = server.qualified_name.lower()

            # 检查是否与Agent类型相关
            if agent_type == "trading":
                # 检查是否包含交易相关关键词
                if any(
                    keyword in server_name or keyword in server_desc or keyword in qualified_name
                    for keyword in trading_keywords
                ):
                    relevant_servers.append(server)
                # 或者名称中包含"finance"、"financial"等金融相关词汇
                elif any(
                    keyword in server_name or keyword in server_desc
                    for keyword in ["finance", "financial", "经济", "财报"]
                ):
                    relevant_servers.append(server)
            elif agent_type == "analysis":
                # 分析相关的MCP服务器
                if any(
                    keyword in server_name or keyword in server_desc or keyword in qualified_name
                    for keyword in analysis_keywords
                ):
                    relevant_servers.append(server)
            else:
                # 其他类型，返回所有服务器
                relevant_servers.append(server)

        # 如果没有找到相关的服务器，返回所有启用的服务器（避免丢失有用的工具）
        if not relevant_servers:
            logger.info(f"没有找到与类型 '{agent_type}' 相关的MCP服务器，返回所有启用的服务器")
            return servers

        return relevant_servers

    async def _call_server_tools(
        self,
        server: MCPServerResponse,
        agent_id: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        调用指定MCP服务器的工具

        Args:
            server: MCP服务器模型
            agent_id: Agent ID
            context_data: 上下文数据

        Returns:
            Dict[str, Any]: 工具调用结果
        """
        result = {
            "success": False,
            "server_id": server.server_id,
            "server_name": server.display_name,
            "tools_called": [],
            "error": None,
            "duration_ms": 0,
        }

        start_time = datetime.now()

        try:
            # 获取服务器的工具列表
            tools = await self._get_server_tools(int(server.server_id))

            if not tools:
                result["error"] = "服务器没有可用的工具"
                return result

            # 调用每个工具（这里使用模拟调用，实际需要实现真正的MCP协议调用）
            tool_results = {}

            for tool in tools[:3]:  # 限制最多调用3个工具，避免过长时间
                try:
                    tool_result = await self._call_single_tool(server, tool, agent_id, context_data)
                    tool_results[tool.name] = tool_result
                    result["tools_called"].append(
                        {
                            "tool_name": tool.name,
                            "description": tool.description,
                            "success": tool_result.get("success", False),
                            "duration_ms": tool_result.get("duration_ms", 0),
                        }
                    )
                except Exception as e:
                    logger.warning(f"调用工具 {tool.name} 失败: {e}")
                    result["tools_called"].append(
                        {
                            "tool_name": tool.name,
                            "description": tool.description,
                            "success": False,
                            "error": str(e),
                        }
                    )

            result["success"] = True
            result["tool_results"] = tool_results

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"调用MCP服务器 {server.display_name} 的工具失败: {e}")

        finally:
            end_time = datetime.now()
            result["duration_ms"] = int((end_time - start_time).total_seconds() * 1000)

        return result

    async def _get_server_tools(self, server_id: int) -> List[MCPToolModel]:
        """
        获取MCP服务器的工具列表

        Args:
            server_id: 服务器ID

        Returns:
            List[MCPToolModel]: 工具列表
        """
        # 这里应该调用MCP服务的API来获取工具列表
        # 现在使用数据库查询作为示例
        try:
            # 模拟工具列表，实际应该从MCP服务API获取
            tools = self.db.query(MCPToolModel).filter(MCPToolModel.server_id == server_id).all()
            return tools
        except Exception as e:
            logger.error(f"获取服务器 {server_id} 的工具列表失败: {e}")
            return []

    async def _call_single_tool(
        self,
        server: MCPServerResponse,
        tool: MCPToolModel,
        agent_id: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        调用单个MCP工具

        Args:
            server: MCP服务器模型
            tool: MCP工具模型
            agent_id: Agent ID
            context_data: 上下文数据

        Returns:
            Dict[str, Any]: 工具调用结果
        """
        start_time = datetime.now()

        try:
            # 这里应该实现真正的MCP协议调用
            # 现在使用模拟实现

            # 模拟工具调用延迟
            await asyncio.sleep(0.1)  # 100ms延迟模拟

            # 根据工具类型返回不同的模拟结果
            tool_name = tool.name.lower()

            if "quote" in tool_name or "行情" in tool_name:
                # 行情数据工具
                return {
                    "success": True,
                    "data": {
                        "quotes": ["600000:10.50", "000001:12.30"],
                        "timestamp": datetime.now().isoformat(),
                        "source": f"{server.display_name}/{tool.name}",
                    },
                    "duration_ms": 100,
                }
            elif "analysis" in tool_name or "分析" in tool_name:
                # 分析工具
                return {
                    "success": True,
                    "data": {
                        "analysis_result": "市场趋势向上，建议关注科技板块",
                        "confidence": 0.75,
                        "timestamp": datetime.now().isoformat(),
                        "source": f"{server.display_name}/{tool.name}",
                    },
                    "duration_ms": 200,
                }
            else:
                # 其他工具
                return {
                    "success": True,
                    "data": {
                        "message": f"工具 {tool.name} 执行成功",
                        "timestamp": datetime.now().isoformat(),
                        "source": f"{server.display_name}/{tool.name}",
                    },
                    "duration_ms": 150,
                }

        except Exception as e:
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            return {
                "success": False,
                "duration_ms": duration_ms,
            }

    def _build_tool_arguments(
        self,
        tool_name: str,
        placeholder_name: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """构建工具参数 - 按照tushare_mcp.md文档修正参数格式"""
        base_args = {}

        # 根据占位符类型设置参数
        if placeholder_name == "market_overview":
            # get_index_daily 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",  # 上证指数
                "start_date": "20250101",  # 默认获取最近数据
                "end_date": "20250116",  # 当前日期
            }
        elif placeholder_name == "hot_stocks":
            # get_stock_basic_info 获取股票基础信息
            base_args = {
                "exchange": "SSE,SZSE",  # 两大交易所
                "list_status": "L",  # 只获取上市股票
                # 注意：不使用limit参数，因为该API不支持
            }
        elif placeholder_name == "positions_quotes":
            # get_daily_data 需要 ts_code (必需)
            if context_data and context_data.get("positions"):
                stock_codes = [p["stock_code"] for p in context_data["positions"][:5]]  # 最多5只
                base_args = {
                    "ts_code": ",".join(stock_codes),
                    "start_date": "20250101",
                    "end_date": "20250116",
                }
            else:
                base_args = {
                    "ts_code": "000001.SH,600036.SH",  # 默认股票
                    "start_date": "20250101",
                    "end_date": "20250116",
                }
        elif placeholder_name == "financial_data":
            # get_income_statement 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "period": "20240630",  # 最近季度
                "report_type": "1",  # 合并报表
            }
        elif placeholder_name == "tech_indicators":
            # get_daily_basic 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "start_date": "20250101",
                "end_date": "20250116",
            }
        elif placeholder_name == "financial_indicator":
            # get_financial_indicators 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "period": "20240630",
            }
        elif placeholder_name == "profit_data":
            # get_income_statement 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "period": "20240630",
                "report_type": "1",
            }
        elif placeholder_name == "balance_data":
            # get_balance_sheet 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "period": "20240630",
                "report_type": "1",
            }
        elif placeholder_name == "cashflow_data":
            # get_cash_flow 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",
                "period": "20240630",
                "report_type": "1",
            }
        elif placeholder_name == "north_fund":
            # get_hs_const 需要 ts_code 或 hs_code
            base_args = {
                "hs_code": "SH000001",  # 沪股通标的
            }
        elif placeholder_name == "news_sentiment":
            # get_news 需要 ts_code (必需) 和日期范围
            base_args = {
                "ts_code": "000001.SH",
                "start_date": "20250101",
                "end_date": "20250116",
                "limit": 20,
            }
        else:
            # 默认参数
            base_args = {
                "ts_code": "000001.SH",
                "start_date": "20250101",
                "end_date": "20250116",
            }

        return base_args

    def _parse_tool_result(
        self,
        content: List[Dict[str, Any]],
        tool_name: str,
        placeholder_name: str,
    ) -> Dict[str, Any]:
        """解析工具返回结果"""
        try:
            if not content:
                return {"message": "工具返回空内容"}

            # 解析MCP content内容
            parsed_data = {}
            for item in content:
                if item.get("type") == "text":
                    text_content = item.get("text", "")
                    try:
                        # 尝试解析为JSON
                        data = json.loads(text_content)
                        parsed_data.update(data)
                    except json.JSONDecodeError:
                        # 如果不是JSON，直接作为文本
                        parsed_data["raw_text"] = text_content

            # 根据占位符类型格式化数据
            if placeholder_name == "market_overview":
                return {
                    "index_data": parsed_data,
                    "summary": f"大盘数据，获取时间: {datetime.now().strftime('%H:%M:%S')}",
                }
            elif placeholder_name == "hot_stocks":
                return {
                    "hot_stocks_data": parsed_data,
                    "summary": f"热门股票数据，来源: tushare MCP",
                }
            elif placeholder_name == "positions_quotes":
                return {
                    "quote_data": parsed_data,
                    "summary": f"持仓股票行情数据",
                }
            elif placeholder_name == "financial_data":
                return {
                    "financial_data": parsed_data,
                    "summary": f"财务数据",
                }
            else:
                return {
                    "data": parsed_data,
                    "tool": tool_name,
                    "placeholder": placeholder_name,
                }

        except Exception as e:
            logger.error(f"解析工具结果失败: {e}")
            return {"error": str(e), "raw_content": content}

    def _parse_sse_response(self, response_text: str) -> Dict[str, Any]:
        """
        解析SSE (Server-Sent Events) 格式的响应
        tushare MCP服务器返回的是SSE格式: "event: message\ndata: {json}"

        Args:
            response_text: SSE格式的响应文本

        Returns:
            Dict[str, Any]: 解析后的JSON数据
        """
        try:
            lines = response_text.strip().split("\n")
            for line in lines:
                if line.startswith("data: "):
                    json_data = line[6:]  # 去掉 'data: ' 前缀
                    try:
                        parsed = json.loads(json_data)
                        logger.debug(f"成功解析SSE响应: {json_data[:200]}...")
                        return parsed
                    except json.JSONDecodeError as e:
                        logger.error(f"SSE JSON解析失败: {e}, 原始数据: {json_data}")
                        raise ValueError(f"无法解析SSE JSON响应: {e}")

            logger.error(f"未找到SSE数据行: {response_text[:200]}")
            raise ValueError("响应中未找到SSE数据")

        except Exception as e:
            logger.error(f"SSE响应解析失败: {e}, 原始响应: {response_text[:500]}")
            raise ValueError(f"SSE响应解析失败: {e}")
