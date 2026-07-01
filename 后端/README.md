# 后端演示说明

本目录是“智慧医院门诊服务平台智能排班与诊室服务子系统”的后端演示代码。代码不追求完整上线，而是突出本项目的关键技术路线和展示亮点：患者预约推荐、候诊预测、高峰分流、号源并发控制和分层架构。

## 技术点

| 技术点 | 项目中的作用 | 展示时可强调 |
| --- | --- | --- |
| Spring Boot 3 | 快速构建后端服务和 REST 接口 | 系统采用企业级后端框架，便于扩展和维护 |
| RESTful API | 前后端分离的数据接口 | 前端页面通过标准接口获取排班、预约和预测数据 |
| Bean Validation | 对请求参数进行自动校验 | 防止空患者编号、非法病情等级等错误数据进入业务层 |
| 分层架构 | Controller、Service、Repository、DTO、Domain 分离 | 代码结构清晰，便于说明软件工程设计思想 |
| Redis + Lua | 高峰预约下的原子号源预扣 | 防止多人同时预约最后一个号导致超卖 |
| 可解释评分模型 | 根据候诊时间、余号、高峰指数、医生负荷生成推荐 | 体现 AI 化和服务患者，不只是后台排班 |
| 候诊预测模型 | 估算预计等待时间并给出分流建议 | 支持患者错峰预约，也支持管理员动态扩容 |
| Springdoc OpenAPI | 自动生成接口文档 | 可通过浏览器展示接口清单，显得工程化 |
| Actuator | 暴露健康检查和指标接口 | 体现系统可运维、可监控 |

## 演示接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/slots/{slotId}/seed?capacity=20` | POST | 初始化某个号源容量 |
| `/api/reservations` | POST | 提交患者预约，触发 Redis Lua 原子扣减 |
| `/api/slots/{slotId}` | GET | 查看号源剩余量和预约记录 |
| `/api/intelligent/recommendations` | POST | 获取患者智能预约推荐 |
| `/api/intelligent/queue-forecast` | GET | 获取候诊预测和高峰分流建议 |
| `/swagger-ui.html` | GET | 查看 OpenAPI 接口文档页面 |
| `/actuator/health` | GET | 查看服务健康状态 |

## 示例命令

```bash
curl -X POST "http://localhost:8088/api/slots/clinic-101/seed?capacity=20"
curl -X POST "http://localhost:8088/api/reservations" -H "Content-Type: application/json" -d "{\"slotId\":\"clinic-101\",\"patientId\":\"P1001\",\"doctorId\":\"D2001\"}"
curl -X GET "http://localhost:8088/api/slots/clinic-101"
```

```bash
curl -X POST "http://localhost:8088/api/intelligent/recommendations" -H "Content-Type: application/json" -d "{\"patientId\":\"P1001\",\"departmentId\":\"internal\",\"visitDate\":\"2026-07-01\",\"preferredPeriod\":\"下午\",\"symptomLevel\":3}"
curl -X GET "http://localhost:8088/api/intelligent/queue-forecast?waitingPatients=45&availableDoctors=4&hour=9"
```

## 展示讲解稿

可以这样讲：

“后端采用 Spring Boot 3 构建 RESTful API，整体按 Controller、Service、Repository、DTO 和 Domain 分层。患者预约时，系统不是简单写数据库，而是使用 Redis + Lua 脚本把判断余号、判断重复预约、扣减号源和写入预约标记合并成一次原子操作，解决门诊高峰期多人同时抢号导致的超卖问题。”

“智能化部分做了两个展示接口。第一个是患者预约推荐接口，它会综合候诊时间、剩余号源、高峰指数、医生负荷、患者偏好和病情等级进行评分排序，并返回推荐理由。第二个是候诊预测接口，它根据候诊人数、可用医生数量和时段高峰系数估算等待时间，同时给患者错峰建议、给管理员扩容建议。所以本系统的排班不是只服务医生管理，而是通过排班和诊室调度反过来服务患者，减少患者等待时间。”
