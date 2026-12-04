# M1 差速仿真底盘

在 Ubuntu 22.04 和 ROS 2 Humble 中跑通 Gazebo Fortress 的驱动轮控制。前置条件为 [M0](00-baseline.md) 的仿真参数、左右轮接口和坐标系已确定。

## 实施步骤

1. **确认运行环境。** 记录 Gazebo、ROS 2 和 `gz_ros2_control` 的实际版本。先用 `ros2 launch gz_ros2_control_demos diff_drive_example.launch.py` 启动官方示例验证插件能够加载，再启动项目模型。仿真参与节点及录包统一用仿真时间。[Gazebo 集成文档](https://control.ros.org/humble/doc/gz_ros2_control/doc/index.html)
2. **建立模型。** 用 M0 生成的布局 URDF 扩充仿真所需的质量、惯量、碰撞、轮地接触和支撑结构。以 0.10 m 轮半径、0.40 m 轮距起步。检查轮关节轴线和正方向、重心和落地姿态。将落粉口及传感器坐标系保留在机器人描述中。
3. **配置控制器。** 给左右轮声明 `velocity` 命令接口和可用的 `position` 或 `velocity` 状态接口。用 `gz_ros2_control` 连接仿真关节，启动 `diff_drive_controller` 和 `joint_state_broadcaster`。差速控制器使用反馈计算里程计，保持 `open_loop: false`、`enable_odom_tf: false`，让 M2 的局部 EKF 负责 TF。检查只有预期的控制器占用轮速命令接口。[Humble 差速控制器文档](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)
4. **跑单项运动。** 使用仿真专用速度输入依次发零速、直行、原地左转、原地右转和定曲率行驶。记录输入速度、左右轮反馈、轮式里程计及 Gazebo 真值。对照下表核验左右轮符号。再分别从轮速回算前向速度与角速度，检查轮径和轮距是否被正确加载。
5. **验证超时和启停。** 连续发送一段低速指令后停止发布，记录指令过期、目标速度归零、实测轮速归零的时刻。重启仿真，确认模型在收到首条有效指令前保持静止。M4 再验证 Nav2 和任务层接入后的完整故障链。

| 仿真指令示例 | 按默认仿真轮径和轮距计算的轮速 |
| --- | --- |
| 前进 `v = 0.20 m/s`，`ω = 0` | 左右轮均为 `+2.00 rad/s` |
| 原地左转 `v = 0`，`ω = 0.50 rad/s` | 左轮 `−1.00 rad/s`，右轮 `+1.00 rad/s` |
| 左弧 `v = 0.20 m/s`，`ω = 0.20 rad/s` | 左轮 `+1.60 rad/s`，右轮 `+2.40 rad/s` |

表中是未受限速和加速度限制的理论值。测试前记录生效的限速、稳态取样窗口和轮速允许差。运动中的 Gazebo 真值用于区分数学配置偏差和轮地接触造成的偏差。

## 验收与交付

启动命令、短跑数据包和实测结果见 [M1 验收记录](01-sim-base-record.md)。

- [x] `ros2 control list_controllers` 显示预期控制器已激活，`ros2 control list_hardware_interfaces` 显示左右 `velocity` 命令接口被正确占用。[Humble CLI 文档](https://control.ros.org/humble/doc/ros2_control/ros2controlcli/doc/userdoc.html)
- [x] 正向、左转和右转的轮速符号及车身运动一致。稳态轮速与按生效配置计算的值之差在试验前确定的范围内。
- [x] 轮式里程计持续更新，差速控制器未发布 `odom → base_link`。断开速度发布后可观察到减速至停止。
- [x] 交付可重复启动的仿真入口、模型、控制器配置以及短跑数据包和真值对照结果。
