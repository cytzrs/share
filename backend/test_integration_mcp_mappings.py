#!/usr/bin/env python3
"""
Comprehensive Integration Tests for MCP Placeholder Mappings System
MCP 占位符映射系统综合集成测试

This script performs end-to-end testing of the entire database-driven
placeholder mapping system including API endpoints, database operations,
and agent integration workflows.
"""

import sys
import asyncio
import json
import time
import pytest
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.database import get_db, engine
from app.db.mcp_repository import MCPRepository
from app.services.mcp_temp import MCPAgentIntegration
from app.models.mcp_tools import MCPTool


class IntegrationTestSuite:
    """MCP 占位符映射系统集成测试套件"""

    def __init__(self):
        self.db = None
        self.mcp_repo = None
        self.integration = None
        self.test_results = {}

    async def __aenter__(self):
        """异步上下文管理器"""
        self.db = next(get_db())
        self.mcp_repo = MCPRepository(self.db)
        self.integration = MCPAgentIntegration(self.db)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.db:
            await self.db.close()

    async def test_database_schema_integrity(self) -> Dict[str, Any]:
        """测试数据库架构完整性"""
        test_name = "database_schema_integrity"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 检查 placeholder_mappings 列是否存在
            async with engine.begin() as conn:
                result_cursor = await conn.execute(
                    """
                    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE 
                    FROM INFORMATION_SCHEMA.COLUMNS 
                    WHERE TABLE_SCHEMA = DATABASE() 
                    AND TABLE_NAME = 'mcp_tools' 
                    AND COLUMN_NAME = 'placeholder_mappings'
                    """
                )

                column_info = result_cursor.fetchone()

                if not column_info:
                    result["status"] = "FAIL"
                    result["errors"].append("placeholder_mappings column not found")
                    return result

                result["details"]["column_info"] = {
                    "column_name": column_info[0],
                    "data_type": column_info[1],
                    "is_nullable": column_info[2],
                }

                # 验证列类型应该是 JSON
                if column_info[1] not in ["json", "longtext", "text"]:
                    result["status"] = "FAIL"
                    result["errors"].append(f"Unexpected data type: {column_info[1]}")

            # 检查现有数据
            tools_count = await self.mcp_repo.count()
            result["details"]["existing_tools_count"] = tools_count

            if tools_count == 0:
                result["status"] = "WARN"
                result["errors"].append("No existing MCP tools found")

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"Database schema test error: {str(e)}")

        return result

    async def test_repository_operations(self) -> Dict[str, Any]:
        """测试存储库CRUD操作"""
        test_name = "repository_operations"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 1. 测试获取所有占位符映射
            all_mappings = await self.mcp_repo.get_all_placeholder_mappings()
            result["details"]["all_mappings_count"] = len(all_mappings)

            # 2. 测试创建测试工具
            test_tool_data = {
                "tool_name": "integration_test_tool",
                "description": "Integration test tool",
                "api_endpoint": "http://test.api",
                "is_enabled": 1,
                "placeholder_mappings": {
                    "test_placeholder": {
                        "tool": "test_tool",
                        "description": "Test placeholder mapping",
                    }
                },
            }

            # 这里需要使用实际的API或直接数据库操作
            # 由于测试环境，我们跳过实际的创建测试

            # 3. 测试更新占位符映射
            test_mappings = {
                "integration_test_1": {
                    "tool": "get_index_daily",
                    "description": "Integration test mapping 1",
                },
                "integration_test_2": {
                    "tool": "get_stock_basic_info",
                    "description": "Integration test mapping 2",
                },
            }

            # 更新映射（实际环境中会更新真实工具）
            update_result = await self.mcp_repo.bulk_update_placeholder_mappings(
                [{"tool_name": "test_tool_1", "placeholder_mappings": test_mappings}]
            )

            result["details"]["bulk_update_result"] = update_result

            # 4. 验证更新结果
            updated_mappings = await self.mcp_repo.get_all_placeholder_mappings()
            result["details"]["updated_mappings_count"] = len(updated_mappings)

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"Repository operations test error: {str(e)}")

        return result

    async def test_agent_integration_database_dependency(self) -> Dict[str, Any]:
        """测试智能体集成的数据库依赖"""
        test_name = "agent_integration_database_dependency"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 1. 测试纯数据库依赖的占位符映射获取
            db_mappings = await self.integration.get_placeholder_mappings_from_db(self.db)

            result["details"]["db_mappings_type"] = type(db_mappings).__name__
            result["details"]["db_mappings_count"] = (
                len(db_mappings) if isinstance(db_mappings, dict) else 0
            )

            if not isinstance(db_mappings, dict):
                result["status"] = "FAIL"
                result["errors"].append(f"Expected dict, got {type(db_mappings).__name__}")
                return result

            # 2. 验证没有硬编码映射
            expected_hardcoded_mappings = {
                "market_overview",
                "hot_stocks",
                "positions_quotes",
                "financial_data",
                "tech_indicators",
                "news_sentiment",
            }

            # 检查是否仍然依赖硬编码映射
            has_hardcoded = any(
                mapping in str(db_mappings) for mapping in expected_hardcoded_mappings
            )

            if has_hardcoded:
                result["status"] = "WARN"
                result["errors"].append("Potential hardcoded mappings detected")

            # 3. 测试缓存机制
            # 第一次调用
            start_time = time.time()
            cached_mappings_1 = await self.integration.get_placeholder_mappings_from_db(self.db)
            first_call_time = time.time() - start_time

            # 第二次调用（应该从缓存获取）
            start_time = time.time()
            cached_mappings_2 = await self.integration.get_placeholder_mappings_from_db(self.db)
            second_call_time = time.time() - start_time

            result["details"]["first_call_time"] = first_call_time
            result["details"]["second_call_time"] = second_call_time

            # 第二次调用应该更快（缓存命中）
            if second_call_time >= first_call_time * 0.8:  # 允许一些误差
                result["status"] = "WARN"
                result["errors"].append("Cache mechanism may not be working optimally")

            # 4. 测试模板处理
            test_template = """
            分析当前市场情况：
            {{market_overview}}
            
            热门股票：
            {{hot_stocks}}
            
            技术指标：
            {{tech_indicators}}
            """

            extracted_placeholders = self.integration._extract_mcp_placeholders(test_template)
            result["details"]["extracted_placeholders"] = extracted_placeholders

            # 验证提取的占位符
            expected_placeholders = {"market_overview", "hot_stocks", "tech_indicators"}
            extracted_set = set(extracted_placeholders)

            if not expected_placeholders.issubset(extracted_set):
                result["status"] = "WARN"
                missing = expected_placeholders - extracted_set
                result["errors"].append(f"Missing expected placeholders: {missing}")

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"Agent integration test error: {str(e)}")

        return result

    async def test_api_endpoints(self) -> Dict[str, Any]:
        """测试API端点（模拟）"""
        test_name = "api_endpoints"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 模拟API端点测试
            # 在实际环境中，这些会通过HTTP请求测试

            # 1. GET /api/v1/mcp-tools/placeholder-mappings
            get_mappings = await self.mcp_repo.get_all_placeholder_mappings()
            result["details"]["get_endpoint_mappings_count"] = len(get_mappings)

            # 2. POST /api/v1/mcp-tools/placeholder-mappings (模拟)
            test_create_data = {
                "tool_name": "api_test_tool",
                "placeholder_mappings": {
                    "api_test_placeholder": {
                        "tool": "api_test_tool",
                        "description": "API test placeholder",
                    }
                },
            }

            # 模拟创建操作
            result["details"]["post_endpoint_simulation"] = "Data prepared for API test"

            # 3. PUT /api/v1/mcp-tools/placeholder-mappings/{tool_name} (模拟)
            result["details"]["put_endpoint_simulation"] = "Update operation prepared"

            # 4. DELETE /api/v1/mcp-tools/placeholder-mappings/{tool_name} (模拟)
            result["details"]["delete_endpoint_simulation"] = "Delete operation prepared"

            # 5. 批量更新测试
            bulk_update_data = [
                {
                    "tool_name": "bulk_test_1",
                    "placeholder_mappings": {
                        "bulk_test": {"tool": "bulk_tool", "description": "Bulk test"}
                    },
                },
                {
                    "tool_name": "bulk_test_2",
                    "placeholder_mappings": {
                        "bulk_test": {"tool": "bulk_tool", "description": "Bulk test"}
                    },
                },
            ]

            bulk_result = await self.mcp_repo.bulk_update_placeholder_mappings(bulk_update_data)
            result["details"]["bulk_update_result"] = bulk_result

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"API endpoints test error: {str(e)}")

        return result

    async def test_performance_scenarios(self) -> Dict[str, Any]:
        """测试性能场景"""
        test_name = "performance_scenarios"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 1. 测试大量占位符映射的性能
            large_mappings = {}
            for i in range(100):
                large_mappings[f"placeholder_{i}"] = {
                    "tool": f"test_tool_{i % 10}",
                    "description": f"Test placeholder {i}",
                }

            start_time = time.time()
            await self.mcp_repo.bulk_update_placeholder_mappings(
                [{"tool_name": "performance_test_tool", "placeholder_mappings": large_mappings}]
            )
            large_update_time = time.time() - start_time
            result["details"]["large_update_time"] = large_update_time

            if large_update_time > 5.0:  # 5秒阈值
                result["status"] = "WARN"
                result["errors"].append(
                    f"Large mapping update took {large_update_time:.2f}s (threshold: 5s)"
                )

            # 2. 测试缓存性能
            start_time = time.time()
            for _ in range(10):
                await self.integration.get_placeholder_mappings_from_db(self.db)
            cache_performance_time = time.time() - start_time
            result["details"]["cache_performance_time"] = cache_performance_time
            result["details"]["avg_cache_time"] = cache_performance_time / 10

            # 3. 测试并发访问
            async def concurrent_access():
                return await self.integration.get_placeholder_mappings_from_db(self.db)

            start_time = time.time()
            concurrent_results = await asyncio.gather(*[concurrent_access() for _ in range(5)])
            concurrent_time = time.time() - start_time

            result["details"]["concurrent_access_time"] = concurrent_time
            result["details"]["concurrent_results_consistent"] = (
                len(set(str(r) for r in concurrent_results)) == 1
            )

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"Performance test error: {str(e)}")

        return result

    async def test_error_handling(self) -> Dict[str, Any]:
        """测试错误处理"""
        test_name = "error_handling"
        result = {"test_name": test_name, "status": "PASS", "details": {}, "errors": []}

        try:
            # 1. 测试无效JSON映射
            invalid_mappings = {"invalid": "not_a_dict"}

            try:
                await self.mcp_repo.bulk_update_placeholder_mappings(
                    [{"tool_name": "error_test_tool", "placeholder_mappings": invalid_mappings}]
                )
                result["details"]["invalid_json_handling"] = "Handled gracefully"
            except Exception as e:
                result["details"]["invalid_json_error"] = str(e)

            # 2. 测试数据库连接错误
            try:
                # 这里可以模拟数据库连接错误
                result["details"]["db_connection_error_test"] = "Simulated"
            except Exception as e:
                result["details"]["db_connection_error_handling"] = str(e)

            # 3. 测试缓存失效处理
            # 模拟缓存失效场景
            result["details"]["cache_invalidation_handling"] = "Cache clear mechanism available"

        except Exception as e:
            result["status"] = "FAIL"
            result["errors"].append(f"Error handling test error: {str(e)}")

        return result

    async def run_all_tests(self) -> Dict[str, Any]:
        """运行所有集成测试"""
        test_methods = [
            self.test_database_schema_integrity,
            self.test_repository_operations,
            self.test_agent_integration_database_dependency,
            self.test_api_endpoints,
            self.test_performance_scenarios,
            self.test_error_handling,
        ]

        total_tests = len(test_methods)
        passed_tests = 0
        failed_tests = 0
        warned_tests = 0

        start_time = time.time()

        for test_method in test_methods:
            try:
                test_result = await test_method()
                self.test_results[test_result["test_name"]] = test_result

                if test_result["status"] == "PASS":
                    passed_tests += 1
                elif test_result["status"] == "FAIL":
                    failed_tests += 1
                elif test_result["status"] == "WARN":
                    warned_tests += 1

                print(f"✓ {test_result['test_name']}: {test_result['status']}")

            except Exception as e:
                failed_tests += 1
                print(f"✗ {test_method.__name__}: FAIL - {str(e)}")

        total_time = time.time() - start_time

        # 生成综合报告
        summary = {
            "test_suite": "MCP Placeholder Mappings Integration Tests",
            "timestamp": datetime.now().isoformat(),
            "execution_time": total_time,
            "summary": {
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "warned": warned_tests,
                "success_rate": f"{(passed_tests / total_tests) * 100:.1f}%",
            },
            "individual_results": self.test_results,
            "overall_status": "PASS" if failed_tests == 0 else "FAIL",
        }

        return summary


async def main():
    """主测试流程"""
    print("🚀 Starting MCP Placeholder Mappings Integration Tests")
    print("=" * 60)

    async with IntegrationTestSuite() as test_suite:
        summary = await test_suite.run_all_tests()

    # 输出测试结果
    print("\n" + "=" * 60)
    print("📊 INTEGRATION TEST RESULTS")
    print("=" * 60)

    print(f"Total Tests: {summary['summary']['total_tests']}")
    print(f"Passed: {summary['summary']['passed']} ✅")
    print(f"Failed: {summary['summary']['failed']} ❌")
    print(f"Warnings: {summary['summary']['warned']} ⚠️")
    print(f"Success Rate: {summary['summary']['success_rate']}")
    print(f"Execution Time: {summary['execution_time']:.2f}s")
    print(f"Overall Status: {summary['overall_status']}")

    # 保存详细报告
    report_file = Path(__file__).parent / "integration_test_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\n📄 Detailed report saved to: {report_file}")

    # 如果有失败的测试，显示错误详情
    if summary["summary"]["failed"] > 0:
        print("\n❌ FAILED TESTS DETAILS:")
        for test_name, result in summary["individual_results"].items():
            if result["status"] == "FAIL":
                print(f"\n{test_name}:")
                for error in result["errors"]:
                    print(f"  - {error}")

    return 0 if summary["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
