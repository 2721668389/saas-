#!/bin/bash

echo "🚀 启动社团管理系统..."
echo ""

# 激活虚拟环境
source venv/bin/activate

# 后台启动Django服务器
python manage.py runserver 0.0.0.0:8000 &
SERVER_PID=$!

# 等2秒让服务器启动
sleep 2

# 自动打开浏览器
echo "🌐 自动打开浏览器：http://localhost:8000"
xdg-open http://localhost:8000 2>/dev/null || open http://localhost:8000 2>/dev/null || start http://localhost:8000 2>/dev/null

echo ""
echo "✅ 启动成功！按 Ctrl+C 停止服务器"
echo ""

# 等待服务器进程
wait $SERVER_PID
