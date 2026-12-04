# Wiki 维护日志

**摘要（Summary）**：按时间记录 Wiki 的建立和后续变更。

**来源（Sources）**：无。

**最后更新（Last updated）**：2026-12-04

---

## 2026-12-01

- 初始化 Wiki，建立原始资料目录和 Wiki 目录，并创建目录页。来源文件无。
- 修复四处项目基本信息与里程碑实施方案之间的文档链接。
- 完成 M0 基线交付并核对生成结果。来源文件无。候选 RTK 现场验证列入 M2 待测。
- 复核现有工程初始化结构，将新增的 Coding_Rule.md 纳入规则快照。
- 按 M0 方案重新编写参数模板和生成脚本，完成 v2 静态验收。见 [M0 基线交付记录](../../implementation/00-baseline-record.md)。
- 完成 M1 差速底盘仿真验收，记录轮速、独立真值和断流停车。见 [M1 验收记录](../../implementation/01-sim-base-record.md)。

## 2026-12-02

- 为 M1 增加 Gazebo 图形启动参数并调整场景可见度，已确认窗口显示和两个控制器激活。见 [M1 启动与验收记录](../../implementation/01-sim-base-record.md)。
- 补充 M1 启动脚本、限速配置和平地世界的中文注释，并在 [M1 验收记录](../../implementation/01-sim-base-record.md#文件与运行顺序) 整理文件与数据流。

## 2026-12-04

- 解压并检查 [JetBot 模型包](../../worlds/JetBot_SolidWorks_Gazebo/README.md)。用临时 M1 模型加载 CAD 外观，验证 Gazebo 显示、两个控制器激活和直行。整车替换需单独处理轮径、轮距和控制接口。
- 将 JetBot 网格接入 M1 默认 `base_link` 外观。已验证 Gazebo 显示、两控制器激活，并比对生成模型的物理节点。见 [M1 验收记录](../../implementation/01-sim-base-record.md)。
- M1 底盘改为前被动万向轮、后双轮差速驱动，并复测直行、转向、倒车和断流停车。见 [前万向轮版本复测](../../implementation/01-sim-base-record.md#前万向轮版本复测)。

## 相关页面

- [[index]]
