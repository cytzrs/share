#!/usr/bin/env python3
"""
修复版：测试Agent对tushare MCP服务的真实HTTP调用
修复会话ID问题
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

class FixedTushareMCPTester:
    def __init__(self):
        self.base_url = "http://127.0.0.1:19899/mcp"
        self.session_id = None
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
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
        
        # 如果有session_id，添加到请求头
        if self.session_id:
            headers["mcp-session-id"] = self.session_id
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.base_url,
                json=request,
                headers=headers
            )
            
            if response.status_code != 200:
                error_msg = f"MCP请求失败: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            # 解析SSE格式响应
            parsed_response = self._parse_sse_response(response.text)
            
            # 检查是否是初始化响应，如果是，提取session_id
            if method == "initialize" and "result" in parsed_response:
                # 从响应头中提取session_id (如果服务器返回了)
                session_id = response.headers.get("mcp-session-id")
                if session_id:
                    self.session_id = session_id
                    logger.info(f"🔑 从响应头提取会话ID: {session_id}")
                else:
                    # 如果没有session_id，生成一个用于后续请求
                    self.session_id = f"generated-session-{int(datetime.now().timestamp() * 1000)}"
                    logger.info(f"🔑 生成会话ID: {self.session_id}")
            
            return parsed_response
    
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
    
    async def test_with_session_handling(self):
        """测试带会话处理的完整流程"""
        logger.info("🚀 开始测试Agent对tushare MCP服务的真实HTTP调用 (修复版)")
        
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
            logger.info(f"🔑 当前会话ID: {self.session_id}")
            
            # 步骤2: 使用会话ID获取工具列表
            logger.info("\n=== 步骤2: 获取可用工具列表 ===")
            tools_result = await self._send_mcp_request("tools/list")
            
            if "error" in tools_result:
                raise Exception(f"获取工具列表失败: {tools_result['error']}")
            
            tools = tools_result["result"]["tools"]
            logger.info(f"✅ 获取到 {len(tools)} 个可用工具")
            
            # 显示所有工具
            for i, tool in enumerate(tools, 1):
                tool_name = tool['name']
                tool_desc = tool.get('description', '无描述')
                logger.info(f"  {i:2d}. {tool_name}: {tool_desc}")
            
            # 步骤3: 使用会话ID调用具体工具
            if tools:
                logger.info("\n=== 步骤3: 测试工具调用获取真实数据 ===")
                
                # 查找适合测试的工具
                test_tool = None
                for tool in tools:
                    tool_name = tool['name'].lower()
                    if any(keyword in tool_name for keyword in ['daily_basic', 'get_daily', 'daily']):
                        test_tool = tool
                        break
                
                if not test_tool and tools:
                    test_tool = tools[0]  # 如果没找到，默认使用第一个
                
                if test_tool:
                    tool_name = test_tool['name']
                    logger.info(f"\n🧪 测试工具: {tool_name}")
                    logger.info(f"📝 工具描述: {test_tool.get('description', '无')}")
                    
                    # 构建测试参数
                    test_args = {}
                    if 'ts_code' in tool.get('inputSchema', {}).get('properties', {}):
                        test_args['ts_code'] = '000001.SH'
                    if 'limit' in tool.get('inputSchema', {}).get('properties', {}):
                        test_args['limit'] = 5
                    
                    if not test_args:
                        test_args = {"ts_code": "000001.SH"}  # 默认参数
                    
                    logger.info(f"🔧 使用参数: {test_args}")
                    
                    try:
                        call_result = await self._send_mcp_request("tools/call", {
                            "name": tool_name,
                            "arguments": test_args
                        })
                        
                        if "error" in call_result:
                            logger.warning(f"   ❌ 工具调用失败: {call_result['error']}")
                            return False
                        
                        # 解析结果
                        result = call_result["result"]
                        content = result.get("content", [])
                        
                        if content:
                            tool_data = content[0].get("text", "")
                            logger.info(f"   ✅ 工具调用成功!")
                            logger.info(f"   📊 返回数据长度: {len(tool_data)} 字符")
                            
                            # 显示数据预览
                            if len(tool_data) > 0:
                                preview = tool_data[:800] + "..." if len(tool_data) > 800 else tool_data
                                logger.info(f"   📄 数据预览:")
                                logger.info("   " + "-" * 60)
                                for line in preview.split('\n')[:10]:  # 只显示前10行
                                    if line.strip():
                                        logger.info(f"   {line}")
                                logger.info("   " + "-" * 60)
                                
                                # 尝试解析JSON数据
                                try:
                                    data_obj = json.loads(tool_data)
                                    if isinstance(data_obj, list) and len(data_obj) > 0:
                                        logger.info(f"   📈 返回 {len(data_obj)} 条记录")
                                        # 显示第一条记录的关键字段
                                        first_record = data_obj[0]
                                        sample_fields = list(first_record.keys())[:8]
                                        logger.info(f"   🔍 数据字段: {sample_fields}")
                                    elif isinstance(data_obj, dict):
                                        logger.info(f"   📋 返回对象，包含字段: {list(data_obj.keys())}")
                                except json.JSONDecodeError:
                                    logger.info(f"   📝 返回文本数据")
                            
                        else:
                            logger.info(f"   ⚠️  工具返回空内容")
                            
                        # 步骤4: 格式化数据给Agent使用
                        logger.info(f"\n=== 步骤4: 格式化数据给Agent使用 ===")
                        agent_formatted_data = self._format_data_for_agent(tool_data, test_tool, tool_name)
                        
                        logger.info("Agent可用的格式化数据:")
                        logger.info("=" * 80)
                        logger.info(agent_formatted_data)
                        logger.info("=" * 80)
                        
                        logger.info(f"\n🎉 成功! Agent可以调用真实的tushare MCP服务")
                        logger.info("✅ 会话管理正常工作")
                        logger.info("✅ 工具调用成功")
                        logger.info("✅ 真实市场数据获取正常")
                        logger.info("✅ 数据格式化给Agent成功")
                        
                        return True
                            
                    except Exception as e:
                        logger.error(f"   ❌ 工具调用异常: {e}")
                        import traceback
                        traceback.print_exc()
                        return False
            
            return False
            
        except Exception as e:
            logger.error(f"❌ 测试失败: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _format_data_for_agent(self, raw_data: str, tool_info: dict, tool_name: str) -> str:
        """格式化原始数据给Agent使用"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 尝试解析JSON数据
        try:
            data_obj = json.loads(raw_data)
            if isinstance(data_obj, list) and len(data_obj) > 0:
                # 表格数据
                return f"""
## 来自tushare MCP的真实市场数据

**获取时间**: {timestamp}
**数据来源**: tushare MCP服务器
**工具名称**: {tool_name}
**工具描述**: {tool_info.get('description', '无')}
**数据记录数**: {len(data_obj)}

**主要数据字段**:
{', '.join(list(data_obj[0].keys())[:10])}

**数据示例** (前3条记录):
{json.dumps(data_obj[:3], ensure_ascii=False, indent=2)}
                """.strip()
            else:
                # 其他类型数据
                return f"""
## 来自tushare MCP的真实市场数据

**获取时间**: {timestamp}
**数据来源**: tushare MCP服务器
**工具名称**: {tool_name}
**工具描述**: {tool_info.get('description', '无')}

**数据内容**:
{raw_data[:1000]}{'...' if len(raw_data) > 1000 else ''}
                """.strip()
        except json.JSONDecodeError:
            # 纯文本数据
            return f"""
## 来自tushare MCP的真实市场数据

**获取时间**: {timestamp}
**数据来源**: tushare MCP服务器
**工具名称**: {tool_name}
**工具描述**: {tool_info.get('description', '无')}

**文本数据**:
{raw_data[:1000]}{'...' if len(raw_data) > 1000 else ''}
            """.strip()

async def main():
    """主测试函数"""
    logger.info("=" * 80)
    logger.info("🎯 Agent对tushare MCP服务真实HTTP调用测试 (修复版)")
    logger.info("=" * 80)
    
    tester = FixedTushareMCPTester()
    success = await tester.test_with_session_handling()
    
    logger.info("\n" + "=" * 80)
    if success:
        logger.info("🎉 测试完全成功! Agent可以正常调用tushare MCP服务")
        logger.info("")
        logger.info("💡 已验证的功能:")
        logger.info("   ✅ MCP会话管理")
        logger.info("   ✅ 工具列表获取")
        logger.info("   ✅ 真实工具调用")
        logger.info("   ✅ 市场数据获取")
        logger.info("   ✅ 数据格式化")
        logger.info("")
        logger.info("🚀 可以开始集成到Agent决策流程中!")
    else:
        logger.error("❌ 测试失败，请检查tushare MCP服务器配置")
    logger.info("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())
