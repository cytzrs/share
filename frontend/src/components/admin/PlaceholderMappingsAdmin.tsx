import React, { useState, useEffect } from 'react';
import { Card, Button, Table, Modal, Form, Input, Select, Typography, Space, message, Tag } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SaveOutlined, CloseOutlined } from '@ant-design/icons';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Option } = Select;

interface PlaceholderMapping {
  id?: number;
  tool_name: string;
  placeholder_mappings: Record<string, {
    tool: string;
    description: string;
  }>;
  created_at?: string;
  updated_at?: string;
}

interface PlaceholderMappingsAdminProps {
  className?: string;
}

const PlaceholderMappingsAdmin: React.FC<PlaceholderMappingsAdminProps> = ({ className }) => {
  const [mappings, setMappings] = useState<PlaceholderMapping[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingMapping, setEditingMapping] = useState<PlaceholderMapping | null>(null);
  const [form] = Form.useForm();
  const [expandedRowKeys, setExpandedRowKeys] = useState<React.Key[]>([]);

  // API 基础URL
  const API_BASE = '/api/v1';

  // 获取占位符映射列表
  const fetchMappings = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE}/mcp-tools/placeholder-mappings`);
      if (response.ok) {
        const data = await response.json();
        setMappings(data || []);
      } else {
        message.error('获取占位符映射失败');
      }
    } catch (error) {
      message.error('网络错误，请检查后端服务');
      console.error('Error fetching mappings:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMappings();
  }, []);

  // 打开新增/编辑模态框
  const openModal = (mapping?: PlaceholderMapping) => {
    setEditingMapping(mapping || null);
    setModalVisible(true);
    
    if (mapping) {
      form.setFieldsValue({
        tool_name: mapping.tool_name,
        placeholder_mappings: JSON.stringify(mapping.placeholder_mappings, null, 2),
      });
    } else {
      form.resetFields();
      form.setFieldsValue({
        placeholder_mappings: JSON.stringify({}, null, 2),
      });
    }
  };

  // 保存占位符映射
  const handleSave = async (values: any) => {
    try {
      let mappingData = {
        tool_name: values.tool_name,
        placeholder_mappings: JSON.parse(values.placeholder_mappings || '{}'),
      };

      let url = `${API_BASE}/mcp-tools/placeholder-mappings`;
      let method = 'POST';

      if (editingMapping) {
        url = `${API_BASE}/mcp-tools/placeholder-mappings/${editingMapping.tool_name}`;
        method = 'PUT';
      }

      const response = await fetch(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(mappingData),
      });

      if (response.ok) {
        message.success(editingMapping ? '更新成功' : '创建成功');
        setModalVisible(false);
        setEditingMapping(null);
        form.resetFields();
        fetchMappings();
      } else {
        const errorData = await response.json();
        message.error(errorData.detail || '操作失败');
      }
    } catch (error) {
      console.error('Error saving mapping:', error);
      if (error instanceof SyntaxError) {
        message.error('JSON 格式错误，请检查占位符映射的 JSON 格式');
      } else {
        message.error('保存失败，请检查网络连接');
      }
    }
  };

  // 删除占位符映射
  const handleDelete = async (toolName: string) => {
    try {
      const response = await fetch(`${API_BASE}/mcp-tools/placeholder-mappings/${toolName}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        message.success('删除成功');
        fetchMappings();
      } else {
        message.error('删除失败');
      }
    } catch (error) {
      message.error('网络错误，删除失败');
      console.error('Error deleting mapping:', error);
    }
  };

  // 批量更新占位符映射
  const handleBulkUpdate = async () => {
    const updatedMappings = mappings.map(mapping => ({
      tool_name: mapping.tool_name,
      placeholder_mappings: mapping.placeholder_mappings,
    }));

    try {
      const response = await fetch(`${API_BASE}/mcp-tools/placeholder-mappings/bulk-update`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ mappings: updatedMappings }),
      });

      if (response.ok) {
        message.success('批量更新成功');
        fetchMappings();
      } else {
        message.error('批量更新失败');
      }
    } catch (error) {
      message.error('网络错误，批量更新失败');
      console.error('Error bulk updating mappings:', error);
    }
  };

  // 表格列定义
  const columns = [
    {
      title: '工具名称',
      dataIndex: 'tool_name',
      key: 'tool_name',
      width: 200,
    },
    {
      title: '占位符数量',
      key: 'placeholder_count',
      width: 100,
      render: (record: PlaceholderMapping) => {
        const count = Object.keys(record.placeholder_mappings || {}).length;
        return <Tag color="blue">{count}</Tag>;
      },
    },
    {
      title: '最后更新',
      dataIndex: 'updated_at',
      key: 'updated_at',
      width: 180,
      render: (time: string) => time ? new Date(time).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (record: PlaceholderMapping) => (
        <Space>
          <Button 
            type="primary" 
            size="small" 
            icon={<EditOutlined />}
            onClick={() => openModal(record)}
          >
            编辑
          </Button>
          <Button 
            danger 
            size="small" 
            icon={<DeleteOutlined />}
            onClick={() => {
              Modal.confirm({
                title: '确认删除',
                content: `确定要删除工具 "${record.tool_name}" 的占位符映射吗？`,
                onOk: () => handleDelete(record.tool_name),
              });
            }}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  // 展开的行渲染
  const expandedRowRender = (record: PlaceholderMapping) => {
    const mappings = record.placeholder_mappings || {};
    
    return (
      <div style={{ padding: '16px' }}>
        <Title level={5}>占位符详情</Title>
        <Table 
          dataSource={Object.entries(mappings).map(([placeholder, mapping]) => ({
            key: placeholder,
            placeholder,
            tool: mapping.tool,
            description: mapping.description,
          }))}
          columns={[
            {
              title: '占位符',
              dataIndex: 'placeholder',
              key: 'placeholder',
            },
            {
              title: '映射工具',
              dataIndex: 'tool',
              key: 'tool',
            },
            {
              title: '描述',
              dataIndex: 'description',
              key: 'description',
            },
          ]}
          pagination={false}
          size="small"
        />
      </div>
    );
  };

  return (
    <div className={className} style={{ padding: '24px' }}>
      <Card>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
          <Title level={2}>占位符映射管理</Title>
          <Space>
            <Button 
              type="primary" 
              icon={<PlusOutlined />}
              onClick={() => openModal()}
            >
              新增映射
            </Button>
            <Button 
              icon={<SaveOutlined />}
              onClick={handleBulkUpdate}
              disabled={mappings.length === 0}
            >
              批量更新
            </Button>
            <Button 
              onClick={fetchMappings}
              loading={loading}
            >
              刷新
            </Button>
          </Space>
        </div>

        <Table
          columns={columns}
          dataSource={mappings}
          rowKey="tool_name"
          loading={loading}
          expandable={{
            expandedRowKeys,
            onExpandedRowsChange: setExpandedRowKeys,
            expandedRowRender,
          }}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
        />
      </Card>

      {/* 新增/编辑模态框 */}
      <Modal
        title={editingMapping ? '编辑占位符映射' : '新增占位符映射'}
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          setEditingMapping(null);
          form.resetFields();
        }}
        footer={null}
        width={800}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
        >
          <Form.Item
            name="tool_name"
            label="工具名称"
            rules={[
              { required: true, message: '请输入工具名称' },
              { pattern: /^[a-zA-Z0-9_-]+$/, message: '工具名称只能包含字母、数字、下划线和连字符' },
            ]}
          >
            <Input 
              placeholder="例如: get_index_daily"
              disabled={!!editingMapping}
            />
          </Form.Item>

          <Form.Item
            name="placeholder_mappings"
            label="占位符映射 (JSON)"
            rules={[
              { required: true, message: '请输入占位符映射' },
              {
                validator: (_, value) => {
                  try {
                    if (value) JSON.parse(value);
                    return Promise.resolve();
                  } catch (e) {
                    return Promise.reject(new Error('JSON 格式错误'));
                  }
                }
              }
            ]}
          >
            <TextArea 
              rows={12}
              placeholder='{
  "market_overview": {
    "tool": "get_index_daily",
    "description": "大盘指数数据"
  },
  "hot_stocks": {
    "tool": "get_stock_basic_info", 
    "description": "热门股票数据"
  }
}'
              style={{ fontFamily: 'Monaco, Menlo, monospace' }}
            />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" icon={<SaveOutlined />}>
                {editingMapping ? '更新' : '创建'}
              </Button>
              <Button 
                icon={<CloseOutlined />}
                onClick={() => {
                  setModalVisible(false);
                  setEditingMapping(null);
                  form.resetFields();
                }}
              >
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default PlaceholderMappingsAdmin;