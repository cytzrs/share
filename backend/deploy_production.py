#!/usr/bin/env python3
"""
Production Deployment Script for MCP Placeholder Mappings
数据库驱动的 MCP 占位符映射系统生产部署脚本

This script handles the safe deployment of the placeholder mappings feature
including database migration, validation, and rollback capabilities.
"""

import sys
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional
import json
import argparse
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.database import get_db, engine
from app.db.mcp_repository import MCPRepository
from app.models.mcp_tools import MCPTool


class ProductionDeployer:
    """生产环境部署管理器"""

    def __init__(self):
        self.db = None
        self.mcp_repo = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.db = next(get_db())
        self.mcp_repo = MCPRepository(self.db)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.db:
            await self.db.close()

    async def backup_database(self) -> str:
        """备份数据库"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"mcp_tools_backup_{timestamp}.sql"
        backup_path = Path(__file__).parent / "backups" / backup_filename

        # Create backups directory
        backup_path.parent.mkdir(exist_ok=True)

        logger.info(f"Creating database backup: {backup_path}")

        try:
            # Use mysqldump to create backup (requires proper MySQL credentials)
            import subprocess

            cmd = [
                "mysqldump",
                "--single-transaction",
                "--routines",
                "--triggers",
                "--databases",
                "trading_platform",  # Adjust database name
                "--result-file",
                str(backup_path),
            ]

            # Note: In production, ensure proper MySQL credentials are configured
            process = subprocess.run(cmd, capture_output=True, text=True)

            if process.returncode == 0:
                logger.info(f"Database backup created successfully: {backup_path}")
                return str(backup_path)
            else:
                logger.error(f"Backup failed: {process.stderr}")
                raise Exception(f"Backup failed: {process.stderr}")

        except Exception as e:
            logger.error(f"Database backup error: {e}")
            # Continue deployment even if backup fails (can be manual)
            logger.warning("Continuing deployment without automated backup")
            return ""

    async def apply_migration(self) -> bool:
        """应用数据库迁移"""
        migration_file = Path(__file__).parent / "migrations" / "003_add_placeholder_mappings.sql"

        if not migration_file.exists():
            logger.error(f"Migration file not found: {migration_file}")
            return False

        try:
            # Read migration SQL
            with open(migration_file, "r", encoding="utf-8") as f:
                migration_sql = f.read()

            logger.info("Applying database migration...")

            # Execute migration
            async with engine.begin() as conn:
                await conn.execute(text(migration_sql))

            logger.info("Database migration applied successfully")
            return True

        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False

    async def validate_migration(self) -> bool:
        """验证迁移结果"""
        try:
            # Check if column exists
            async with engine.begin() as conn:
                result = await conn.execute(
                    text("""
                        SELECT COLUMN_NAME 
                        FROM INFORMATION_SCHEMA.COLUMNS 
                        WHERE TABLE_SCHEMA = DATABASE() 
                        AND TABLE_NAME = 'mcp_tools' 
                        AND COLUMN_NAME = 'placeholder_mappings'
                    """)
                )

                if not result.fetchone():
                    logger.error(
                        "Migration validation failed: placeholder_mappings column not found"
                    )
                    return False

            # Check existing data
            tools_count = await self.mcp_repo.count()
            logger.info(f"Found {tools_count} MCP tools in database")

            # Update placeholder_mappings for existing tools if needed
            await self._populate_default_mappings()

            logger.info("Migration validation successful")
            return True

        except Exception as e:
            logger.error(f"Migration validation error: {e}")
            return False

    async def _populate_default_mappings(self):
        """为现有工具填充默认占位符映射"""
        try:
            # Get all tools without placeholder mappings
            tools = await self.mcp_repo.get_all()

            default_mappings = {
                "market_overview": {"tool": "get_index_daily", "description": "大盘指数数据"},
                "hot_stocks": {"tool": "get_stock_basic_info", "description": "热门股票数据"},
                "positions_quotes": {"tool": "get_stock_basic_info", "description": "持仓股票报价"},
                "financial_data": {"tool": "get_stock_basic_info", "description": "财务数据"},
                "tech_indicators": {"tool": "get_stock_basic_info", "description": "技术指标"},
                "news_sentiment": {"tool": "get_stock_basic_info", "description": "新闻情绪分析"},
            }

            updated_count = 0
            for tool in tools:
                if not tool.placeholder_mappings or tool.placeholder_mappings == {}:
                    await self.mcp_repo.update_tool_placeholder_mappings(
                        tool.tool_name, default_mappings
                    )
                    updated_count += 1
                    logger.info(f"Updated placeholder_mappings for tool: {tool.tool_name}")

            logger.info(f"Populated default mappings for {updated_count} tools")

        except Exception as e:
            logger.error(f"Error populating default mappings: {e}")

    async def test_integration(self) -> bool:
        """测试MCP集成功能"""
        try:
            # Test database-only dependency
            mappings = await self.mcp_repo.get_all_placeholder_mappings()

            if not mappings:
                logger.warning("No placeholder mappings found in database")
                return False

            # Test cache mechanism
            from app.services.mcp_temp import MCPAgentIntegration

            integration = MCPAgentIntegration(self.db)

            # This should work with pure database dependency
            test_mappings = await integration.get_placeholder_mappings_from_db(self.db)

            if isinstance(test_mappings, dict) and len(test_mappings) > 0:
                logger.info("Integration test successful: database-only dependency confirmed")
                return True
            else:
                logger.error("Integration test failed: no mappings retrieved")
                return False

        except Exception as e:
            logger.error(f"Integration test error: {e}")
            return False

    async def rollback_migration(self) -> bool:
        """回滚迁移"""
        try:
            logger.info("Rolling back migration...")

            rollback_sql = """
                ALTER TABLE mcp_tools DROP COLUMN placeholder_mappings;
            """

            async with engine.begin() as conn:
                await conn.execute(text(rollback_sql))

            logger.info("Migration rollback completed")
            return True

        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False


async def main():
    """主部署流程"""
    parser = argparse.ArgumentParser(description="MCP Placeholder Mappings Production Deployer")
    parser.add_argument(
        "--action",
        choices=["deploy", "rollback", "validate"],
        default="deploy",
        help="Deployment action",
    )
    parser.add_argument(
        "--skip-backup", action="store_true", help="Skip database backup (not recommended)"
    )
    parser.add_argument("--force", action="store_true", help="Force deployment without validation")

    args = parser.parse_args()

    async with ProductionDeployer() as deployer:
        if args.action == "deploy":
            logger.info("Starting production deployment...")

            # Step 1: Backup database
            if not args.skip_backup:
                backup_path = await deployer.backup_database()
                if backup_path:
                    logger.info(f"Database backed up to: {backup_path}")

            # Step 2: Apply migration
            if not await deployer.apply_migration():
                logger.error("Migration failed. Deployment aborted.")
                return 1

            # Step 3: Validate migration
            if not args.force:
                if not await deployer.validate_migration():
                    logger.error("Migration validation failed. Rolling back...")
                    await deployer.rollback_migration()
                    return 1

            # Step 4: Test integration
            if not args.force:
                if not await deployer.test_integration():
                    logger.error("Integration test failed. Manual verification required.")
                    return 1

            logger.info("Production deployment completed successfully!")

        elif args.action == "rollback":
            logger.info("Starting migration rollback...")
            if await deployer.rollback_migration():
                logger.info("Migration rollback completed successfully!")
            else:
                logger.error("Migration rollback failed!")
                return 1

        elif args.action == "validate":
            logger.info("Validating current deployment...")
            if await deployer.validate_migration():
                logger.info("Validation successful!")
            else:
                logger.error("Validation failed!")
                return 1

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
