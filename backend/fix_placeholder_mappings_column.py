#!/usr/bin/env python3
"""
修复缺失的placeholder_mappings字段
"""

import sys
import os

sys.path.append(".")
sys.path.append("/home/studio/adht/share/backend")

import logging
from sqlalchemy import (
    text,
    Column,
    String,
    Integer,
    BigInteger,
    Text,
    JSON,
    TIMESTAMP,
    ForeignKey,
    Index,
    func,
)
from sqlalchemy.orm import Session, relationship

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from app.db.session import engine, SessionLocal
    from app.core.config import settings

    print("✅ 成功导入数据库模块")
except ImportError as e:
    print(f"❌ 导入数据库模块失败: {e}")
    print("尝试直接创建连接...")

    # 备用方案：直接创建连接
    from sqlalchemy import create_engine
    from app.core.config import settings

    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        echo=False,
        connect_args={
            "charset": "utf8mb4",
            "use_unicode": True,
        },
    )
    SessionLocal = None
    print("✅ 使用备用连接方案")


def check_table_structure():
    """检查当前表结构"""
    print("🔍 检查mcp_tools表结构...")

    try:
        with engine.connect() as conn:
            # 检查表是否存在
            result = conn.execute(text("SHOW TABLES LIKE 'mcp_tools'"))
            if not result.fetchone():
                print("❌ mcp_tools表不存在")
                return False

            # 获取表结构
            result = conn.execute(text("DESCRIBE mcp_tools"))
            columns = result.fetchall()

            print("📋 当前表结构:")
            for col in columns:
                print(f"  {col[0]}: {col[1]}")

            # 检查是否有placeholder_mappings字段
            column_names = [col[0] for col in columns]
            if "placeholder_mappings" in column_names:
                print("✅ placeholder_mappings字段已存在")
                return True
            else:
                print("❌ placeholder_mappings字段不存在")
                return False

    except Exception as e:
        print(f"❌ 检查表结构失败: {e}")
        return False


def add_placeholder_mappings_column():
    """添加placeholder_mappings字段"""
    print("🔧 添加placeholder_mappings字段...")

    try:
        with engine.connect() as conn:
            # 检查字段是否已存在
            result = conn.execute(
                text("""
                SELECT COUNT(*) FROM information_schema.COLUMNS 
                WHERE TABLE_SCHEMA = DATABASE() 
                AND TABLE_NAME = 'mcp_tools' 
                AND COLUMN_NAME = 'placeholder_mappings'
            """)
            )

            if result.scalar() > 0:
                print("✅ placeholder_mappings字段已存在")
                return True

            # 添加字段
            print("📝 执行ALTER TABLE语句...")
            conn.execute(
                text("""
                ALTER TABLE mcp_tools 
                ADD COLUMN placeholder_mappings JSON NULL COMMENT '占位符到工具的映射关系'
            """)
            )

            # 提交事务
            conn.commit()

            print("✅ 成功添加placeholder_mappings字段")
            return True

    except Exception as e:
        print(f"❌ 添加字段失败: {e}")
        try:
            conn.rollback()
        except:
            pass
        return False


def verify_changes():
    """验证更改"""
    print("🔍 验证更改结果...")

    try:
        with engine.connect() as conn:
            # 再次检查表结构
            result = conn.execute(text("DESCRIBE mcp_tools"))
            columns = result.fetchall()

            column_names = [col[0] for col in columns]
            if "placeholder_mappings" in column_names:
                print("✅ 字段添加成功")

                # 检查字段详细信息
                result = conn.execute(
                    text("""
                    SELECT COLUMN_NAME, DATA_TYPE, COLUMN_COMMENT, IS_NULLABLE
                    FROM information_schema.COLUMNS 
                    WHERE TABLE_SCHEMA = DATABASE() 
                    AND TABLE_NAME = 'mcp_tools' 
                    AND COLUMN_NAME = 'placeholder_mappings'
                """)
                )

                field_info = result.fetchone()
                if field_info:
                    print(f"📊 字段详情: {field_info}")

                return True
            else:
                print("❌ 字段添加失败")
                return False

    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False


def insert_sample_data():
    """插入示例数据"""
    print("📝 插入示例占位符映射数据...")

    try:
        with engine.connect() as conn:
            # 检查是否有数据
            result = conn.execute(text("SELECT COUNT(*) FROM mcp_tools"))
            tool_count = result.scalar()

            if tool_count == 0:
                print("⚠️ mcp_tools表为空，无法插入示例数据")
                return True

            # 获取现有工具
            result = conn.execute(text("SELECT tool_id, name FROM mcp_tools LIMIT 1"))
            sample_tool = result.fetchone()

            if not sample_tool:
                print("⚠️ 没有可用的工具记录")
                return True

            tool_id, tool_name = sample_tool

            # 插入示例映射数据
            sample_mappings = {
                "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
                "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
            }

            import json

            mappings_json = json.dumps(sample_mappings, ensure_ascii=False)

            conn.execute(
                text("""
                UPDATE mcp_tools 
                SET placeholder_mappings = :mappings 
                WHERE tool_id = :tool_id
            """),
                {"mappings": mappings_json, "tool_id": tool_id},
            )

            conn.commit()
            print(f"✅ 成功为工具 {tool_name} (ID: {tool_id}) 插入示例映射数据")

            return True

    except Exception as e:
        print(f"❌ 插入示例数据失败: {e}")
        try:
            conn.rollback()
        except:
            pass
        return False


def main():
    """主函数"""
    print("🚀 开始修复placeholder_mappings字段")
    print("=" * 50)

    success = True

    try:
        # 1. 检查当前表结构
        if not check_table_structure():
            success = False

        # 2. 添加字段（如果需要）
        if success and not check_table_structure():
            if not add_placeholder_mappings_column():
                success = False

        # 3. 验证更改
        if success:
            if not verify_changes():
                success = False

        # 4. 插入示例数据
        if success:
            insert_sample_data()

    except Exception as e:
        print(f"❌ 修复过程中出现错误: {e}")
        success = False

    print("\n" + "=" * 50)
    if success:
        print("🎉 placeholder_mappings字段修复成功！")
        print("现在可以正常使用占位符映射功能了。")
    else:
        print("❌ placeholder_mappings字段修复失败")
        print("请检查数据库权限和连接。")


if __name__ == "__main__":
    main()
