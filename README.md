# 零样式 DeepSeek 聊天

React、TypeScript、Vite 与 FastAPI 通过同源 /api 通信。页面使用浏览器默认排版，支持 Markdown 表格、代码块、复制、重新生成、思考与来源回放。详见 [规格](docs/spec.md) 和 [计划](docs/plan.md)。

## 本地运行

在项目根目录打开两个 PowerShell 窗口。建议 Python 3.13 或 3.14、Node 20.19+ 或 22.12+。两个窗口先执行以下命令，将缓存留在项目目录。

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP = $env:TMP = "$PWD\.tmp"
$env:PIP_CACHE_DIR = "$PWD\.tmp\pip"
$env:npm_config_cache = "$PWD\.tmp\npm"
```

第一个窗口安装并启动后端。已有虚拟环境和依赖时可直接进入 backend 执行最后一行。

```powershell
python -m venv backend/.venv
Set-Location backend
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

第二个窗口启动前端。

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

打开 http://127.0.0.1:5173 ，注册并输入首个问题。使用 Ctrl+C 分别停止两个进程。后端目录执行 `.venv/Scripts/python.exe -m pytest -q`，前端目录执行 `npm.cmd run build`。

## 配置与限制

- 默认无需配置，SQLite 位于 backend/data/deepseek_chat.db。可复制根目录 .env.example 为 .env 并填入 DATABASE_URL，例如 `mysql+pymysql://chat:password@127.0.0.1:3306/deepseek_chat?charset=utf8mb4`。需先创建数据库并授权，可导入 backend/sql/schema.sql 或由 ORM 建表。
- JWT_SECRET 留空时每次启动重新生成。需保留登录状态时配置至少 32 字节的随机密钥。令牌保存在 localStorage，24 小时到期，登出会撤销同账号所有令牌。
- 无 API_KEY 时返回演示文本。可设置 API_KEY、BASE_URL（包含版本前缀）、FLASH_MODEL、PRO_MODEL。模型名以服务商实际可用值为准。接口应支持 POST /chat/completions、thinking 参数及 SSE 的 delta.content 和可选 delta.reasoning_content。
- 页面自填密钥仅在当前页面内存中生效，清空即可切回演示模式。服务端密钥固定使用服务端地址。真实模式会向供应商发送问题和会话上下文。两种模式的联网搜索均为模拟检索入口，链接不代表已验证的证据。
- 项目用于受信任的本机练习。允许注册和自定义上游地址，避免直接开放到公网。复制需要 localhost 或 HTTPS。

## 容器配置

根目录 docker-compose.yml 定义 MySQL 8.0、后端与 Nginx 前端。部署前在 .env 配置独立的 MYSQL_PASSWORD、MYSQL_ROOT_PASSWORD 和 JWT_SECRET，建议使用随机十六进制字符串以避免 URL 特殊字符。Compose 自动组装内部数据库地址，首次空卷加载 schema.sql。健康检查依次等待数据库表、后端和前端就绪。仅前端映射 127.0.0.1:8080，/api/ 反代到 backend:8000 并关闭响应缓冲。此次只做静态检查。
