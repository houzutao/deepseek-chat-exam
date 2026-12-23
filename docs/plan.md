# 开发与验证计划
从最新 dev 依次建立五个 feature 分支，每次验证后以 no-ff 合并并保留分支。
1. docs-and-init 定义协议、安装依赖、构建空页面。
2. auth 建表，测试重复注册、错误密码、令牌失效。
3. sessions 测试会话生命周期与跨用户隔离。
4. chat-sse-think-search-model 验证两模型和全部开关组合、历史、重新生成与兼容接口。
5. docker-deploy 静态解析部署文件。使用 SQLite、Uvicorn、Vite 与浏览器验证用户流程并保存截图，停止服务并复核分支。
