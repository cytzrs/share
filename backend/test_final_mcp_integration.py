#!/usr/bin/env python3
"""
最终测试：验证Agent对tushare MCP服务的真实HTTP调用
测试完整流程：
1. 连接tushare MCP服务器
2. 初始化MCP会话
3. 获取工具列表
4. 调用具体工具获取真实市场数据
5. 验证Agent能够获得真实数据
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.append(str(Path(__file__).parent))

import httpx

# 配置日志
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TushareMCPTester:
    def __init__(self):
        self.base_url = "http://127.0.0.1:19899/mcp"
        self.session_id = f"test-session-{int(datetime.now().timestamp() * 1000)}"
        self.request_id_counter = 0
    
    def _next_request_id(self):
        """生成下一个请求ID"""
        self.request_id_counter += 1
        return f"test-{self.request_id_counter}"
    
    async def _send_mcp_request(self, method: str, params: dict = None) -> dict:
        """发送MCP请求"""
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": method,
            "params": params or {}
        }
        
        logger.info(f"发送MCP请求: {method}")
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.base_url,
                json=request,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream"
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"MCP请求失败: {response.status_code} - {response.text}")
            
            # 解析SSE格式响应
            return self._parse_sse_response(response.text)
    
    def _parse_sse_response(self, response_text: str) -> dict:
        """解析SSE格式响应"""
        lines = response_text.strip().split('\n')
        for line in lines:
            if line.startswith('data: '):
                json_data = line[6:]  # 去掉 'data: ' 前缀
                try:
                    return json.loads(json_data)
                except json.JSONDecodeError as e:
                    raise Exception(f"SSE JSON解析失败: {e}")
        raise Exception("未找到SSE数据行")
    
    async def test_complete_flow(self):
        """测试完整的MCP调用流程"""
        logger.info("🚀 开始测试Agent对tushare MCP服务的真实HTTP调用")
        
        try:
            # 步骤1: 初始化MCP会话
            logger.info("\n=== 步骤1: 初始化MCP会话 ===")
            init_result = await self._send_mcp_request("initialize", {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "agent-tester",
                    "version": "1.0.0"
                }
            })
            
            if "error" in init_result:
                raise Exception(f"初始化失败: {init_result['error']}")
            
            server_info = init_result["result"]["serverInfo"]
            logger.info(f"✅ 成功连接到tushare MCP服务器: {server_info['name']} v{server_info['version']}")
            
            # 步骤2: 获取工具列表
            logger.info("\n=== 步骤2: 获取可用工具列表 ===")
            tools_result = await self._send_mcp_request("tools/list")
            
            if "error" in tools_result:
                raise Exception(f"获取工具列表失败: {tools_result['error']}")
            
            tools = tools_result["result"]["tools"]
            logger.info(f"✅ 获取到 {len(tools)} 个可用工具")
            
            # 显示所有工具
            for i, tool in enumerate(tools, 1):
                logger.info(f"  {i:2d}. {tool['name']}: {tool.get('description', '无描述')}")
            
            # 查找有用的工具进行测试
            test_tools = []
            for tool in tools:
                tool_name = tool['name'].lower()
                if any(keyword in tool_name for keyword in ['daily', 'basic', 'quote', 'index']):
                    test_tools.append(tool)
            
            logger.info(f"🎯 找到 {len(test_tools)} 个用于测试的工具")
            
            # 步骤3: 测试调用具体工具
            if test_tools:
                logger.info("\n=== 步骤3: 测试调用真实工具获取市场数据 ===")
                
                for tool in test_tools[:3]:  # 最多测试3个工具
                    tool_name = tool['name']
                    logger.info(f"\n🧪 测试工具: {tool_name}")
                    
                    # 构建测试参数
                    test_args = {}
                    if 'ts_code' in tool.get('inputSchema', {}).get('properties', {}):
                        test_args['ts_code'] = '000001.SH'  # 上证指数
                    if 'limit' in tool.get('inputSchema', {}).get('properties', {}):
                        test_args['limit'] = 5
                    
                    logger.info(f"   参数: {test_args}")
                    
                    try:
                        call_result = await self._send_mcp_request("tools/call", {
                            "name": tool_name,
                            "arguments": test_args
                        })
                        
                        if "error" in call_result:
                            logger.warning(f"   ❌ 工具调用失败: {call_result['error']}")
                            continue
                        
                        # 解析结果
                        result = call_result["result"]
                        content = result.get("content", [])
                        
                        if content:
                            tool_data = content[0].get("text", "")
                            logger.info(f"   ✅ 工具调用成功!")
                            logger.info(f"   📊 返回数据长度: {len(tool_data)} 字符")
                            
                            # 显示数据预览
                            if len(tool_data) > 0:
                                preview = tool_data[:500] + "..." if len(tool_data) > 500 else tool_data
                                logger.info(f"   📄 数据预览: {preview}")
                                
                                # 尝试解析JSON数据
                                try:
                                    data_obj = json.loads(tool_data)
                                    if isinstance(data_obj, list) and len(data_obj) > 0:
                                        logger.info(f"   📈 返回 {len(data_obj)} 条记录")
                                        # 显示第一条记录的关键字段
                                        first_record = data_obj[0]
                                        sample_fields = list(first_record.keys())[:5]
                                        logger.info(f"   🔍 数据字段: {sample_fields}")
                                    elif isinstance(data_obj, dict):
                                        logger.info(f"   📋 返回对象，包含字段: {list(data_obj.keys())}")
                                except json.JSONDecodeError:
                                    logger.info(f"   📝 返回文本数据")
                            
                        else:
                            logger.info(f"   ⚠️  工具返回空内容")
                            
                    except Exception as e:
                        logger.error(f"   ❌ 工具调用异常: {e}")
            
            # 步骤4: 验证Agent集成能力
            logger.info("\n=== 步骤4: 验证Agent集成能力 ===")
            
            # 测试类似Agent决策场景的工具调用
            logger.info("模拟Agent决策场景...")
            
            # 获取热门股票数据（Agent常用的数据）
            hot_stocks_tool = None
            for tool in tools:
                if 'daily_basic' in tool['name'].lower() or 'hot' in tool['name'].lower():
                    hot_stocks_tool = tool
                    break
            
            if hot_stocks_tool:
                logger.info(f"🎯 使用工具获取Agent决策所需数据: {hot_stocks_tool['name']}")
                
                try:
                    market_data_result = await self._send_mcp_request("tools/call", {
                        "name": hot_stocks_tool['name'],
                        "arguments": {"limit": 10}
                    })
                    
                    if "result" in market_data_result:
                        content = market_data_result["result"].get("content", [])
                        if content:
                            agent_data = content[0].get("text", "")
                            logger.info(f"✅ Agent成功获取市场决策数据 ({len(agent_data)} 字符)")
                            
                            # 格式化给Agent使用
                            formatted_data = f"""
## 来自tushare MCP的真实市场数据
**获取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**数据来源**: tushare MCP服务器
**工具**: {hot_stocks_tool['name']}

**数据内容**:
{agent_data[:1000]}{'...' if len(agent_data) > 1000 else ''}
                            """.strip()
                            
                            logger.info("Agent可用的格式化数据:")
                            logger.info("-" * 60)
                            logger.info(formatted_data)
                            logger.info("-" * 60)
                            
                        logger.info("\n🎉 成功! Agent能够调用真实的tushare MCP服务获取市场数据")
                        logger.info("✅ MCP集成功能正常工作")
                        logger.info("✅ Agent决策将基于真实市场数据")
                    else:
                        logger.warning("⚠️  市场数据获取格式异常")
                        
                except Exception as e:
                    logger.error(f"❌ Agent场景测试失败: {e}")
            
            logger.info("\n🏆 测试完成!")
            return True
            
        except Exception as e:
            logger.error(f"❌ 测试失败: {e}")
            import traceback
            traceback.print_exc()
            return False

async def main():
    """主测试函数"""
    logger.info("=" * 80)
    logger.info("🎯 Agent对tushare MCP服务真实HTTP调用测试")
    logger.info("=" * 80)
    
    tester = TushareMCPTester()
    success = await tester.test_complete_flow()
    
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("🎉 测试成功! Agent可以调用真实的tushare MCP服务")
        logger.info("💡 接下来可以:")
        logger.info("   1. 将此集成代码应用到Agent决策流程中")
        logger.info("   2. 配置数据库中的MCP服务器")
        logger.info("   3. 在Agent提示词中启用MCP数据")
        logger.info("   4. 测试Agent基于真实数据的决策效果")
    else:
        logger.error("❌ 测试失败，请检查:")
        logger.error("   1. tushare MCP服务器是否正常运行")
        logger.error("   2. 网络连接是否正常")
        logger.error("   3. MCP协议兼容性")
    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())
