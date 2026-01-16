#!/usr/bin/env python3
"""
测试Token相关的缓存功能
"""

import asyncio
import sys
import os
from datetime import datetime

# 添加backend路径
sys.path.insert(0, "/home/studio/adht/share/backend")

from app.core.cache import cache_service, CacheKeys, CacheTTL
from app.core.auth import (
    verify_token,
    create_session,
    invalidate_token,
    is_auth_enabled,
)


async def test_token_cache_functionality():
    """测试Token相关缓存功能"""
    print("🧪 测试Token相关缓存功能...")

    try:
        # 检查认证是否启用
        auth_enabled = is_auth_enabled()
        print(f"   认证启用状态: {auth_enabled}")

        if not auth_enabled:
            print("   ⚠️ 认证未启用，跳过Token测试")
            return

        print("\n1️⃣ 测试Redis连接...")
        redis_available = cache_service._is_available()
        print(f"   Redis可用: {redis_available}")

        if not redis_available:
            print("   ⚠️ Redis不可用，跳过测试")
            return

        print("\n2️⃣ 测试Token创建和验证...")
        # 创建测试token
        test_key = "test-admin-key"
        token = create_session(test_key)

        if token:
            print(f"   ✅ Token创建成功: {token[:20]}...")

            # 验证token
            is_valid = verify_token(token)
            print(f"   Token验证结果: {is_valid}")

            # 再次验证（测试刷新功能）
            is_valid_2 = verify_token(token)
            print(f"   第二次验证（刷新测试）: {is_valid_2}")

            # 失效token
            invalidated = invalidate_token(token)
            print(f"   Token失效结果: {invalidated}")

            # 验证失效后的token
            is_valid_after = verify_token(token)
            print(f"   失效后验证: {is_valid_after}")

        else:
            print("   ❌ Token创建失败")

        print("\n3️⃣ 测试直接缓存操作...")
        # 测试直接Token缓存操作
        test_token = "test-token-123"
        test_data = {
            "created_at": datetime.now().isoformat(),
            "admin": True,
            "test": True,
        }

        # 设置Token
        set_result = cache_service.set_token(test_token, test_data, 3600)
        print(f"   直接设置Token: {set_result}")

        # 获取Token
        retrieved_data = cache_service.get_token(test_token)
        print(f"   直接获取Token: {retrieved_data is not None}")

        if retrieved_data:
            print(f"   Token数据匹配: {retrieved_data == test_data}")

        # 刷新Token
        refresh_result = cache_service.refresh_token(test_token, 7200)
        print(f"   刷新Token: {refresh_result}")

        # 删除Token
        delete_result = cache_service.delete_token(test_token)
        print(f"   删除Token: {delete_result}")

        # 验证删除后
        after_delete = cache_service.get_token(test_token)
        print(f"   删除后获取: {after_delete is None}")

        print("\n✅ Token缓存功能测试完成!")

    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_token_cache_functionality())
