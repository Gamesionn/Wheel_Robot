# M1 差速仿真底盘验收记录

2026-12-01 完成验收。环境为 Ubuntu 22.04.5、ROS 2 Humble、Gazebo Fortress 6.18.0、`gz_ros2_control` 0.7.21、`diff_drive_controller` 2.54.1、`ros_gz_bridge` 0.244.26、`rosbag2` 0.15.17。项目启动前运行了 0.7.21 官方差速演示。演示源码放在临时目录，只加 `-s` 以无界面运行。演示的两个控制器均处于 `active`，差速控制器占用左右轮的速度命令接口。[官方 0.7.21 演示源码](https://github.com/ros-controls/gz_ros2_control/tree/0.7.21/gz_ros2_control_demos)

## 启动和复查

> 本页命令和数据对应 Fortress。Gazebo Classic 11 与 RViz2 的[迁移方案和复测清单](01-sim-base.md)尚待实施。

从仓库根目录启动。测试终端采用同样的 ROS 域，启动后等待两个控制器进入 `active`。

```bash
source /opt/ros/humble/setup.bash
export ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=87 IGN_PARTITION=wheel_robot_m1
python3 scripts/launch_sim.py --gui
```

`--gui` 同时打开 Gazebo 窗口。场景加载后，在三维视图用滚轮放大 `wheel_robot`。用于录包或批量试验时，直接运行 `python3 scripts/launch_sim.py` 启动无界面模式。

```bash
ros2 control list_controllers --claimed-interfaces
ros2 control list_hardware_interfaces
ros2 bag info implementation/m1-drive-bag
```

`joint_state_broadcaster` 与 `diff_drive_controller` 均处于 `active`。`left_wheel_joint/velocity` 与 `right_wheel_joint/velocity` 均显示 `available`、`claimed`，且只由差速控制器占用。两个驱动轮均提供 `position` 与 `velocity` 状态，控制器使用位置反馈计算里程计。

手动复查时，可用下列命令发送 60 条直行指令。发送完毕后保持指令断流，观察 `/diff_drive_controller/cmd_vel_out` 归零、`/joint_states` 轮速下降到停稳阈值。其余工况使用下表的线速度与角速度。

```bash
ros2 topic pub -s -r 20 -t 60 /diff_drive_controller/cmd_vel_unstamped \
  geometry_msgs/msg/Twist '{linear: {x: 0.20}, angular: {z: 0.0}}'
```

## 文件与运行顺序

1. [M1 启动脚本](../scripts/launch_sim.py)读取 [SolidWorks 导出的新 URDF](../models/双轮差速小车/urdf/双轮差速小车.urdf)，解析网格路径并补上仿真轮接口、真值插件和项目占位坐标系。
2. 控制器采用新模型的轮径和轮距，并读取 [M0 控制设置](../config/robot_sim.yaml)与 [M1 限速配置](../config/m1_controllers.yaml)。脚本在[平地世界](../worlds/m1_flat.sdf)中创建机器人，然后加载关节状态广播器和差速控制器。
3. 差速控制器接收 `/diff_drive_controller/cmd_vel_unstamped` 上的车体速度，将其换算为左右轮速度并写入 Gazebo。关节反馈经 `/joint_states` 发布，控制器也用轮角位置推算 `/diff_drive_controller/odom`。
4. 用 `/ground_truth/odom` 对照 Gazebo 中实际发生的运动，用 `cmd_vel_out` 与 `/joint_states` 分别检查速度目标归零和双轮停稳。[短跑数据包](#短跑数据包)保存了这些消息。

## 模型和控制参数

- 当前模型使用 SolidWorks 导出的车体、双后驱动轮和两个前万向轮。`base_link` 位于后轴中点，`+x` 为车头方向。后轮位置为 `y = ±0.184 m`，控制器轮距为 `0.368 m`、轮半径为 `0.110 m`。物理步长为 `1 ms`，控制与里程计目标为 `50 Hz`。主副天线、IMU 和落粉口沿用 M0 的占位坐标。
- 启动时将导出的 ROS 1 包路径解析为实际网格路径，统一后轮轴向，并将右前回转轴修正到车体右侧。车轮采用圆柱碰撞体，车身沿用 CAD 碰撞与惯量。四个前万向轮关节在 `/joint_states` 发布回转与滚动状态，后轴两个速度接口由差速控制器占用。
- [M1 控制器配置](../config/m1_controllers.yaml)设置线速度上限 `±0.30 m/s`、角速度上限 `±0.70 rad/s`，发布限幅后的速度目标。有限制的速度目标可在 `/diff_drive_controller/cmd_vel_out` 观测。使用 M0 的反馈里程计和 `0.50 s` 指令超时，`open_loop`、`enable_odom_tf` 与 `use_stamped_vel` 均为 `false`。[Humble 差速控制器说明](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)
- Gazebo 在 `world` 坐标系发布不加噪声的三维 `base_link` 真值，经桥接出现在 `/ground_truth/odom`。轮式里程计用 `odom` 坐标系，真值话题可独立对照。仿真节点与 rosbag 使用 `/clock`。[Fortress OdometryPublisher](https://gazebosim.org/api/sim/6/classignition_1_1gazebo_1_1systems_1_1OdometryPublisher.html)

12 月 1 日的运动验收以 `0b5774c` 为 Git 基线，使用下表所列的工作区文件和当时的前后球面支撑模型。12 月 2 日补充了 `--gui` 和场景配色。前万向轮版本的结果见后文复测。

| 文件 | SHA-256 |
| --- | --- |
| `config/robot_sim.yaml`（`m0-sim-v2`） | `d3a2011dade0b6057424f226d3d4f3b312c306486e292b538d54c663cbff4664` |
| `config/m1_controllers.yaml` | `02dc9ab0aa465846bddb132be962bf50c4a2e23f1fe3a796a6d4e194b32500f0` |
| `scripts/generate_robot_config.py` | `8741fec272b2416204cc634b87f73800ba9eea2c4d7778c4fdb1b430bdd96e62` |
| `scripts/launch_sim.py` | `9849328f98bb7e460c80f1a88716c8e562679246e2cbecc2a57edf9affbf3b98` |
| `worlds/m1_flat.sdf` | `169164fedd646f42affc2c87863c3cbe14fcc9628886f524afe841b05ea316f7` |

## 12 月 1 日实测与真值对照

每组以约 `20 Hz` 发送指令，保持 `2.4 s` 仿真时间。取结束前 `0.1 s` 至 `1.1 s` 的窗口，计算平均轮速与轮式里程计速度，以 Gazebo 位姿差换算前向速度和偏航角速度。试验前规定单轮稳态误差 `≤ 0.12 rad/s`，轮速反算与里程计的允许差为 `0.020 m/s`、`0.050 rad/s`，Gazebo 真值相对指令的允许差为 `0.035 m/s`、`0.100 rad/s`。

| 工况 `(v, ω)` | 理论轮速 `(左, 右)` rad/s | 实测平均轮速 rad/s | 轮速反算与里程计 `(v, ω)` | Gazebo 真值 `(v, ω)` | 轮反馈点数 |
| --- | --- | --- | --- | --- | ---: |
| 零速 `(0.00, 0.00)` | `(0.000, 0.000)` | `(0.000, 0.000)` | `(0.000, 0.000)` | `(0.000, 0.000)` | 51 |
| 直行 `(0.20, 0.00)` | `(2.000, 2.000)` | `(2.000, 2.000)` | `(0.200, 0.000)` | `(0.200, 0.000)` | 51 |
| 原地左转 `(0.00, 0.50)` | `(−1.000, 1.000)` | `(−1.000, 1.000)` | `(0.000, 0.500)` | `(0.000, 0.513)` | 50 |
| 原地右转 `(0.00, −0.50)` | `(1.000, −1.000)` | `(1.000, −1.000)` | `(0.000, −0.500)` | `(0.000, −0.513)` | 51 |
| 左弧 `(0.20, 0.20)` | `(1.600, 2.400)` | `(1.600, 2.400)` | `(0.200, 0.200)` | `(0.200, 0.205)` | 51 |

试跑中轮式里程计以 `50.0 Hz` 持续发布，`/tf` 只观察到左右轮动态变换，`odom → base_link` 留给 M2 的局部 EKF。

| 断流停车事件 | 仿真时刻 | 距最后指令 |
| --- | ---: | ---: |
| 发出最后一条 `0.20 m/s` 指令 | `21.641 s` | `0 s` |
| 控制器速度目标归零 | `22.160 s` | `0.519 s` |
| 左右轮同时降至 `≤ 0.05 rad/s` | `22.180 s` | `0.539 s` |
| 双轮持续满足停稳阈值 `0.20 s` | `22.380 s` | `0.739 s` |

从最后一条指令到确认停稳，Gazebo 真值位移为 `0.101 m`，通过 `1.00 s` 和 `0.25 m` 上限。第二次启动使用全新 Gazebo 进程，在控制器激活后持续观察 `1.36 s` 仿真时间，未发送指令。真值平面位移和航向变化均为 `0`，轮速低于 `0.05 rad/s`。

## 前万向轮版本复测

2026-12-04 使用当时的 JetBot 外观和前单万向轮模型测试后差速驱动布局。两控制器均为 `active`，命令接口只出现在后轮，轮式里程计实测 `50 Hz`。静止轴心高度约 `0.100 m`，车体水平。零速、直行、原地左右转、左弧和倒车通过原稳态轮速与真值误差限值。

| 工况 | 测得结果 |
| --- | --- |
| 直行 `0.20 m/s` | 后轮各 `2.000 rad/s`，前万向轮被动滚动，平均角速度约 `4.72 rad/s` |
| 原地左右转 `±0.50 rad/s` | 两后轮反向转动，Gazebo 真值约为 `±0.500 rad/s`，前万向轮分别回转约 `+83°` 和 `−84°` |
| 倒车 `−0.14 m/s` | 后轮各 `−1.400 rad/s`，前万向轮回转约 `180°` |
| 直行断流 | 最后一条指令后 `0.515 s` 目标归零，`0.735 s` 确认双轮停稳，Gazebo 真值位移 `0.107 m` |

## 双前万向轮 CAD 车型复测

2026-12-08 使用默认 `--gui` 入口加载 [新车型 URDF](../models/双轮差速小车/urdf/双轮差速小车.urdf)。源 URDF 与网格保存在导出目录，启动脚本将接口与关节修正应用于临时 URDF。两控制器均为 `active`，四个前轮关节发布状态，两个后轮接口接受速度命令。静止轴心高度约 `0.110 m`，轮式里程计实测 `50 Hz`。

| 工况 | 测得结果 |
| --- | --- |
| 直行 `0.20 m/s` | 后轮各 `1.818 rad/s`，两个前万向轮各滚动约 `4.00 rad/s`，Gazebo 真值速度 `0.200 m/s` |
| 原地左右转 `±0.50 rad/s` | 两个后轮反向转动，轮速绝对值约 `0.836 rad/s`，Gazebo 真值约 `±0.500 rad/s` |
| 倒车 `−0.14 m/s` | 两个后轮各 `−1.273 rad/s`，两个前万向轮分别掉头约 `180°` |
| 直行断流 | `0.502 s` 后速度目标归零，`0.722 s` 后确认双后轮停稳，真值位移 `0.104 m` |

## 短跑数据包

[包元数据](m1-drive-bag/metadata.yaml) · [SQLite 数据库](m1-drive-bag/m1-drive-bag_0.db3)

这是 12 月 1 日验收采集的数据包。`ros2 bag info` 验证时长 `19.475 s`、共 `23,979` 条消息，包括 `280` 条输入速度，轮反馈、底盘目标、轮式里程计和真值各 `974` 条，另有 `/clock`、`/tf` 和 `/tf_static`。时间范围 `4.738–24.213 s` 是仿真时间。数据库 SHA-256 为 `1bbc70a4fe28e21cad321581ddf53ec6a0ecb2573fb9516be8fd5690c2a9d8c0`。
