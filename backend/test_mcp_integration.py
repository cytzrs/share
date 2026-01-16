import asyncio
from app.services.mcp_temp import MCPAgentIntegration
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

async def test_mcp_integration():
    # 创建数据库连接
    engine = create_engine('sqlite:///./data.db')
    Session = sessionmaker(bind=engine)
    db = Session()
    
    try:
        # 创建MCP集成实例
        mcp_integration = MCPAgentIntegration(db)
        
        # 测试获取启用的MCP服务器
        print('获取启用的MCP服务器...')
        servers = await mcp_integration.get_enabled_mcp_servers()
        print(f'找到 {len(servers)} 个启用的MCP服务器')
        
        for server in servers:
            print(f'- {server.display_name} ({server.qualified_name})')
            if server.connections:
                conn = server.connections[0]
                print(f'  连接: {conn.connection_type} -> {conn.command}')
        
        # 测试Agent调用MCP工具
        if servers:
            print('
测试Agent调用MCP工具...')
            agent_id = 'test-agent-001'
            
            # 获取所有启用的MCP服务器
            mcp_results = await mcp_integration.call_mcp_tools_for_agent(
                agent_id=agent_id,
                agent_type='trading',
                context_data={'test': True}
            )
            
            print('MCP调用结果:')
            print(f'- 调用统计: {mcp_results.get("call_summary", {})}')
            print(f'- 工具结果: {list(mcp_results.get("tool_results", {}).keys())}')
            print(f'- 错误: {mcp_results.get("errors", [])}')
            
            # 格式化结果
            formatted = mcp_integration.format_mcp_results_for_agent(mcp_results)
            print(f'
格式化结果 ({len(formatted)} 字符):')
            print(formatted[:500] + '...' if len(formatted) > 500 else formatted)
        
    except Exception as e:
        print(f'测试失败: {e}')
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    asyncio.run(test_mcp_integration())
