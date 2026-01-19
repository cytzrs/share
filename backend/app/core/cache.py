"""Redis缓存模块

提供统一的缓存接口，支持：
- 用户登录Token缓存
- 股票实时数据缓存
- 通用键值缓存
- MCP数据缓存
"""

import json
import logging
from datetime import timedelta
from typing import Any, Optional, Union
from functools import wraps

import redis
from redis import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)

# Redis连接池（单例）
_redis_pool: Optional[redis.ConnectionPool] = None
_redis_client: Optional[Redis] = None


def get_redis_pool() -> redis.ConnectionPool:
    """获取Redis连接池（单例）"""
    global _redis_pool
    if _redis_pool is None:
        _redis_pool = redis.ConnectionPool(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD or None,
            decode_responses=True,
            max_connections=20,
            socket_timeout=5,
            socket_connect_timeout=5,
        )
    return _redis_pool


def get_redis() -> Redis:
    """获取Redis客户端（单例）"""
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis(connection_pool=get_redis_pool())
    return _redis_client


def close_redis():
    """关闭Redis连接"""
    global _redis_client, _redis_pool
    if _redis_client:
        _redis_client.close()
        _redis_client = None
    if _redis_pool:
        _redis_pool.disconnect()
        _redis_pool = None


# ============ 缓存键前缀 ============


class CacheKeys:
    """缓存键前缀常量"""

    # 用户Token
    TOKEN = "token:"
    # 股票实时行情
    STOCK_QUOTE = "stock:quote:"
    # 股票基本信息
    STOCK_INFO = "stock:info:"
    # K线数据
    STOCK_KLINE = "stock:kline:"
    # 资金流向
    STOCK_CAPITAL_FLOW = "stock:capital_flow:"
    # 资金分布
    STOCK_CAPITAL_DIST = "stock:capital_dist:"
    # 公司简介
    STOCK_PROFILE = "stock:profile:"
    # 股东信息
    STOCK_SHAREHOLDERS = "stock:shareholders:"
    # 股票新闻
    STOCK_NEWS = "stock:news:"
    # 机构评级
    STOCK_RATINGS = "stock:ratings:"
    # 财务指标
    STOCK_FINANCIALS = "stock:financials:"
    # 资产负债表
    STOCK_BALANCE_SHEET = "stock:balance_sheet:"
    # 现金流量表
    STOCK_CASH_FLOW = "stock:cash_flow:"
    # AI分析结果
    STOCK_AI_ANALYSIS = "stock:ai_analysis:"
    # 市场数据
    MARKET_DATA = "market:"
    # MCP相关缓存键
    MCP_DATA = "mcp:"  # MCP服务缓存数据
    MCP_SERVER = "mcp:server:"  # MCP服务器信息
    MCP_TOOLS = "mcp:tools:"  # MCP工具列表


# ============ 缓存TTL配置（秒） ============


class CacheTTL:
    """缓存过期时间配置"""

    # Token: 3天
    TOKEN = 3 * 24 * 60 * 60
    # 实时行情: 30秒（交易时间内频繁更新）
    STOCK_QUOTE = 30
    # 股票基本信息: 1天
    STOCK_INFO = 24 * 60 * 60
    # K线数据: 5分钟
    STOCK_KLINE = 5 * 60
    # 资金流向: 5分钟
    STOCK_CAPITAL_FLOW = 5 * 60
    # 资金分布: 5分钟
    STOCK_CAPITAL_DIST = 5 * 60
    # 公司简介: 1天
    STOCK_PROFILE = 24 * 60 * 60
    # 股东信息: 1小时
    STOCK_SHAREHOLDERS = 60 * 60
    # 股票新闻: 10分钟
    STOCK_NEWS = 10 * 60
    # 机构评级: 1小时
    STOCK_RATINGS = 60 * 60
    # 财务指标: 1小时
    STOCK_FINANCIALS = 60 * 60
    # 资产负债表: 1小时
    STOCK_BALANCE_SHEET = 60 * 60
    # 现金流量表: 1小时
    STOCK_CASH_FLOW = 60 * 60
    # AI分析: 4小时
    STOCK_AI_ANALYSIS = 4 * 60 * 60
    # 市场数据: 5分钟
    MARKET_DATA = 5 * 60
    # MCP数据: 7天过期（平衡数据时效性和缓存效率）
    MCP_DATA = 7 * 24 * 60 * 60  # 7天 = 604800秒
    # MCP服务器信息: 7天过期
    MCP_SERVER = 7 * 24 * 60 * 60
    # MCP工具列表: 7天过期
    MCP_TOOLS = 7 * 24 * 60 * 60


# ============ 缓存服务类 ============


class CacheService:
    """缓存服务"""

    def __init__(self):
        self._redis: Optional[Redis] = None

    @property
    def redis(self) -> Redis:
        """获取Redis客户端"""
        if self._redis is None:
            self._redis = get_redis()
        return self._redis

    def _is_available(self) -> bool:
        """检查Redis是否可用"""
        try:
            self.redis.ping()
            return True
        except Exception as e:
            logger.warning(f"Redis不可用: {e}")
            return False

    # ============ 通用方法 ============

    def get(self, key: str) -> Optional[str]:
        """获取缓存值"""
        try:
            return self.redis.get(key)
        except Exception as e:
            logger.error(f"Redis GET失败 [{key}]: {e}")
            return None

    def set(
        self,
        key: str,
        value: str,
        ttl: Optional[int] = None,
    ) -> bool:
        """设置缓存值"""
        try:
            if ttl:
                self.redis.setex(key, ttl, value)
            else:
                self.redis.set(key, value)
            return True
        except Exception as e:
            logger.error(f"Redis SET失败 [{key}]: {e}")
            return False

    def delete(self, key: str) -> bool:
        """删除缓存"""
        try:
            self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Redis DELETE失败 [{key}]: {e}")
            return False

    def get_json(self, key: str) -> Optional[Any]:
        """获取JSON缓存值"""
        try:
            value = self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis GET JSON失败 [{key}]: {e}")
            return None

    def set_json(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置JSON缓存值"""
        try:
            json_value = json.dumps(value, ensure_ascii=False)
            if ttl:
                self.redis.setex(key, ttl, json_value)
            else:
                self.redis.set(key, json_value)
            return True
        except Exception as e:
            logger.error(f"Redis SET JSON失败 [{key}]: {e}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """删除匹配模式的所有键"""
        try:
            keys = self.redis.keys(pattern)
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Redis DELETE PATTERN失败 [{pattern}]: {e}")
            return 0

    # ============ Token相关方法 ============

    def set_token(self, token: str, user_data: dict, ttl: int = CacheTTL.TOKEN) -> bool:
        """存储Token"""
        key = f"{CacheKeys.TOKEN}{token}"
        return self.set_json(key, user_data, ttl)

    def get_token(self, token: str) -> Optional[dict]:
        """获取Token数据"""
        key = f"{CacheKeys.TOKEN}{token}"
        return self.get_json(key)

    def refresh_token(self, token: str, ttl: int = CacheTTL.TOKEN) -> bool:
        """刷新Token过期时间"""
        key = f"{CacheKeys.TOKEN}{token}"
        try:
            return bool(self.redis.expire(key, ttl))
        except Exception as e:
            logger.error(f"Token刷新失败: {e}")
            return False

    def delete_token(self, token: str) -> bool:
        """删除Token"""
        key = f"{CacheKeys.TOKEN}{token}"
        return self.delete(key)

    # ============ MCP相关缓存方法 ============

    def get_mcp_data(self, agent_id: str, placeholder: str) -> Optional[Any]:
        """获取MCP数据缓存"""
        key = f"{CacheKeys.MCP_DATA}{agent_id}:{placeholder}"
        return self.get_json(key)

    def set_mcp_data(self, agent_id: str, placeholder: str, data: Any) -> bool:
        """设置MCP数据缓存"""
        key = f"{CacheKeys.MCP_DATA}{agent_id}:{placeholder}"
        ttl = CacheTTL.MCP_DATA
        return self.set_json(key, data, ttl)

    def get_mcp_servers(self) -> Optional[dict]:
        """获取MCP服务器信息缓存"""
        key = f"{CacheKeys.MCP_SERVER}list"
        return self.get_json(key)

    def set_mcp_servers(self, servers: dict) -> bool:
        """设置MCP服务器信息缓存"""
        key = f"{CacheKeys.MCP_SERVER}list"
        ttl = CacheTTL.MCP_SERVER
        return self.set_json(key, servers, ttl)

    def get_mcp_tools(self, server_name: str) -> Optional[dict]:
        """获取MCP工具列表缓存"""
        key = f"{CacheKeys.MCP_TOOLS}{server_name}"
        return self.get_json(key)

    def set_mcp_tools(self, server_name: str, tools: dict) -> bool:
        """设置MCP工具列表缓存"""
        key = f"{CacheKeys.MCP_TOOLS}{server_name}"
        ttl = CacheTTL.MCP_TOOLS
        return self.set_json(key, tools, ttl)

    # ============ 全局MCP缓存方法（所有Agent共享） ============

    def get_mcp_global_data(self, placeholder: str) -> Optional[Any]:
        """获取全局MCP数据缓存（所有Agent共享）"""
        key = f"{CacheKeys.MCP_DATA}{placeholder}"  # 没有agent_id前缀
        return self.get_json(key)

    def set_mcp_global_data(self, placeholder: str, data: Any) -> bool:
        """设置全局MCP数据缓存（所有Agent共享）"""
        key = f"{CacheKeys.MCP_DATA}{placeholder}"  # 没有agent_id前缀
        ttl = CacheTTL.MCP_DATA  # 使用相同的TTL策略
        return self.set_json(key, data, ttl)

    def clear_agent_mcp_cache(self, agent_id: str) -> bool:
        """清理指定Agent的MCP缓存"""
        pattern = f"{CacheKeys.MCP_DATA}{agent_id}:*"
        try:
            deleted_count = self.delete_pattern(pattern)
            logger.info(f"清理Agent {agent_id} 的MCP缓存，删除 {deleted_count} 个键")
            return True
        except Exception as e:
            logger.error(f"清理Agent {agent_id} 的MCP缓存失败: {e}")
            return False

    def clear_global_mcp_cache(self) -> bool:
        """清理全局MCP缓存（所有Agent共享）"""
        pattern = f"{CacheKeys.MCP_DATA}*"  # 只匹配没有agent_id前缀的全局缓存
        try:
            # 获取所有全局MCP缓存键
            all_global_keys = self.redis.keys(pattern)
            # 只删除全局缓存键（不包含冒号分隔的agent_id部分）
            global_keys_to_delete = [key for key in all_global_keys if key.count(":") == 1]
            deleted_count = 0
            if global_keys_to_delete:
                deleted_count = self.redis.delete(*global_keys_to_delete)
            logger.info(f"清理全局MCP缓存，删除 {deleted_count} 个键")
            return True
        except Exception as e:
            logger.error(f"清理全局MCP缓存失败: {e}")
            return False


# 全局缓存服务实例
cache_service = CacheService()
