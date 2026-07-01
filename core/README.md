# 智能排班与诊室服务管理子系统演示版

这是一个本地可运行的 Python 演示系统，用于展示“智慧医院门诊服务平台智能排班与诊室服务管理子系统”的核心功能。

系统已接入：

- SQL Server 测试数据库：`SmartHospitalSchedulingDemo`
- DeepSeek AI：通过环境变量 `DEEPSEEK_API_KEY` 和 `DEEPSEEK_MODEL`

## 运行方式

进入 `core` 目录：

```powershell
cd core
```

初始化 SQL Server 测试库和测试数据：

```powershell
python init_db.py
```

启动本地服务：

```powershell
python server.py
```

浏览器打开：

```text
http://127.0.0.1:8000
```

## 可选环境变量

默认使用本机 SQL Server 默认实例和 Windows 身份验证：

```text
SCHEDULING_SQL_SERVER=localhost
SCHEDULING_DB_NAME=SmartHospitalSchedulingDemo
SCHEDULING_SQL_DRIVER=ODBC Driver 18 for SQL Server
```

DeepSeek：

```text
DEEPSEEK_API_KEY=你的key
DEEPSEEK_MODEL=deepseek-chat 或其他可用模型
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

## 数据库表

初始化脚本会创建以下测试表：

- `sh_departments`
- `sh_doctors`
- `sh_rooms`
- `sh_slots`
- `sh_schedule`
- `sh_events`

## 已实现的演示功能

- 患者智能预约推荐
- DeepSeek 推荐解释
- 候诊时间预测
- 高峰期分流提示
- 医生停诊后的自动改约建议
- 诊室状态看板
- 今日智能排班展示
- 管理驾驶舱
- DeepSeek 管理建议
- SQL Server 测试数据读写

## 后端核心接口

- `GET /api/overview`
- `GET /api/schedule`
- `GET /api/dashboard`
- `GET /api/ai-status`
- `GET /api/wait/<schedule_id>`
- `POST /api/recommend`
- `POST /api/leave-simulate`
- `POST /api/room-status`

## 说明

该系统用于本地演示和报告答辩展示。核心业务判断仍由本地规则和 SQL Server 数据完成，DeepSeek 主要用于生成患者可理解的推荐解释和管理人员可执行的运营建议。这样既能体现 AI 化，也能保证演示稳定。
