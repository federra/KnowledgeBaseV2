# 知识库前端协作框架设计

## 一、目标与边界

建立一个可上传 GitHub、支持两位协作者并行开发、可测试并可部署上线的正式前端工程。

首期只包含两个业务模块：

- 选题决策：候选选题、结构化评估、正反证据和 AI 对话的页面框架。
- 素材库：素材上传、筛选、列表和详情的页面框架。

现有单文件 Demo 保留为交互参考，不继续作为生产代码扩展。本阶段不实现后端、数据库、真实 AI 调用、用户登录和外部平台采集。

## 二、技术方案

采用 React、TypeScript、Vite 和 React Router，建立模块化单体前端。使用 CSS Modules 与全局设计变量管理样式，避免业务样式相互污染。

工程能力包括：

- TypeScript 严格检查；
- ESLint 与 Prettier；
- Vitest 与 React Testing Library；
- 基于 `VITE_API_BASE_URL` 的统一 API 配置；
- Mock Service 与真实 API Service 可替换；
- GitHub Actions 自动执行依赖安装、检查、测试和构建；
- 生产构建输出 `dist/`，部署平台保持可替换。

不采用微前端、SSR、全局状态框架或完整组件库。出现真实需求后再引入，避免首期复杂化。

## 三、目录与模块边界

```text
frontend/
├── src/
│   ├── app/                         # 应用入口、路由与全局配置
│   ├── modules/
│   │   ├── topic-decision/          # 选题决策模块
│   │   └── material-library/        # 素材库模块
│   ├── shared/
│   │   ├── api/                     # 请求、错误和配置
│   │   ├── components/              # 最小公共组件
│   │   ├── layout/                  # 应用壳与导航
│   │   ├── styles/                  # 设计变量与全局样式
│   │   └── types/                   # 跨模块公共类型
│   └── main.tsx
├── public/
├── .env.example
├── package.json
├── README.md
└── vite.config.ts
```

每个业务模块内部统一包含：`pages/`、`components/`、`services/`、`types/`、`mocks/`和`tests/`。

约束：

1. 两个业务模块不得直接互相引用。
2. 模块只通过自身 `index.ts` 暴露公共能力。
3. 公共能力进入 `shared/`，修改公共层需要单独评审。
4. 页面只依赖 Service 接口，不直接依赖 Mock 数据。
5. API 类型后续可由 FastAPI OpenAPI Schema 生成；首期使用模块内显式类型。

## 四、页面与路由

- `/`：重定向到 `/topics`。
- `/topics`：选题决策页面框架。
- `/materials`：素材库页面框架。
- 未匹配路径：统一 404 页面。

应用壳包含品牌区、主导航、环境提示和内容容器。页面保持专业工作台的高信息密度，同时支持窄屏访问。

选题决策首版骨架包含：候选区、评估区、市场饱和度、正反证据和 AI 对话入口。

素材库首版骨架包含：上传入口、类型与来源筛选、素材列表、状态信息和详情入口。

## 五、数据与状态

首期采用模块内 Mock Service，模拟异步请求、加载、空数据和失败状态。Service 返回统一结果，不让页面读取固定 JSON 文件。

页面必须覆盖四类状态：`loading`、`success`、`empty`、`error`。AI 结论、人工确认和原始事实使用不同状态标签，保持与产品文档一致。

后端接入时只新增或替换 Service 实现，通过环境变量切换 API 地址，不改变页面结构。

## 六、协作与 Git 规则

- 选题决策负责人主要修改 `src/modules/topic-decision/`。
- 素材库负责人主要修改 `src/modules/material-library/`。
- 公共层由维护者评审后合并。
- 推荐分支：`feat/topic-decision`、`feat/material-library`。
- 每个 PR 必须通过类型检查、测试和生产构建。
- 仓库提供 `CONTRIBUTING.md`、PR 模板、模块 README 和环境变量示例。

不创建远程 GitHub 仓库、不配置外部部署账号、不写入密钥；这些操作由用户明确授权后执行。

## 七、部署设计

前端产物为静态 `dist/`，可部署至 Vercel、Cloudflare Pages 或支持 SPA 回退的静态服务器。首期提供平台无关构建和部署说明，不绑定供应商。

GitHub Actions 负责持续集成，不默认执行生产发布。选择部署平台后再增加对应 CD Workflow 和密钥配置。

## 八、测试与验收

最低测试范围：

- 应用能够启动并渲染应用壳；
- `/topics`和`/materials`能够独立访问；
- 主导航切换正确；
- Mock Service 的成功、空数据和失败状态可验证；
- 两个模块不存在跨模块直接引用；
- TypeScript、Lint、测试和生产构建全部通过。

完成标准：协作者克隆仓库后能够按 README 一条命令启动；两人可在独立目录开发并通过 PR 合并；构建产物具备部署条件；现有 Demo 与项目文档未被破坏。
