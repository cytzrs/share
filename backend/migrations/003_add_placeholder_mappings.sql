-- Migration: Add placeholder_mappings column to mcp_tools table
-- Description: 为 mcp_tools 表添加占位符映射字段，支持从数据库动态获取占位符映射
-- Date: 2024-01-16

-- 添加 placeholder_mappings 字段到 mcp_tools 表
ALTER TABLE mcp_tools ADD COLUMN placeholder_mappings JSON;

-- 为现有记录设置默认值（可选）
-- UPDATE mcp_tools SET placeholder_mappings = '{}' WHERE placeholder_mappings IS NULL;

-- 添加注释
COMMENT ON COLUMN mcp_tools.placeholder_mappings IS '占位符到工具的映射关系，JSON格式存储';

-- 创建索引以优化查询性能（如果需要的话）
-- CREATE INDEX idx_mcp_tools_placeholder_mappings ON mcp_tools USING GIN (placeholder_mappings);