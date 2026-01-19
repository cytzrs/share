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
from app.core.cache import cache_service
from app.db.mcp_repository import MCPRepository

logger = logging.getLogger(__name__)


def _get_cache_strategy(placeholder_name: str) -> str:
    """确定缓存策略 - 所有MCP数据都使用全局共享缓存

    Args:
        placeholder_name: 占位符名称

    Returns:
        "global" 表示使用全局共享缓存
        所有Agent都可以共享从MCP获取的数据
    """
    # ✅ 所有MCP数据都使用全局共享缓存
    # 确保所有Agent可以共用从MCP获取的数据
    return "global"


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
                "error": str(e),
                "duration_ms": duration_ms,
            }

    async def _real_mcp_call(
        self,
        tool_name: str,
        placeholder_name: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """构建工具参数"""
        # 根据工具名称和占位符构建不同的参数
        base_args = {}

        # 根据占位符类型设置参数
        if placeholder_name == "market_overview":
            base_args = {"ts_code": "000001.SH"}  # 上证指数
        elif placeholder_name == "hot_stocks":
            base_args = {"limit": 20}
        elif placeholder_name == "positions_quotes":
            # 如果有持仓数据，获取持仓股票代码
            if context_data and context_data.get("positions"):
                stock_codes = [p["stock_code"] for p in context_data["positions"][:5]]  # 最多5只
                base_args = {"ts_code": ",".join(stock_codes)}
            else:
                base_args = {"ts_code": "000001.SH"}
        elif placeholder_name == "financial_data":
            base_args = {"ts_code": "000001.SH"}
        elif placeholder_name == "tech_indicators":
            base_args = {"ts_code": "000001.SH"}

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

    def format_mcp_results_for_agent(self, mcp_results: Dict[str, Any]) -> str:
        """
        将MCP调用结果格式化为Agent可读的文本

        Args:
            mcp_results: MCP调用结果

        Returns:
            str: 格式化的结果文本
        """
        if not mcp_results.get("tool_results"):
            return "本次决策未调用任何MCP工具。"

        formatted_text = ["## MCP工具调用结果\n"]

        # 统计信息
        summary = mcp_results.get("call_summary", {})
        formatted_text.append(
            f"**调用统计**: 总服务器 {summary.get('total_servers', 0)} 个，"
            f"成功 {summary.get('successful_calls', 0)} 个，"
            f"失败 {summary.get('failed_calls', 0)} 个，"
            f"耗时 {summary.get('total_duration_ms', 0)}ms\n"
        )

        # 各服务器结果
        for server_name, server_result in mcp_results.get("tool_results", {}).items():
            formatted_text.append(f"### {server_name}\n")

            for tool_info in server_result.get("tools_called", []):
                tool_name = tool_info.get("tool_name", "未知工具")
                success = tool_info.get("success", False)
                duration = tool_info.get("duration_ms", 0)

                status = "✅" if success else "❌"
                formatted_text.append(f"- {status} **{tool_name}** ({duration}ms)")

                if success:
                    # 显示工具结果数据
                    tool_results = server_result.get("tool_results", {}).get(tool_name, {})
                    data = tool_results.get("data", {})
                    if data:
                        formatted_text.append(
                            f"  - 数据: {str(data)[:200]}{'...' if len(str(data)) > 200 else ''}"
                        )
                else:
                    error = tool_info.get("error", "未知错误")
                    formatted_text.append(f"  - 错误: {error}")

                formatted_text.append("")

        # 错误信息
        errors = mcp_results.get("errors", [])
        if errors:
            formatted_text.append("### 调用错误\n")
            for error in errors:
                server_name = error.get("server_name", "未知服务器")
                error_msg = error.get("error", "未知错误")
                formatted_text.append(f"- **{server_name}**: {error_msg}")

        return "\n".join(formatted_text)

    async def clear_cache(self):
        """清除缓存，强制下次重新获取MCP服务器列表"""
        self._enabled_servers_cache = None
        self._cache_timestamp = None
        logger.info("MCP服务器缓存已清除")

    async def get_placeholder_mappings_from_db(self, db: Session) -> Dict[str, Dict[str, Any]]:
        """从数据库获取占位符到MCP工具的映射关系

        Args:
            db: 数据库会话

        Returns:
            占位符到MCP工具的映射字典
        """
        mappings = {}

        try:
            # 从缓存中获取占位符映射
            cache_key = "mcp:placeholder_mappings"
            cached_mappings = cache_service.get_json(cache_key)

            if cached_mappings:
                logger.debug("使用缓存的占位符映射")
                return cached_mappings

            # 从数据库获取映射关系
            mcp_repo = MCPRepository(db)
            mappings_list = mcp_repo.get_all_placeholder_mappings()

            for mapping in mappings_list:
                placeholder_name = mapping["placeholder_name"]
                mapping_info = mapping["mapping_info"]

                # 将映射信息转换为需要的格式
                mappings[placeholder_name] = {
                    "tool": mapping_info.get("tool", mapping["tool_name"]),
                    "description": mapping_info.get("description", mapping.get("description", "")),
                    "tool_id": mapping["tool_id"],
                    "server_id": mapping["server_id"],
                    "server_display_name": mapping["server_display_name"],
                }

            # 缓存映射关系（1小时）
            if mappings:
                cache_service.set_json(cache_key, mappings, ttl=3600)
                logger.info(f"从数据库加载了 {len(mappings)} 个占位符映射关系")
            else:
                # 如果数据库中没有任何占位符映射配置，记录警告信息
                logger.warning("数据库中没有配置任何占位符映射关系，请通过数据库配置占位符映射")

            return mappings

        except Exception as e:
            logger.error(f"从数据库获取占位符映射失败: {e}")
            logger.warning("占位符映射完全依赖数据库动态获取，请检查数据库连接和配置")
            # 返回空映射，不使用硬编码回退
            return {}

    async def call_smart_mcp_for_placeholders(
        self,
        agent_id: str,
        placeholders: List[str],
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        基于占位符智能调用MCP服务获取数据

        Args:
            agent_id: Agent ID
            placeholders: 模板中的占位符列表
            context_data: 上下文数据

        Returns:
            Dict[str, Any]: 智能获取的MCP数据
        """
        logger.info(f"Agent {agent_id} 开始智能MCP数据获取，占位符: {placeholders}")

        # 从数据库获取占位符到MCP工具的映射关系
        # 使用已存在的db会话
        placeholder_mappings = await self.get_placeholder_mappings_from_db(self.db)

        # 分析需要的占位符
        needed_data = {}
        for placeholder in placeholders:
            placeholder_name = placeholder.replace("{{", "").replace("}}", "")
            if placeholder_name in placeholder_mappings:
                tool_info = placeholder_mappings[placeholder_name]
                needed_data[placeholder_name] = tool_info
                logger.info(
                    f"占位符 {placeholder_name} → MCP工具: {tool_info['tool']} ({tool_info['description']})"
                )

        if not needed_data:
            logger.info(f"Agent {agent_id} 没有需要通过MCP获取的占位符")
            logger.info(f"当前数据库中配置的占位符映射: {list(placeholder_mappings.keys())}")
            return {
                "success": True,
                "data": {},
                "summary": "没有需要MCP数据的占位符",
                "processed_placeholders": [],
                "available_mappings": list(placeholder_mappings.keys()),
            }

        # 获取启用的MCP服务器
        enabled_servers = await self.get_enabled_mcp_servers()
        if not enabled_servers:
            logger.warning(f"Agent {agent_id} 没有启用的MCP服务器")
            return {
                "success": False,
                "data": {},
                "summary": "没有启用的MCP服务器",
                "processed_placeholders": list(needed_data.keys()),
            }

        # 寻找tushare服务器
        tushare_server = None
        for server in enabled_servers:
            if (
                "tushare" in server.qualified_name.lower()
                or "tushare" in server.display_name.lower()
            ):
                tushare_server = server
                break

        if not tushare_server:
            logger.warning(f"Agent {agent_id} 没有找到tushare MCP服务器")
            return {
                "success": False,
                "data": {},
                "summary": "没有找到tushare MCP服务器",
                "processed_placeholders": list(needed_data.keys()),
            }

        logger.info(f"Agent {agent_id} 找到tushare服务器: {tushare_server.display_name}")

        # 调用tushare工具获取数据
        mcp_data = {}
        successful_calls = 0
        failed_calls = 0

        for placeholder_name, tool_info in needed_data.items():
            try:
                logger.info(
                    f"Agent {agent_id} 调用MCP工具: {tool_info['tool']} - {tool_info['description']}"
                )

                # 【策略变更】优先从MCP API获取
                try:
                    # 首先尝试调用真正的MCP API
                    tool_result = await self._call_single_tushare_tool(
                        tushare_server, tool_info["tool"], placeholder_name, context_data
                    )

                    if tool_result.get("success"):
                        data = tool_result.get("data")
                        mcp_data[placeholder_name] = data
                        successful_calls += 1

                        # 【将成功获取的数据存储到Redis缓存】
                        if data:  # 确保数据不为None
                            try:
                                # 根据占位符类型决定缓存策略
                                cache_strategy = _get_cache_strategy(placeholder_name)
                                if cache_strategy == "global":
                                    # 全局共享缓存（所有Agent共用）
                                    cache_service.set_mcp_global_data(placeholder_name, data)
                                    logger.info(
                                        f"Agent {agent_id} {placeholder_name} 数据已存储到全局缓存（所有Agent共享）"
                                    )
                                else:
                                    # Agent特定缓存
                                    cache_service.set_mcp_data(agent_id, placeholder_name, data)
                                    logger.info(
                                        f"Agent {agent_id} {placeholder_name} 数据已存储到Agent特定缓存"
                                    )
                            except Exception as cache_error:
                                logger.warning(f"Agent {agent_id} Redis缓存存储失败: {cache_error}")

                        logger.info(f"Agent {agent_id} 成功从MCP API获取 {placeholder_name} 数据")
                    else:
                        failed_calls += 1
                        logger.warning(
                            f"Agent {agent_id} MCP API调用失败: {tool_result.get('error', '未知错误')}"
                        )

                        # 【MCP失败时，尝试从Redis获取回退数据】
                        logger.info(f"Agent {agent_id} MCP API失败，尝试从Redis缓存回退...")
                        cache_strategy = _get_cache_strategy(placeholder_name)
                        if cache_strategy == "global":
                            fallback_data = cache_service.get_mcp_global_data(placeholder_name)
                            logger.info(
                                f"Agent {agent_id} 从全局缓存获取 {placeholder_name} 回退数据"
                            )
                        else:
                            fallback_data = cache_service.get_mcp_data(agent_id, placeholder_name)
                            logger.info(
                                f"Agent {agent_id} 从Agent特定缓存获取 {placeholder_name} 回退数据"
                            )
                        if fallback_data:
                            logger.info(
                                f"Agent {agent_id} 从Redis缓存成功获取 {placeholder_name} 回退数据"
                            )
                            mcp_data[placeholder_name] = fallback_data
                            successful_calls += 1
                            failed_calls -= 1  # 回退成功，失败计数减1
                        else:
                            logger.warning(
                                f"Agent {agent_id} Redis缓存中也没有 {placeholder_name} 数据"
                            )

                except Exception as mcp_error:
                    failed_calls += 1
                    logger.error(f"Agent {agent_id} MCP API调用异常: {mcp_error}")

                    # 【异常时尝试Redis回退】
                    logger.info(f"Agent {agent_id} MCP API异常，尝试从Redis缓存回退...")
                    cache_strategy = _get_cache_strategy(placeholder_name)
                    if cache_strategy == "global":
                        fallback_data = cache_service.get_mcp_global_data(placeholder_name)
                        logger.info(f"Agent {agent_id} 从全局缓存获取 {placeholder_name} 回退数据")
                    else:
                        fallback_data = cache_service.get_mcp_data(agent_id, placeholder_name)
                        logger.info(
                            f"Agent {agent_id} 从Agent特定缓存获取 {placeholder_name} 回退数据"
                        )
                    if fallback_data:
                        logger.info(
                            f"Agent {agent_id} 从Redis缓存成功获取 {placeholder_name} 回退数据"
                        )
                        mcp_data[placeholder_name] = fallback_data
                        successful_calls += 1
                        failed_calls -= 1
                    else:
                        logger.warning(
                            f"Agent {agent_id} Redis缓存中也没有 {placeholder_name} 数据"
                        )

            except Exception as e:
                failed_calls += 1
                logger.error(f"Agent {agent_id} 处理占位符 {placeholder_name} 异常: {e}")

        # 记录获取的所有数据到日志
        for placeholder_name, data in mcp_data.items():
            logger.info(
                f"Agent {agent_id} MCP数据 [{placeholder_name}]: {str(data)[:500]}{'...' if len(str(data)) > 500 else ''}"
            )

        summary = {
            "total_placeholders": len(placeholders),
            "mcp_needed_placeholders": len(needed_data),
            "successful_mcp_calls": successful_calls,
            "failed_mcp_calls": failed_calls,
            "data_fields_obtained": list(mcp_data.keys()),
        }

        logger.info(f"Agent {agent_id} 智能MCP数据获取完成: {summary}")

        return {
            "success": successful_calls > 0,
            "data": mcp_data,
            "summary": summary,
            "processed_placeholders": list(needed_data.keys()),
        }

    async def _call_single_tushare_tool(
        self,
        server: MCPServerResponse,
        tool_name: str,
        placeholder_name: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        调用单个tushare工具 - 真正的HTTP调用

        Args:
            server: MCP服务器
            tool_name: 工具名称
            placeholder_name: 占位符名称
            context_data: 上下文数据

        Returns:
            Dict[str, Any]: 工具调用结果
        """
        start_time = datetime.now()

        try:
            # 获取服务器连接信息
            connection = server.connections[0] if server.connections else None
            if not connection or connection.connection_type != "streamableHTTP":
                raise ValueError(
                    f"不支持的连接类型: {connection.connection_type if connection else 'None'}"
                )

            server_url = connection.command  # http://127.0.0.1:19899/mcp
            if not server_url:
                raise ValueError("Server URL is None")

            # 构建MCP协议请求
            request_id = f"mcp_{int(datetime.now().timestamp() * 1000)}"
            mcp_request = {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": self._build_tool_arguments(
                        tool_name, placeholder_name, context_data
                    ),
                },
            }

            logger.info(f"Agent调用MCP工具: {tool_name} -> {server_url}")

            # 发起真正的HTTP请求
            async with httpx.AsyncClient(timeout=30.0) as client:
                # 先发送初始化请求（按照MCP协议规范）
                init_request = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "AI-Agent", "version": "1.0.0"},
                    },
                }

                logger.info(f"发送MCP初始化请求到: {server_url}")
                init_response = await client.post(
                    server_url,
                    json=init_request,
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                    },
                )

                if init_response.status_code != 200:
                    logger.error(
                        f"MCP初始化失败: {init_response.status_code} - {init_response.text}"
                    )
                    raise httpx.HTTPStatusError(
                        f"MCP服务初始化失败: {init_response.status_code}",
                        request=init_response.request,
                        response=init_response,
                    )

                # 解析初始化响应
                init_result = self._parse_sse_response(init_response.text)
                if "error" in init_result:
                    raise ValueError(f"MCP初始化失败: {init_result['error']}")

                logger.info(f"MCP初始化成功: {server_url}")

                # 从响应头中提取session_id
                session_id = init_response.headers.get("mcp-session-id")
                if session_id:
                    logger.info(f"从响应头获取到session_id: {session_id}")
                else:
                    logger.warning("未从响应头中获取到session_id")
                    session_id = f"temp_session_{int(datetime.now().timestamp())}"
                    logger.info(f"使用临时session_id: {session_id}")

                # 将session_id添加到HTTP头中，而不是JSON请求中
                request_headers = {
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                    "mcp-session-id": session_id,
                }
                logger.info(f"使用HTTP头中的session_id: {session_id}")

                # 然后发送工具调用请求（使用HTTP头中的session_id）
                logger.info(f"Agent调用MCP工具: {tool_name} -> {server_url}")
                response = await client.post(
                    server_url,
                    json=mcp_request,
                    headers=request_headers,
                )

                if response.status_code != 200:
                    raise httpx.HTTPStatusError(
                        f"MCP服务响应错误: {response.status_code} - {response.text}",
                        request=response.request,
                        response=response,
                    )

                # 解析SSE格式的MCP响应
                mcp_response = self._parse_sse_response(response.text)

                # 检查MCP协议响应格式
                if "error" in mcp_response:
                    raise ValueError(f"MCP工具调用失败: {mcp_response['error']}")

                # 提取工具结果
                tool_result = mcp_response.get("result", {})
                content = tool_result.get("content", [])

                # 解析工具返回的内容
                parsed_data = self._parse_tool_result(content, tool_name, placeholder_name)

                duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
                logger.info(f"MCP工具调用成功: {tool_name} (耗时: {duration_ms}ms)")

                return {
                    "success": True,
                    "data": parsed_data,
                    "duration_ms": duration_ms,
                    "raw_response": mcp_response,
                }

        except Exception as e:
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            logger.error(f"MCP工具调用失败: {tool_name} - {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "duration_ms": duration_ms,
            }

    def _build_tool_arguments(
        self,
        tool_name: str,
        placeholder_name: str,
        context_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """构建工具参数 - 修复日期和数据源问题"""

        base_args = {}

        # 计算合理的日期范围 - 使用最近有数据的交易日
        # 当前时间是2026年1月16日，需要往回找交易日
        base_date = datetime(2026, 1, 16)  # 当前日期
        end_date = base_date.strftime("%Y%m%d")

        # 往前推3个交易日获取数据
        trade_start_date = (base_date - timedelta(days=10)).strftime("%Y%m%d")

        # 根据占位符类型设置参数
        if placeholder_name == "market_overview":
            # get_index_daily 需要 ts_code (必需)
            base_args = {
                "ts_code": "000001.SH",  # 上证指数
                "start_date": trade_start_date,  # 动态计算的开始日期
                "end_date": end_date,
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
                    "start_date": trade_start_date,
                    "end_date": end_date,
                }
            else:
                base_args = {
                    "ts_code": "000001.SH,600036.SH,600519.SH",  # 默认热门股票
                    "start_date": trade_start_date,
                    "end_date": end_date,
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
                "ts_code": "000001.SH,600036.SH,600519.SH",  # 使用热门股票
                "start_date": trade_start_date,
                "end_date": end_date,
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
                "ts_code": "000001.SH,000002.SH,600036.SH",  # 常用股票代码
            }
        elif placeholder_name == "news_sentiment":
            # get_news 需要 ts_code (必需) 和日期范围
            base_args = {
                "ts_code": "000001.SH,600036.SH,600519.SH",  # 热门股票
                "start_date": trade_start_date,
                "end_date": end_date,
                "limit": 20,
            }
        else:
            # 默认参数
            base_args = {
                "ts_code": "000001.SH",
                "start_date": trade_start_date,
                "end_date": end_date,
            }

        return base_args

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
