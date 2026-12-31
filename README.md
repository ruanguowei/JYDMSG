# 景德镇艺术职业大学美术馆小程序（云开发）

基于微信小程序云开发（CloudBase）的参展作品征集、专家评审与馆藏展示平台。

**第一版迭代目标**：在保留现有参展作品征集与专家评审功能的基础上，新增**小程序馆藏作品展示页**与配套 **Web 管理后台**，实现藏品多图上传、分类管理与展陈展示。通过小程序端流畅浏览馆藏作品与详情、后台完成藏品增删改查及多图维护作为可观察验收结果。

## 环境信息

- **云开发环境 ID**：`jdzyzdmsg-5g4rgrjl2008796f`（`ap-shanghai`，配置见 [cloudbaserc.json](cloudbaserc.json)）
- **CLI 工具**：CloudBase CLI（`tcb`，已连通验证）

## 目录结构

- `AGENTS.md`：项目协作规则、派发约定与风险验收规范
- `miniprogram/`：小程序前端代码、页面、组件与静态资源
- `cloudfunctions/`：云函数源码（评审、作品查询、数据维护等）
- `cloud-image-downloader/`：云存储图片批量下载工具
- `docs/`：项目文档（[云函数使用文档.md](docs/云函数使用文档.md)、[项目总览](docs/00-项目总览.md)、[待办事项与风险](docs/08-待办事项与风险.md)、[项目工作流](docs/09-项目工作流.md)）
- `scripts/`：协作检查脚本（`check_accounts.py`、`check_quota.py`）
- `tools/`：测试页面、数据生成与日期格式修复等辅助脚本
- `其他文件/`：历史数据导出样本与参考图片
- `project.config.json` / `project.private.config.json`：微信开发者工具配置
- `cloudbaserc.json`：CloudBase CLI 环境配置
- `uploadCloudFunction.sh`：云函数部署脚本

## 常用命令

```bash
# 派发任务前核对账号与额度
python3 scripts/check_quota.py
python3 scripts/check_accounts.py

# 查看已关联的云开发环境
tcb env list

# 部署云函数示例（涉及生产变更需先获用户授权）
tcb fn deploy <函数名> -e jdzyzdmsg-5g4rgrjl2008796f
```

## 协作入口

用户在一个主对话里提需求、反馈和做决定，主助手负责接续、派发与验收。新开对话或恢复上下文时，请先读以下文档：

[协作规则](AGENTS.md) · [项目总览](docs/00-项目总览.md) · [待办事项与风险](docs/08-待办事项与风险.md) · [工作流与验证清单](docs/09-项目工作流.md) · [馆藏模块需求与接口契约](docs/10-馆藏模块需求与接口契约.md)
