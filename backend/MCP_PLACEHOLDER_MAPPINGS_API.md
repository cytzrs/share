# MCP Placeholder Mappings API Documentation

## Overview

The MCP Placeholder Mappings system provides database-driven configuration for MCP tool integration in AI trading agents. This API allows management of placeholder-to-tool mappings through RESTful endpoints.

## Base URL

```
/api/v1
```

## Authentication

All endpoints require proper authentication headers. Include the Authorization header with a valid bearer token.

```http
Authorization: Bearer <your_token>
```

## Endpoints

### 1. Get All Placeholder Mappings

Retrieve all placeholder mappings from the database.

**Endpoint:** `GET /mcp-tools/placeholder-mappings`

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "data": [
    {
      "tool_name": "get_index_daily",
      "placeholder_mappings": {
        "market_overview": {
          "tool": "get_index_daily",
          "description": "大盘指数数据"
        },
        "hot_stocks": {
          "tool": "get_stock_basic_info",
          "description": "热门股票数据"
        }
      },
      "created_at": "2024-01-17T10:30:00Z",
      "updated_at": "2024-01-17T10:30:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "per_page": 50
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Database connection error

### 2. Create Placeholder Mapping

Create a new placeholder mapping for a MCP tool.

**Endpoint:** `POST /mcp-tools/placeholder-mappings`

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "tool_name": "get_index_daily",
  "placeholder_mappings": {
    "market_overview": {
      "tool": "get_index_daily",
      "description": "大盘指数数据"
    },
    "hot_stocks": {
      "tool": "get_stock_basic_info",
      "description": "热门股票数据"
    }
  }
}
```

**Response Status:** `201 Created`

**Response Body:**
```json
{
  "message": "Placeholder mappings created successfully",
  "data": {
    "tool_name": "get_index_daily",
    "placeholder_mappings": {
      "market_overview": {
        "tool": "get_index_daily",
        "description": "大盘指数数据"
      },
      "hot_stocks": {
        "tool": "get_stock_basic_info",
        "description": "热门股票数据"
      }
    }
  }
}
```

**Validation Rules:**
- `tool_name`: Required, alphanumeric with underscores and hyphens only
- `placeholder_mappings`: Required, must be valid JSON object
- Each mapping must have `tool` and `description` fields

**Error Responses:**
- `400 Bad Request`: Invalid input data
- `409 Conflict`: Tool name already exists
- `422 Unprocessable Entity`: JSON validation error
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Database error

### 3. Update Placeholder Mapping

Update existing placeholder mappings for a specific tool.

**Endpoint:** `PUT /mcp-tools/placeholder-mappings/{tool_name}`

**Path Parameters:**
- `tool_name` (string, required): Name of the MCP tool

**Request Body:**
```json
{
  "placeholder_mappings": {
    "market_overview": {
      "tool": "get_index_daily",
      "description": "更新后的大盘指数数据"
    },
    "new_placeholder": {
      "tool": "get_stock_basic_info",
      "description": "新增占位符映射"
    }
  }
}
```

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "message": "Placeholder mappings updated successfully",
  "data": {
    "tool_name": "get_index_daily",
    "placeholder_mappings": {
      "market_overview": {
        "tool": "get_index_daily",
        "description": "更新后的大盘指数数据"
      },
      "new_placeholder": {
        "tool": "get_stock_basic_info",
        "description": "新增占位符映射"
      }
    }
  }
}
```

**Error Responses:**
- `404 Not Found`: Tool not found
- `400 Bad Request`: Invalid input data
- `422 Unprocessable Entity`: JSON validation error
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Database error

### 4. Delete Placeholder Mapping

Delete placeholder mappings for a specific tool.

**Endpoint:** `DELETE /mcp-tools/placeholder-mappings/{tool_name}`

**Path Parameters:**
- `tool_name` (string, required): Name of the MCP tool

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "message": "Placeholder mappings deleted successfully",
  "data": {
    "tool_name": "get_index_daily"
  }
}
```

**Error Responses:**
- `404 Not Found`: Tool not found
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Database error

### 5. Bulk Update Placeholder Mappings

Update multiple placeholder mappings in a single request.

**Endpoint:** `PUT /mcp-tools/placeholder-mappings/bulk-update`

**Request Body:**
```json
{
  "mappings": [
    {
      "tool_name": "get_index_daily",
      "placeholder_mappings": {
        "market_overview": {
          "tool": "get_index_daily",
          "description": "大盘指数数据"
        }
      }
    },
    {
      "tool_name": "get_stock_basic_info",
      "placeholder_mappings": {
        "hot_stocks": {
          "tool": "get_stock_basic_info",
          "description": "热门股票数据"
        }
      }
    }
  ]
}
```

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "message": "Bulk update completed successfully",
  "data": {
    "updated_count": 2,
    "errors": []
  }
}
```

**Error Responses:**
- `400 Bad Request`: Invalid input data
- `422 Unprocessable Entity`: Validation errors
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Database error

### 6. Get MCP Integration Metrics

Retrieve real-time metrics for MCP integration performance.

**Endpoint:** `GET /mcp-metrics`

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "database_metrics": {
    "total_mappings": 15,
    "active_tools": 8,
    "cache_hit_rate": 85.2,
    "avg_response_time": 125.5
  },
  "integration_metrics": {
    "successful_calls": 1247,
    "failed_calls": 23,
    "placeholder_detection_accuracy": 94.7,
    "avg_processing_time": 89.3
  },
  "system_health": {
    "database_connection": "healthy",
    "cache_status": "healthy",
    "agent_status": "healthy"
  },
  "recent_activity": [
    {
      "timestamp": "2024-01-17T15:30:00Z",
      "action": "placeholder_mapping_updated",
      "tool_name": "get_index_daily",
      "status": "success",
      "details": "Updated 3 placeholder mappings"
    }
  ]
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Metrics collection error

### 7. Clear MCP Cache

Clear the placeholder mappings cache to force refresh from database.

**Endpoint:** `POST /mcp-metrics/cache/clear`

**Response Status:** `200 OK`

**Response Body:**
```json
{
  "message": "Cache cleared successfully",
  "cleared_keys": [
    "mcp:placeholder_mappings"
  ]
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or missing authentication
- `500 Internal Server Error`: Cache operation error

## Data Models

### PlaceholderMapping

```typescript
interface PlaceholderMapping {
  tool_name: string;
  placeholder_mappings: Record<string, {
    tool: string;
    description: string;
  }>;
  created_at?: string;
  updated_at?: string;
}
```

### SystemHealth

```typescript
type SystemHealthStatus = 'healthy' | 'warning' | 'critical';

interface SystemHealth {
  database_connection: SystemHealthStatus;
  cache_status: SystemHealthStatus;
  agent_status: SystemHealthStatus;
}
```

### DatabaseMetrics

```typescript
interface DatabaseMetrics {
  total_mappings: number;
  active_tools: number;
  cache_hit_rate: number; // percentage
  avg_response_time: number; // milliseconds
}
```

### IntegrationMetrics

```typescript
interface IntegrationMetrics {
  successful_calls: number;
  failed_calls: number;
  placeholder_detection_accuracy: number; // percentage
  avg_processing_time: number; // milliseconds
}
```

## Rate Limiting

- `GET /mcp-metrics`: 100 requests per minute
- All other endpoints: 1000 requests per minute

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Request limit
- `X-RateLimit-Remaining`: Remaining requests
- `X-RateLimit-Reset`: Reset timestamp

## Error Handling

All endpoints return standardized error responses:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "tool_name": ["Tool name is required"],
      "placeholder_mappings": ["Must be valid JSON"]
    }
  }
}
```

**Error Codes:**
- `VALIDATION_ERROR`: Input validation failed
- `AUTHENTICATION_ERROR`: Invalid or missing authentication
- `NOT_FOUND`: Requested resource not found
- `CONFLICT`: Resource already exists
- `INTERNAL_ERROR`: Server internal error
- `DATABASE_ERROR`: Database operation failed
- `CACHE_ERROR`: Cache operation failed

## Examples

### Example 1: Create New Mapping

```bash
curl -X POST http://localhost:8000/api/v1/mcp-tools/placeholder-mappings \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "market_analyzer",
    "placeholder_mappings": {
      "market_summary": {
        "tool": "get_index_daily",
        "description": "市场概况数据"
      },
      "top_stocks": {
        "tool": "get_stock_basic_info",
        "description": "热门股票列表"
      }
    }
  }'
```

### Example 2: Get All Mappings with Pagination

```bash
curl -X GET "http://localhost:8000/api/v1/mcp-tools/placeholder-mappings?page=1&per_page=10" \
  -H "Authorization: Bearer <token>"
```

### Example 3: Bulk Update

```bash
curl -X PUT http://localhost:8000/api/v1/mcp-tools/placeholder-mappings/bulk-update \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "mappings": [
      {
        "tool_name": "tool_1",
        "placeholder_mappings": {
          "placeholder_1": {
            "tool": "mapped_tool_1",
            "description": "Updated description"
          }
        }
      }
    ]
  }'
```

## Integration with AI Trading Agents

The placeholder mappings system integrates with AI trading agents through the `MCPAgentIntegration` service:

1. **Automatic Detection**: Agents detect placeholders in prompt templates
2. **Database Lookup**: Placeholder mappings retrieved from database (cached for 1 hour)
3. **Dynamic Tool Selection**: MCP tools selected based on mapping configuration
4. **Fallback Handling**: Graceful degradation when mappings are unavailable

This database-driven approach ensures:
- **Dynamic Configuration**: Mappings can be updated without code changes
- **Centralized Management**: All mappings managed through a single interface
- **Version Control**: Changes tracked through database audit trails
- **Performance Optimization**: Caching reduces database load
- **Monitoring**: Real-time metrics for system health and performance

## Changelog

### v1.0.0 (2024-01-17)
- Initial release of MCP Placeholder Mappings API
- CRUD operations for placeholder mappings
- Bulk update capabilities
- Real-time metrics and monitoring
- Comprehensive error handling and validation