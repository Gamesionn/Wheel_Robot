# M1 差速底盘与双窗口仿真

**状态（2026-12-08）**　Gazebo Classic 11 与 RViz2 联调待实施。原 [Fortress 验收记录](01-sim-base-record.md)保留作回归对照。现有 [启动脚本](../scripts/launch_sim.py)仍调用 Fortress，下文描述迁移后的目标。

## 第一次打开时应该看到什么

| 窗口 | 观察内容 | 如何核对 |
| --- | --- | --- |
| Gazebo Classic 11 | 平地、车身、双后驱轮、两个前万向轮 | 直行时后轮同向，左转时左轮反转，倒车时前叉可自由掉头 |
| RViz2 | Grid、RobotModel、TF 和轮式 Odometry | 同一条指令下车头方向、转弯方向与 Gazebo 一致，前叉和车轮随关节反馈更新 |

Gazebo 计算物理运动，RViz2 显示 ROS 2 收到的状态。车轮打滑时，两边的位置可以不同。用同一时段的里程计和仿真真值计算误差，截图仅作辅助。

## 启动与接入

1. **确认已有实例。** 先核对目标 Gazebo 主服务地址、ROS 域和场景，检查 `/spawn_entity` 服务、唯一的 `/clock` 发布方及已有实体。仅在同一实例具备 ROS 插件、场景匹配时复用。已有 `wheel_robot` 时先核对模型和控制器，避免重复生成。外部启动的窗口由用户管理。
2. **准备 Classic 场景。** 本次查看的桌面实例由 `/usr/bin/gazebo` 直接启动，服务端未加载 ROS 插件。实施时先保存需要保留的场景，再由 ROS 2 启动带 `libgazebo_ros_init.so` 和 `libgazebo_ros_factory.so` 的 Classic 服务端及图形客户端。若原窗口需保留，新实例用独立的 `GAZEBO_MASTER_URI` 和 ROS 域，避免争用端口或时钟。所有项目节点与 RViz2 使用项目所在域。
3. **迁移世界与车型。** 计划新增 `worlds/m1_flat.world`，沿用[原平地场景](../worlds/m1_flat.sdf)的光照、地面和 1 ms 物理步长，移除 Fortress 专属系统插件。以[当前 URDF](../models/双轮差速小车/urdf/双轮差速小车.urdf)为唯一车型来源，沿用后轮轴向、右前万向轮铰点修正、圆柱接地和固定坐标系。模型只在运行时适配，7 个网格使用两端都可解析的本地资源 URI。
4. **加载控制器。** 从同一份适配后的 `robot_description` 启动 `robot_state_publisher`，用 `gazebo_ros/spawn_entity.py` 创建小车。改用 `gazebo_ros2_control/GazeboSystem` 与 `libgazebo_ros2_control.so`，由插件创建唯一控制器管理器。依次激活 `joint_state_broadcaster` 和 `diff_drive_controller`。仅后轮占用速度命令接口，前轮四个被动关节仅提供状态，检查未被锁住。[Humble Classic 控制插件](https://control.ros.org/humble/doc/gazebo_ros2_control/doc/index.html)
5. **统一时钟与真值。** Classic 直接提供仿真时钟，各仿真节点与 RViz2 启用 `use_sim_time`，录包使用仿真时间。计划用 `libgazebo_ros_p3d.so` 记录 `world` 下的 `base_link` 位姿，将输出重映射到 `/ground_truth/odom`。Classic 启动链不再加载 Fortress 桥接和真值插件。真值单独记录，不直接作为定位或控制输入。[P3D 插件源码](https://github.com/ros-simulation/gazebo_ros_pkgs/blob/ros2/gazebo_plugins/src/gazebo_ros_p3d.cpp)
6. **打开 RViz2。** 计划让 `python3 scripts/launch_sim.py --gui` 一次打开两个窗口并载入 `config/m1.rviz`，无参数时保留无界面试验。RViz2 关闭或重新连接时不重置物理仿真。启动器退出时只清理自己创建的进程和实体。[RViz2 使用指南](https://github.com/ros2/ros2_documentation/blob/humble/source/Tutorials/Intermediate/RViz/RViz-User-Guide/RViz-User-Guide.rst)

## 坐标与数据

- **M1 独立运行**时，RViz2 的 Fixed Frame 选 `odom`。仅在未启动局部 EKF 的独立模式下，运行时覆盖 `enable_odom_tf: true`，由差速控制器提供 `odom → base_link`。RobotModel 读取 `/robot_description`，关节反馈经 `/joint_states` 和状态发布器生成 TF。Odometry 订阅 `/diff_drive_controller/odom`。
- **M2 起**恢复 [M0 默认值](00-baseline-record.md) `enable_odom_tf: false`，由局部 EKF 独占 `odom → base_link`。全局 EKF 接通后切换到 `map`。两种模式互斥，不用静态变换固定移动中的车体。
- 真值的 `world` 与里程计的 `odom` 起点可能不同。按初始位姿和采样时间对齐后比较平面轨迹，不发布第二条指向 `base_link` 的真值 TF。

## 运动复测

使用 [M0 控制设置](../config/robot_sim.yaml)和 [M1 限速](../config/m1_controllers.yaml)，保持反馈里程计、50 Hz 控制与里程计、0.50 s 指令超时。通过 `/diff_drive_controller/cmd_vel_unstamped` 以 20 Hz 发送 `geometry_msgs/msg/Twist`。按当前轮半径 0.110 m、轮距 0.368 m 计算，左右轮角速度分别为 `(v − 0.184ω) / 0.110` 和 `(v + 0.184ω) / 0.110`。

| 工况 | v（m/s） | ω（rad/s） | 左轮（rad/s） | 右轮（rad/s） |
| --- | ---: | ---: | ---: | ---: |
| 静止 | 0 | 0 | 0 | 0 |
| 直行 | 0.20 | 0 | 1.818 | 1.818 |
| 原地左转 | 0 | 0.50 | −0.836 | 0.836 |
| 原地右转 | 0 | −0.50 | 0.836 | −0.836 |
| 左弧 | 0.20 | 0.20 | 1.484 | 2.153 |
| 倒车 | −0.14 | 0 | −1.273 | −1.273 |

## 验收与交付

- [ ] 一次启动两个窗口，场景内仅一辆车，RViz2 无网格丢失和持续 TF 报错。暂停再继续时，两端跟随同一仿真时钟。重启后收到首条指令前保持静止。
- [ ] 用 `ros2 control list_controllers --claimed-interfaces` 和 `ros2 control list_hardware_interfaces` 检查两个控制器均为 `active`、后轮独占命令接口、六个活动关节均有反馈。用 `ros2 topic info /clock -v` 核对时钟来源。
- [ ] 逐项复测上表，沿用[原验收记录](01-sim-base-record.md)的稳态取样方法。单轮误差 ≤ 0.12 rad/s，真值线速度和角速度相对指令的误差分别 ≤ 0.035 m/s、0.100 rad/s。
- [ ] 从 0.20 m/s 直行断流，记录最后指令、`cmd_vel_out` 归零和两后轮连续 0.20 s 不超过 0.05 rad/s 的时刻。确认停稳用时 ≤ 1.00 s，真值位移 ≤ 0.25 m。
- [ ] 交付 Classic 场景、启动入口、RViz2 配置、双窗口截图、新录包和对照结果。核对无界面模式和已有实例接入，单独记录 Classic 版本与失败项，保留原 Fortress 数据。
