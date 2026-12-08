# Wiki 目录

**摘要（Summary）**：从这里查找已整理的工程资料和维护日志。

**来源（Sources）**：无。

**最后更新（Last updated）**：2026-12-08

---

资料摄取完成后，在这里登记新页面，并附一句内容说明。

## 工程交付记录

- [M0 参数生成](../../scripts/generate_robot_config.py)与 [M1 仿真启动](../../scripts/launch_sim.py) · 共用配置校验、固定坐标系和控制器参数生成逻辑。
- [M0 基线交付记录](../../implementation/00-baseline-record.md) · 仿真与真车参数、联调接口、误差预算和 v2 验证记录。
- [工程初始化记录](../init-state.json) · 保存本次采用的规则文件与 SHA-256。
- [双窗口仿真方案](../../implementation/README.md#仿真平台与实施顺序) · [M1 迁移与复测](../../implementation/01-sim-base.md)计划采用 Gazebo Classic 11 和 RViz2，尚未实施。
- [M1 Fortress 验收记录](../../implementation/01-sim-base-record.md) · Gazebo 图形启动、SolidWorks 双前万向轮车型复测和历史短跑数据包。
- [双轮差速小车](../../models/双轮差速小车/urdf/双轮差速小车.urdf) · 当前唯一的车型资源，采用双前万向轮和双后轮差速驱动。

## 相关页面

- [[log]] — 记录 Wiki 初始化和后续变更。
