# AI 量化交易模拟平台 - 代理开发指南

本文档为AI编码代理提供构建/测试命令和代码风格指南。

## 构建、Lint和测试命令

### 后端 (Python/FastAPI)

#### 安装依赖
```bash
cd backend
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
black .
ruff check .
mypy .
```

#### 运行测试
```bash
cd backend
pytest                           # 所有测试
pytest tests/test_mcp_api.py     # 特定测试文件
pytest tests/test_mcp_api.py::test_create_mcp  # 单个测试函数
pytest --cov=app --cov-report=html  # 覆盖率报告
```

#### 构建
```bash
cd backend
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
pnpm lint
pnpm lint --fix
```

#### 运行测试
```bash
cd frontend
pnpm test                     # 监视模式
pnpm test:run                 # 运行一次
pnpm test:run src/components/stock/StockChart.test.tsx  # 特定文件
pnpm test:run --coverage      # 覆盖率报告
```

#### 构建生产版本
```bash
cd frontend
pnpm build
```

## 代码风格指南

### 后端 (Python)

#### 导入规范
- 按标准库、第三方库、本地导入顺序分组，组间空行分隔
- 使用绝对导入，避免循环导入

#### 格式化
- Black格式化（行长度100字符），Ruff检查，遵循PEP 8

#### 类型注解
- 函数参数和返回值必须有类型注解
- 使用Pydantic模型验证数据，typing模块处理复杂类型

#### 命名约定
- 类名PascalCase，函数/变量snake_case，常量UPPER_SNAKE_CASE，私有成员前缀下划线

#### 错误处理
- HTTPException处理API错误，记录适当日志级别，使用try/except块

#### 数据库操作
- SQLAlchemy ORM，异步会话，正确处理事务和回滚

### 前端 (TypeScript/React)

#### 导入规范
- 外部依赖、内部组件/工具分组，组内字母序，使用@别名绝对路径

#### 格式化
- ESLint和Prettier，.tsx组件，.ts工具

#### 类型安全
- 组件props接口定义，TypeScript严格模式，避免any类型

#### 命名约定
- 组件PascalCase，变量/函数camelCase，常量UPPER_SNAKE_CASE，Hook以use开头

#### 组件开发
- 函数组件和Hooks，拆分大型组件，适当memoization避免重渲染

#### 状态管理
- 局部状态useState/useReducer，全局状态Context API，异步操作适当副作用处理

#### 测试
- React Testing Library，组件单元测试，hooks测试，快照测试

### API设计原则

#### RESTful实践
- 有意义资源名称，正确HTTP方法，适当状态码，版本化端点

#### 文档
- Swagger/OpenAPI，清晰端点描述，请求/响应示例

#### 安全性
- 身份验证授权，输入验证清理，HTTPS，避免敏感信息泄露

### 数据库设计

#### 模式设计
- SQLAlchemy模型定义，外键关系，适当索引

#### 迁移
- Alembic管理，迁移脚本，升级降级逻辑

### 性能优化

#### 后端
- 连接池，Redis缓存，查询优化，异步处理

#### 前端
- 代码分割懒加载，优化静态资源，React.memo和useMemo，虚拟滚动

### 日志记录

#### 后端
- Python logging模块，不同环境日志级别，上下文信息，避免敏感信息

#### 前端
- console.error记录错误，开发详细日志，生产减少输出
