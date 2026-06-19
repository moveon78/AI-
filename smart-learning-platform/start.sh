#!/bin/bash

echo "正在启动智能刷题学习平台..."

# 启动后端
cd backend
echo "安装后端依赖..."
pip install -r requirements.txt

echo "启动后端服务..."
nohup uvicorn main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!
echo "后端服务已启动 (PID: $BACKEND_PID)"

# 启动前端
cd ../frontend
echo "安装前端依赖..."
npm install

echo "启动前端服务..."
nohup npm run dev > frontend.log 2>&1 &
FRONTEND_PID=$!
echo "前端服务已启动 (PID: $FRONTEND_PID)"

cd ..

echo ""
echo "========================================="
echo "智能刷题学习平台已启动！"
echo "========================================="
echo "后端API: http://localhost:8000"
echo "前端页面: http://localhost:5173"
echo ""
echo "如果在服务器上运行，请使用服务器IP访问："
echo "前端: http://YOUR_SERVER_IP:5173"
echo "========================================="
echo ""
echo "查看日志："
echo "  后端: tail -f backend/backend.log"
echo "  前端: tail -f frontend/frontend.log"
echo ""
echo "停止服务："
echo "  kill $BACKEND_PID $FRONTEND_PID"
echo ""
