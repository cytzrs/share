import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Progress, Table, Tag, Button, Space, Typography, Alert } from 'antd';
import { 
  BarChartOutlined, 
  DatabaseOutlined, 
  SyncOutlined, 
  ClockCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  ReloadOutlined 
} from '@ant-design/icons';

const { Title, Text } = Typography;

interface MCPMetrics {
  database_metrics: {
    total_mappings: number;
    active_tools: number;
    cache_hit_rate: number;
    avg_response_time: number;
  };
  integration_metrics: {
    successful_calls: number;
    failed_calls: number;
    placeholder_detection_accuracy: number;
    avg_processing_time: number;
  };
  system_health: {
    database_connection: 'healthy' | 'warning' | 'critical';
    cache_status: 'healthy' | 'warning' | 'critical';
    agent_status: 'healthy' | 'warning' | 'critical';
  };
  recent_activity: Array<{
    timestamp: string;
    action: string;
    tool_name: string;
    status: 'success' | 'error' | 'warning';
    details: string;
  }>;
}

interface MCPMonitoringDashboardProps {
  className?: string;
}

const MCPMonitoringDashboard: React.FC<MCPMonitoringDashboardProps> = ({ className }) => {
  const [metrics, setMetrics] = useState<MCPMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

  // API 基础URL
  const API_BASE = '/api/v1';

  // 获取监控指标
  const fetchMetrics = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE}/mcp-metrics`);
      if (response.ok) {
        const data = await response.json();
        setMetrics(data);
        setLastUpdated(new Date());
      } else {
        console.error('Failed to fetch metrics:', response.statusText);
      }
    } catch (error) {
      console.error('Error fetching metrics:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
    
    // 设置自动刷新（每30秒）
    const interval = setInterval(fetchMetrics, 30000);
    return () => clearInterval(interval);
  }, []);

  // 手动清除缓存
  const handleClearCache = async () => {
    try {
      const response = await fetch(`${API_BASE}/mcp-metrics/cache/clear`, {
        method: 'POST'
      });
      
      if (response.ok) {
        // 刷新指标
        fetchMetrics();
      }
    } catch (error) {
      console.error('Error clearing cache:', error);
    }
  };

  // 获取状态颜色
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy': return 'success';
      case 'warning': return 'warning';
      case 'critical': return 'error';
      default: return 'default';
    }
  };

  // 获取状态图标
  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy': return <CheckCircleOutlined />;
      case 'warning': return <ExclamationCircleOutlined />;
      case 'critical': return <ExclamationCircleOutlined />;
      default: return <ClockCircleOutlined />;
    }
  };

  // 最近活动表格列
  const activityColumns = [
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 180,
      render: (time: string) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '动作',
      dataIndex: 'action',
      key: 'action',
      width: 120,
    },
    {
      title: '工具',
      dataIndex: 'tool_name',
      key: 'tool_name',
      width: 150,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (status: string) => (
        <Tag color={status === 'success' ? 'green' : status === 'error' ? 'red' : 'orange'}>
          {status === 'success' ? '成功' : status === 'error' ? '失败' : '警告'}
        </Tag>
      ),
    },
    {
      title: '详情',
      dataIndex: 'details',
      key: 'details',
      ellipsis: true,
    },
  ];

  if (!metrics) {
    return (
      <div className={className} style={{ padding: '24px' }}>
        <Card loading={true}>
          <div style={{ textAlign: 'center' }}>
            <Text>正在加载MCP监控指标...</Text>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className={className} style={{ padding: '24px' }}>
      <Card>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
          <Title level={2}>
            <BarChartOutlined style={{ marginRight: '8px' }} />
            MCP 集成监控仪表板
          </Title>
          <Space>
            <Text type="secondary">
              最后更新: {lastUpdated.toLocaleTimeString('zh-CN')}
            </Text>
            <Button 
              icon={<ReloadOutlined />} 
              onClick={fetchMetrics}
              loading={loading}
            >
              刷新
            </Button>
            <Button 
              icon={<SyncOutlined />} 
              onClick={handleClearCache}
              disabled={loading}
            >
              清除缓存
            </Button>
          </Space>
        </div>

        {/* 系统健康状态 */}
        <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
          <Col span={8}>
            <Card size="small">
              <Statistic
                title="数据库连接"
                value={metrics.system_health.database_connection === 'healthy' ? '健康' : 
                       metrics.system_health.database_connection === 'warning' ? '警告' : '严重'}
                valueStyle={{ 
                  color: metrics.system_health.database_connection === 'healthy' ? '#3f8600' : 
                         metrics.system_health.database_connection === 'warning' ? '#faad14' : '#cf1322' 
                }}
                prefix={getStatusIcon(metrics.system_health.database_connection)}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small">
              <Statistic
                title="缓存状态"
                value={metrics.system_health.cache_status === 'healthy' ? '健康' : 
                       metrics.system_health.cache_status === 'warning' ? '警告' : '严重'}
                valueStyle={{ 
                  color: metrics.system_health.cache_status === 'healthy' ? '#3f8600' : 
                         metrics.system_health.cache_status === 'warning' ? '#faad14' : '#cf1322' 
                }}
                prefix={getStatusIcon(metrics.system_health.cache_status)}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small">
              <Statistic
                title="智能体状态"
                value={metrics.system_health.agent_status === 'healthy' ? '健康' : 
                       metrics.system_health.agent_status === 'warning' ? '警告' : '严重'}
                valueStyle={{ 
                  color: metrics.system_health.agent_status === 'healthy' ? '#3f8600' : 
                         metrics.system_health.agent_status === 'warning' ? '#faad14' : '#cf1322' 
                }}
                prefix={getStatusIcon(metrics.system_health.agent_status)}
              />
            </Card>
          </Col>
        </Row>

        {/* 数据库指标 */}
        <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="总映射数"
                value={metrics.database_metrics.total_mappings}
                prefix={<DatabaseOutlined />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="活跃工具数"
                value={metrics.database_metrics.active_tools}
                prefix={<CheckCircleOutlined />}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="缓存命中率"
                value={metrics.database_metrics.cache_hit_rate}
                suffix="%"
                precision={1}
              />
              <Progress 
                percent={metrics.database_metrics.cache_hit_rate} 
                size="small" 
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068',
                }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="平均响应时间"
                value={metrics.database_metrics.avg_response_time}
                suffix="ms"
                precision={2}
                prefix={<ClockCircleOutlined />}
              />
            </Card>
          </Col>
        </Row>

        {/* 集成指标 */}
        <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="成功调用"
                value={metrics.integration_metrics.successful_calls}
                valueStyle={{ color: '#3f8600' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="失败调用"
                value={metrics.integration_metrics.failed_calls}
                valueStyle={{ color: '#cf1322' }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="占位符检测准确率"
                value={metrics.integration_metrics.placeholder_detection_accuracy}
                suffix="%"
                precision={1}
              />
              <Progress 
                percent={metrics.integration_metrics.placeholder_detection_accuracy} 
                size="small"
                strokeColor={{
                  '0%': '#ff4d4f',
                  '100%': '#52c41a',
                }}
              />
            </Card>
          </Col>
          <Col span={6}>
            <Card size="small">
              <Statistic
                title="平均处理时间"
                value={metrics.integration_metrics.avg_processing_time}
                suffix="ms"
                precision={2}
                prefix={<ClockCircleOutlined />}
              />
            </Card>
          </Col>
        </Row>

        {/* 成功率概览 */}
        <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
          <Col span={12}>
            <Card size="small" title="调用成功率">
              <Progress 
                type="circle" 
                percent={Math.round(
                  (metrics.integration_metrics.successful_calls / 
                   (metrics.integration_metrics.successful_calls + metrics.integration_metrics.failed_calls)) * 100
                ) || 0}
                size={120}
                strokeColor={{
                  '0%': '#ff4d4f',
                  '50%': '#faad14',
                  '100%': '#52c41a',
                }}
              />
            </Card>
          </Col>
          <Col span={12}>
            <Card size="small" title="系统状态概览">
              <div style={{ padding: '16px 0' }}>
                {Object.entries(metrics.system_health).map(([key, status]) => (
                  <div key={key} style={{ marginBottom: '12px' }}>
                    <Text strong>
                      {key === 'database_connection' ? '数据库连接' :
                       key === 'cache_status' ? '缓存状态' : '智能体状态'}:
                    </Text>
                    <Tag 
                      color={getStatusColor(status)} 
                      style={{ marginLeft: '8px' }}
                    >
                      {status === 'healthy' ? '健康' : 
                       status === 'warning' ? '警告' : '严重'}
                    </Tag>
                  </div>
                ))}
              </div>
            </Card>
          </Col>
        </Row>

        {/* 最近活动 */}
        <Card title="最近活动" size="small">
          <Table
            columns={activityColumns}
            dataSource={metrics.recent_activity}
            rowKey={(record, index) => `activity-${index}`}
            size="small"
            pagination={{
              pageSize: 10,
              showSizeChanger: false,
              showQuickJumper: false,
              showTotal: (total) => `共 ${total} 条记录`,
            }}
            scroll={{ x: 800 }}
          />
        </Card>

        {/* 系统警告 */}
        {(metrics.system_health.database_connection === 'warning' || 
          metrics.system_health.cache_status === 'warning' ||
          metrics.system_health.agent_status === 'warning') && (
          <Alert
            message="系统警告"
            description="部分系统组件状态为警告，请检查相关日志和配置。"
            type="warning"
            showIcon
            style={{ marginTop: '16px' }}
          />
        )}

        {(metrics.system_health.database_connection === 'critical' || 
          metrics.system_health.cache_status === 'critical' ||
          metrics.system_health.agent_status === 'critical') && (
          <Alert
            message="系统严重错误"
            description="部分系统组件状态为严重，请立即检查和修复。"
            type="error"
            showIcon
            style={{ marginTop: '16px' }}
          />
        )}
      </Card>
    </div>
  );
};

export default MCPMonitoringDashboard;