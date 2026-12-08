# Wiki 维护日志

**摘要（Summary）**：按时间记录 Wiki 的建立和后续变更。

**来源（Sources）**：无。

**最后更新（Last updated）**：2026-12-08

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
- 清理 JetBot 独立 Harmonic 演示的解压副本和 Python 字节码缓存。完整演示保存在 [JetBot 原压缩包](../../worlds/JetBot_SolidWorks_Gazebo_Harmonic.zip)。

## 2026-12-08

- M1 默认加载新导出的 SolidWorks URDF，实现前双万向轮、后双轮差速布局。已复测直行、左右转、倒车和断流停车。见 [CAD 车型复测](../../implementation/01-sim-base-record.md#双前万向轮-cad-车型复测)。

## 相关页面

- [[index]]

## 2026-12-08 代码精简

- 2026-12-08 精简 [M0](../../scripts/generate_robot_config.py) 与 [M1](../../scripts/launch_sim.py) 脚本，合并固定坐标系生成和启动退出处理。URDF 与控制器参数对比一致，Gazebo 直行、左右转、倒车和断流停车复测通过。

## 2026-12-08 旧车型清理

- 删除 JetBot 压缩包、网格、说明和许可证。早期日志中的 JetBot 链接已失效。[当前车型](../../双轮差速小车/urdf/双轮差速小车.urdf) 的 15 个文件校验一致，无界面 Gazebo 启动后两个控制器均成功激活。

## 2026-12-08 模型目录整理

- 将[双轮差速小车](../../models/双轮差速小车/urdf/双轮差速小车.urdf)完整移入 `models/`，更新启动脚本、VS Code 配置和文档入口。早期日志里的根目录车型路径已迁移。15 个文件的哈希一致，从工程外启动 Gazebo 后两个控制器均激活。

## 2026-12-08 双窗口仿真方案

- 根据桌面 Gazebo Classic 11.10.2 实例与本机 RViz2 安装情况，修订[实施方案](../../implementation/README.md)中 M0 至 M4 的平台、坐标、可视化和验收安排。[M1 迁移](../../implementation/01-sim-base.md)待执行，现有启动程序和历史验收数据继续对应 Fortress。
