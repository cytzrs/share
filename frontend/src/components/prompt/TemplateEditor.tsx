import React, { useEffect, useState } from 'react';
import type { PromptTemplate, CreateTemplateRequest, UpdateTemplateRequest } from '../../types';
import { templateApi } from '../../services/api';

interface PlaceholderInfo {
  name: string;
  label: string;
  category: string;
  description: string;
  is_mcp_tool?: boolean;
  server_id?: number;
  server_name?: string;
  tool_name?: string;
}

interface TemplateEditorProps {
  isOpen: boolean;
  template?: PromptTemplate | null;
  onSave: (data: CreateTemplateRequest | UpdateTemplateRequest) => Promise<void>;
  onDelete?: () => Promise<void>;
  onClose: () => void;
  loading?: boolean;
  disabled?: boolean;
}

/**
 * 模板编辑器弹窗组件
 */
export const TemplateEditor: React.FC<TemplateEditorProps> = ({
  isOpen,
  template,
  onSave,
  onDelete,
  onClose,
  loading = false,
  disabled = false,
}) => {
  const [name, setName] = React.useState(template?.name || '');
  const [content, setContent] = React.useState(template?.content || '');
  const [saving, setSaving] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [expandedCategory, setExpandedCategory] = useState<string | null>('账户');
  const [systemPlaceholders, setSystemPlaceholders] = useState<PlaceholderInfo[]>([]);
  const [extractedPlaceholders, setExtractedPlaceholders] = useState<string[]>([]);
  const [loadingPlaceholders, setLoadingPlaceholders] = useState(false);

  // Update state when template changes
  useEffect(() => {
    if (isOpen) {
      setName(template?.name || '');
      setContent(template?.content || '');
      setError(null);
      // Load placeholders when modal opens
      if (systemPlaceholders.length === 0) {
        loadPlaceholders();
      }
    }
  }, [isOpen, template, systemPlaceholders.length]);

  // Load placeholders from API
  const loadPlaceholders = async () => {
    try {
      setLoadingPlaceholders(true);
      const response = await templateApi.getPlaceholders();
      setSystemPlaceholders(response.placeholders);
    } catch (error) {
      console.error('Failed to load placeholders:', error);
    } finally {
      setLoadingPlaceholders(false);
    }
  };

  // ESC 键关闭弹窗
  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleEsc);
    return () => window.removeEventListener('keydown', handleEsc);
  }, [isOpen, onClose]);

  // Handle save
  const handleSave = async () => {
    if (!name.trim()) {
      setError('请输入模板名称');
      return;
    }
    if (!content.trim()) {
      setError('请输入模板内容');
      return;
    }

    try {
      setSaving(true);
      setError(null);

      if (template) {
        await onSave({
          name: name.trim(),
          content: content.trim(),
        } as UpdateTemplateRequest);
      } else {
        await onSave({
          name: name.trim(),
          content: content.trim(),
        } as CreateTemplateRequest);
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存失败');
    } finally {
      setSaving(false);
    }
  };

  // Handle delete
  const handleDelete = async () => {
    if (!onDelete || !template) return;

    if (!window.confirm(`确定要删除模板 "${template.name}" 吗？`)) {
      return;
    }

    try {
      setSaving(true);
      await onDelete();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除失败');
    } finally {
      setSaving(false);
    }
  };

   // Insert placeholder at cursor position
   const insertPlaceholder = (placeholderName: string) => {
     const textarea = document.getElementById('template-content') as HTMLTextAreaElement;
     if (textarea) {
       const start = textarea.selectionStart;
       const end = textarea.selectionEnd;
       const text = `{{${placeholderName}}}`;
       const newContent = content.substring(0, start) + text + content.substring(end);
       setContent(newContent);
       // Set cursor position after inserted text
       setTimeout(() => {
         textarea.focus();
         textarea.setSelectionRange(start + text.length, start + text.length);
       }, 0);
     } else {
       setContent(prev => prev + `{{${placeholderName}}}`);
     }
   };

   const getPlaceholderInfo = (name: string): PlaceholderInfo | null => {
     return systemPlaceholders.find(p => p.name === name) || null;
   };

   // Extract placeholders for display
   const extractPlaceholders = (text: string): string[] => {
     const regex = /\{\{(\w+)\}\}/g;
     const matches = text.match(regex) || [];
     return [...new Set(matches.map(m => m.replace(/\{\{|\}\}/g, '')))];
   };

   // Get category for a placeholder
   const getPlaceholderCategory = (name: string): string | null => {
     const placeholder = systemPlaceholders.find(p => p.name === name);
     return placeholder ? placeholder.category : null;
   };

   // Group placeholders by category
   const groupedPlaceholders = systemPlaceholders.reduce((acc, placeholder) => {
     const category = placeholder.category;
     if (!acc[category]) {
       acc[category] = [];
     }
     acc[category].push(placeholder);
     return acc;
   }, {} as Record<string, PlaceholderInfo[]>);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />

      {/* Modal */}
      <div className="relative w-full max-w-5xl bg-white dark:bg-gray-800 rounded-[7px] shadow-2xl max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-100 dark:border-gray-700">
          <div>
            <h2 className="text-lg font-bold text-gray-900 dark:text-white">
              {template ? '编辑模板' : '创建模板'}
            </h2>
            {template && (
              <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                版本 {template.version} • 更新: {new Date(template.updated_at).toLocaleString('zh-CN')}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
          >
            <svg className="w-5 h-5 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-hidden flex p-4">
          {/* Left Sidebar - Placeholders */}
          <div className="w-80 border-r border-gray-200 dark:border-gray-600 pr-4 mr-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300">
                可用占位符
              </h3>
              {loadingPlaceholders && (
                <div className="text-xs text-gray-500">加载中...</div>
              )}
            </div>

            <div className="space-y-2 max-h-96 overflow-y-auto">
              {Object.entries(groupedPlaceholders).map(([category, placeholders]) => (
                <div key={category} className="border border-gray-200 dark:border-gray-600 rounded-lg">
                  <button
                    onClick={() => setExpandedCategory(expandedCategory === category ? null : category)}
                    className="w-full flex items-center justify-between px-3 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 rounded-t-lg"
                  >
                    <div className="flex items-center gap-2">
                      <span>{category}</span>
                      {category.startsWith('MCP服务') && (
                        <span className="text-xs px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full">MCP</span>
                      )}
                    </div>
                    <span className="text-xs text-gray-500">({placeholders.length})</span>
                  </button>
                  
                  {expandedCategory === category && (
                    <div className="border-t border-gray-200 dark:border-gray-600 p-2 space-y-1 max-h-64 overflow-y-auto">
                      {placeholders.map((placeholder) => (
                        <button
                          key={placeholder.name}
                          onClick={() => insertPlaceholder(placeholder.name)}
                          className={`w-full text-left px-2 py-1.5 text-xs rounded transition-colors ${
                            placeholder.is_mcp_tool
                              ? 'text-gray-600 dark:text-gray-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 border border-blue-200 dark:border-blue-700'
                              : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-700'
                          }`}
                        >
                          <div className="flex items-center gap-2">
                            <div className="font-medium text-gray-700 dark:text-gray-300">
                              {placeholder.label}
                            </div>
                            {placeholder.is_mcp_tool && (
                              <span className="text-xs px-1 py-0.5 bg-blue-100 text-blue-700 rounded">MCP</span>
                            )}
                          </div>
                          <div className="font-mono text-[10px] text-gray-500 mt-0.5">
                            {`{{${placeholder.name}}}`}
                          </div>
                          {placeholder.description && (
                            <div className={`mt-0.5 ${
                              placeholder.is_mcp_tool
                                ? 'text-[10px] text-blue-600 dark:text-blue-400 line-clamp-3'
                                : 'text-[10px] text-gray-400 line-clamp-2'
                            }`}>
                              {placeholder.description}
                            </div>
                          )}
                          {placeholder.is_mcp_tool && (
                            <div className="text-[10px] text-blue-500 dark:text-blue-400 mt-1">
                              服务: {placeholder.server_name} • 工具: {placeholder.tool_name}
                            </div>
                          )}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Currently Used Placeholders */}
            {extractedPlaceholders.length > 0 && (
              <div className="mt-6">
                <h4 className="text-xs font-medium text-gray-700 dark:text-gray-300 mb-2">
                  已使用占位符 ({extractedPlaceholders.length})
                </h4>
                <div className="space-y-1">
                  {extractedPlaceholders.map((placeholder, index) => {
                    const info = getPlaceholderInfo(placeholder);
                    return (
                      <div
                        key={index}
                        className={`flex items-center gap-2 px-2 py-1 text-xs rounded ${
                          info?.is_mcp_tool
                            ? 'bg-blue-50 text-blue-700 border border-blue-200'
                            : info
                            ? 'bg-green-50 text-green-700 border border-green-200'
                            : 'bg-yellow-50 text-yellow-700 border border-yellow-200'
                        }`}
                      >
                        <span className="font-mono">{`{{${placeholder}}}`}</span>
                        <span className="font-medium">{info?.label || '未知占位符'}</span>
                        {info?.is_mcp_tool && (
                          <span className="text-xs px-1 py-0.5 bg-blue-100 text-blue-700 rounded">MCP</span>
                        )}
                        <span className="text-gray-400">•</span>
                        <span className="text-[10px]">{info?.category || '未分类'}</span>
                        {info?.is_mcp_tool && (
                          <span className="text-[10px] text-blue-600">
                            ({info.server_name})
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Main Content Area */}
          <div className="flex-1">
            {/* Error message */}
            {error && (
              <div className="p-3 bg-red-100 text-red-700 rounded-lg text-sm mb-4">
                {error}
              </div>
            )}

            {/* Name input */}
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                模板名称
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="输入模板名称"
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white dark:bg-gray-700"
              />
            </div>

            {/* Content textarea */}
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                模板内容
              </label>
              <textarea
                id="template-content"
                value={content}
                onChange={(e) => {
                  const newContent = e.target.value;
                  setContent(newContent);
                  setError(null);
                  
                  // Update extracted placeholders when content changes
                  const newExtractedPlaceholders = extractPlaceholders(newContent);
                  setExtractedPlaceholders(newExtractedPlaceholders);
                }}
                placeholder="输入提示词模板内容，点击左侧占位符可快速插入 {{占位符}} 格式的变量..."
                rows={18}
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-900 dark:text-white dark:bg-gray-700 font-mono resize-none"
              />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between p-4 border-t border-gray-100 dark:border-gray-700">
          <div>
            {template && onDelete && (
              <button
                onClick={handleDelete}
                disabled={saving || loading || disabled}
                className="px-4 py-2 text-sm text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-50"
              >
                删除模板
              </button>
            )}
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={onClose}
              disabled={saving}
              className="px-5 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-700 dark:text-gray-300 font-medium hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors disabled:opacity-50"
            >
              取消
            </button>
            <button
              onClick={handleSave}
              disabled={loading || saving || disabled}
              className="px-5 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50"
            >
              {saving ? '保存中...' : '保存'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TemplateEditor;