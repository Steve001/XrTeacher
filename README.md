# XrTeacher - 沉浸式教师课程平台

给教师使用的沉浸式课程生成平台，选择课题和场景后，AI 自动生成第一人称视角的视频课程。

## 技术栈

- **前端**: Vue 3 + Vite + TailwindCSS + Ant Design Vue
- **后端**: Python FastAPI + SQLAlchemy + SQLite
- **AI**: Claude API (内容生成) + Seedance API (视频生成)

## 快速启动

### 1. 后端

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 编辑 .env 填入你的 ANTHROPIC_API_KEY 和 SEEDANCE_API_KEY

# 启动后端
uvicorn app.main:app --reload --port 8000
```

后端 API 文档: http://localhost:8000/docs

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

前端地址: http://localhost:5173

## 使用流程

1. 在首页选择课题（如"四大发明"）或创建自定义课题
2. 选择场景（如"博物馆"）
3. 系统自动生成课程大纲和节点内容（Claude AI）
4. 在课程编辑器中审查和编辑节点内容
5. 添加自定义节点（如"造纸术 - 详细技法"）
6. 点击"生成视频"触发 Seedance 视频生成
7. 预览和下载生成的课程视频

## 目录结构

```
├── frontend/          # Vue3 前端
│   ├── src/
│   │   ├── views/     # 页面组件
│   │   ├── components/# 通用组件
│   │   ├── api/       # API 封装
│   │   ├── stores/    # Pinia 状态管理
│   │   └── router/    # 路由配置
│   └── package.json
└── backend/           # FastAPI 后端
    └── app/
        ├── models/    # 数据库模型
        ├── schemas/   # Pydantic 数据模型
        ├── routers/   # API 路由
        └── services/  # Claude & Seedance 服务
```
