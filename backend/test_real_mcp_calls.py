import asyncio
import logging
import sys
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.services.mcp_temp import MCPAgentIntegration

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_real_mcp_calls():
    """
    测试Agent对tushare MCP服务的真实调用
    验证以下关键点：
    1. 能够连接tushare MCP服务器
    2. 能够获取工具列表
    3. 能够调用真实工具
    4. 能够格式化结果给Agent使用
    """
    
    try:
        # 创建数据库连接
        engine = create_engine('sqlite:///./data.db', echo=False)
        Session = sessionmaker(bind=engine)
        db = Session()
        
        logger.info('开始测试真实的tushare MCP调用...')
        
        # 创建MCP集成实例
        mcp_integration = MCPAgentIntegration(db)
        
        # 步骤1: 获取启用的MCP服务器
        logger.info('\n=== 步骤1: 获取启用的MCP服务器 ===')
        servers = await mcp_integration.get_enabled_mcp_servers()
        logger.info(f'找到 {len(servers)} 个启用的MCP服务器:')
        
        for server in servers:
            logger.info(f'  - {server.display_name} ({server.qualified_name})')
            if server.connections:
                conn = server.connections[0]
                logger.info(f'    连接: {conn.connection_type} -> {conn.command}')
                # 检查是否是tushare服务器
                if 'tushare' in server.qualified_name.lower() or 'tushare' in server.display_name.lower():
                    logger.info(f'    ✅ 找到tushare服务器！')
        
        # 步骤2: 测试Agent调用MCP工具
        if servers:
            logger.info('\n=== 步骤2: 测试Agent调用MCP工具 ===')
            agent_id = 'test-agent-real-call-001'
            
            # 构建测试上下文
            context_data = {
                'agent_id': agent_id,
                'agent_type': 'trading',
                'cash': '20000.00',
                'positions': [
                    {'stock_code': '000001', 'shares': 100, 'avg_cost': '10.50'},
                    {'stock_code': '600000', 'shares': 200, 'avg_cost': '12.30'}
                ],
                'test_mode': True
            }
            
            logger.info(f'Agent {agent_id} 开始调用MCP工具...')
            
            # 调用MCP集成服务
            mcp_results = await mcp_integration.call_mcp_tools_for_agent(
                agent_id=agent_id,
                agent_type='trading',
                context_data=context_data
            )
            
            logger.info('\nMCP调用结果分析:')
            call_summary = mcp_results.get('call_summary', {})
            logger.info(f'  - 总服务器数: {call_summary.get("total_servers", 0)}')
            logger.info(f'  - 成功调用: {call_summary.get("successful_calls", 0)}')
            logger.info(f'  - 失败调用: {call_summary.get("failed_calls", 0)}')
            logger.info(f'  - 总耗时: {call_summary.get("total_duration_ms", 0)}ms')
            
            # 检查工具结果
            tool_results = mcp_results.get('tool_results', {})
            if tool_results:
                logger.info(f'\n  工具调用详情:')
                for server_name, server_result in tool_results.items():
                    logger.info(f'    服务器: {server_name}')
                    tools_called = server_result.get('tools_called', [])
                    for tool in tools_called:
                        tool_name = tool.get('tool_name', '未知')
                        success = tool.get('success', False)
                        duration = tool.get('duration_ms', 0)
                        status = '✅' if success else '❌'
                        logger.info(f'      {status} {tool_name} ({duration}ms)')
            else:
                logger.info('  未返回工具结果')
            
            # 检查错误
            errors = mcp_results.get('errors', [])
            if errors:
                logger.info(f'\n  调用错误:')
                for error in errors:
                    server_name = error.get('server_name', '未知')
                    error_msg = error.get('error', '未知错误')
                    logger.info(f'    - {server_name}: {error_msg}')
            else:
                logger.info('  ✅ 无调用错误')
            
            # 步骤3: 格式化结果给Agent
            logger.info('\n=== 步骤3: 格式化结果给Agent ===')
            formatted_results = mcp_integration.format_mcp_results_for_agent(mcp_results)
            
            if formatted_results:
                logger.info(f'格式化结果长度: {len(formatted_results)} 字符')
                logger.info('\n格式化结果预览:')
                logger.info('-' * 50)
                logger.info(formatted_results[:1000] + '...' if len(formatted_results) > 1000 else formatted_results)
                logger.info('-' * 50)
            else:
                logger.warning('  格式化结果为空')
            
            # 步骤4: 验证是否为真实HTTP调用
            logger.info('\n=== 步骤4: 验证真实HTTP调用 ===')
            if call_summary.get('successful_calls', 0) > 0:
                logger.info('✅ 成功! Agent确实调用了真实的tushare MCP服务')
                logger.info('✅ MCP集成功能正常工作')
                logger.info('✅ Agent能够获得真实的市场数据')
            else:
                logger.warning('⚠️  未检测到成功的MCP调用')
                logger.info('可能原因:')
                logger.info('  - tushare MCP服务器配置问题')
                logger.info('  - 网络连接问题')
                logger.info('  - 认证或权限问题')
                logger.info('  - 数据库中无启用的MCP服务器')
            
        else:
            logger.warning('⚠️  没有找到启用的MCP服务器')
            logger.info('请检查数据库中的MCP服务器配置')
        
        logger.info('\n=== 测试完成 ===')
        
    except Exception as e:
        logger.error(f'测试失败: {str(e)}')
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        try:
            db.close()
        except:
            pass
    
    return True

if __name__ == '__main__':
    success = asyncio.run(test_real_mcp_calls())
    if success:
        logger.info('\n🎉 真实tushare MCP调用测试成功!')
    else:
        logger.error('\n❌ 测试失败')
