# AI 量化交易模拟平台 - 代理开发指南

本文档为AI编码代理提供了在此代码库中工作的必要信息，包括构建/测试命令和代码风格指南。

## 构建、Lint和测试命令

### 后端 (Python/FastAPI)

#### 安装依赖
```bash
cd backend
pip install -e .
# 或者包含开发依赖
pip install -e ".[dev]"
```

#### 启动开发服务器
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Linting
```bash
cd backend
# 格式化代码
black .
# 代码检查
ruff check .
# 类型检查
mypy .
```

#### 运行测试
```bash
cd backend
# 运行所有测试
pytest
# 运行特定测试文件
pytest tests/test_mcp_api.py
# 运行特定测试函数
pytest tests/test_mcp_api.py::test_create_mcp
# 运行测试并生成覆盖率报告
pytest --cov=app --cov-report=html
```

#### 构建
```bash
cd backend
# 构建wheel包
python -m build
```

### 前端 (React/TypeScript)

#### 安装依赖
```bash
cd frontend
pnpm install
```

#### 启动开发服务器
```bash
cd frontend
pnpm dev
```

#### Linting
```bash
cd frontend
# ESLint检查
pnpm lint
# 可以添加 --fix 参数自动修复部分问题
pnpm lint --fix
```

#### 运行测试
```bash
cd frontend
# 运行所有测试（监视模式）
pnpm test
# 运行所有测试一次
pnpm test:run
# 运行特定测试文件
pnpm test:run src/components/stock/StockChart.test.tsx
# 运行测试并生成覆盖率报告
pnpm test:run --coverage
```

#### 构建生产版本
```bash
cd frontend
pnpm build
```

## 代码风格指南

### 后端 (Python)

#### 导入规范
- 按照标准库、第三方库、本地导入的顺序分组
- 每组之间用空行分隔
- 使用绝对导入而非相对导入
- 避免循环导入

#### 格式化
- 使用Black作为代码格式化工具，行长度为100字符
- 使用Ruff进行额外的linting检查
- 遵循PEP 8规范

#### 类型注解
- 所有函数参数和返回值必须有类型注解
- 使用Pydantic模型进行数据验证
- 使用typing模块处理复杂类型

#### 命名约定
- 类名使用PascalCase
- 函数和变量使用snake_case
- 常量使用UPPER_SNAKE_CASE
- 私有成员以下划线开头

#### 错误处理
- 使用HTTPException处理API错误
- 记录适当的日志级别（debug, info, warning, error）
- 在适当的地方使用try/except块

#### 数据库操作
- 使用SQLAlchemy ORM
- 使用异步会话
- 正确处理事务和回滚

### 前端 (TypeScript/React)

#### 导入规范
- 按照外部依赖、内部组件/工具的顺序分组
- 每组内按字母顺序排列
- 使用绝对路径导入（通过@别名）

#### 格式化
- 使用ESLint和Prettier保持一致的代码风格
- 组件文件使用.tsx扩展名，工具文件使用.ts扩展名

#### 类型安全
- 所有组件props必须有明确的接口定义
- 使用TypeScript严格模式
- 避免使用any类型

#### 命名约定
- 组件名使用PascalCase
- 变量和函数使用camelCase
- 常量使用UPPER_SNAKE_CASE
- Hook函数以use开头

#### 组件开发
- 优先使用函数组件和Hooks
- 将大型组件拆分为更小的子组件
- 使用适当的memoization避免不必要的重渲染

#### 状态管理
- 局部状态使用useState/useReducer
- 全局状态考虑使用Context API或其他状态管理方案
- 异步操作使用适当的副作用处理

#### 测试
- 使用React Testing Library编写测试
- 为组件编写单元测试
- 为hooks编写测试
- 使用快照测试保护UI一致性

### API设计原则

#### RESTful实践
- 使用有意义的资源名称
- 正确使用HTTP方法（GET, POST, PUT, DELETE）
- 返回适当的HTTP状态码
- 版本化API端点

#### 文档
- 使用Swagger/OpenAPI文档化API
- 为所有端点提供清晰的描述
- 包含请求/响应示例

#### 安全性
- 实施适当的身份验证和授权
- 对用户输入进行验证和清理
- 使用HTTPS
- 避免敏感信息泄露

### 数据库设计

#### 模式设计
- 使用SQLAlchemy模型定义数据库结构
- 正确定义外键关系
- 添加适当的索引以提高查询性能

#### 迁移
- 使用Alembic管理数据库迁移
- 为每个变更创建迁移脚本
- 在迁移中包含升级和降级逻辑

### 性能优化

#### 后端
- 使用连接池管理数据库连接
- 实施缓存策略（Redis）
- 优化数据库查询
- 使用异步处理长时间运行的任务

#### 前端
- 代码分割和懒加载组件
- 优化图片和其他静态资源
- 使用React.memo和useMemo避免不必要的重渲染
- 实施虚拟滚动处理大型列表

### 日志记录

#### 后端
- 使用Python标准logging模块
- 为不同环境配置不同的日志级别
- 包括适当的上下文信息
- 避免记录敏感信息

#### 前端
- 使用console.error记录错误
- 在开发环境中使用详细日志
- 在生产环境中减少日志输出