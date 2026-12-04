# M0 基线交付记录

## 版本与生成

| 交付物 | 版本与用途 |
| --- | --- |
| [仿真参数](../config/robot_sim.yaml) | `m0-sim-v2`，提供 M1、M2 的起始布局和控制参数 |
| [真车参数模板](../config/robot_real.yaml) | `m0-real-template-v2`，空值待测，填入实测或标定值后更新 `revision` 和测量记录 |
| [生成脚本](../scripts/generate_robot_config.py) | 读取指定环境的 YAML，生成 `wheel_robot.urdf` 和 `ros2_controllers.yaml` |

生成需要 Python 3.10 和 PyYAML（Ubuntu 软件包 `python3-yaml`）。在仓库根目录运行，输出目录须为空或尚未创建。

```bash
source /opt/ros/humble/setup.bash
output_dir=$(mktemp -d)
python3 scripts/generate_robot_config.py --profile sim --output-dir "$output_dir"
check_urdf "$output_dir/wheel_robot.urdf"
```

选择 `--profile real` 可核对真车模板。空模板预期返回退出码 `2`，逐项报告缺值并且不生成文件。用 `--input` 可明确选取待核对的版本。几何轮径和轮距写入 URDF。控制器使用有效轮距、两侧平均有效半径和左右倍率，各侧实际控制半径等于平均半径乘该侧倍率。布局含车体、两轮和四个安装坐标系。M1 负责添加支撑结构、轮地参数和 `gz_ros2_control` 接口。

## 首版作业范围与路线

首版是在空白场地首次放样。现有标线可作人工对照。场地选择、最终线宽和旧线补画是否纳入首版均待确认。下表使用合成 `pitch` 坐标，单位为 m，作业速度为仿真版本 `m0-sim-v2` 的试验输入。

| 用例 | 作业几何 | 仿真速度 |
| --- | --- | --- |
| `straight-20m` | `(0, 0)` → `(20, 0)`，长 20 m | `0.20 m/s` |
| `corner-90deg` | `(0, 3)` → `(5, 3)` → `(5, 8)`，两段各 5 m，关粉后左转并重新对准 | `0.20 m/s` |
| `arc-1m` | 圆心 `(10, 5)`，半径 `1.00 m`，从 `(11, 5)` 逆时针到 `(10, 6)`，起止极角 `0` 和 `π/2` | `0.15 m/s` |

## 参数与测量记录

| 参数组 | 仿真基线 | 真车取值和阶段 |
| --- | --- | --- |
| 车体与几何轮组 | 车体 `0.55 × 0.30 × 0.16 m`、`12 kg`，中心 `(0, 0, 0.09) m`。两轮各 `0.8 kg`，轮径 `0.20 m`、轮宽 `0.06 m`、轮距 `0.40 m`。均匀长方体的主惯量为 `(0.1156, 0.3281, 0.3925) kg·m²`，每个圆柱轮按 x/y/z 轴为 `(0.00224, 0.00400, 0.00224) kg·m²` | M5 装配后量尺寸、轮距和质量，记录载荷、量具或 CAD 版本 |
| 有效轮组 | 两侧有效轮径 `0.20 m`，有效轮距 `0.40 m` | M5 先独立量测直线，再做顺逆时针 UMBmark 方形标定 |
| 左右轮编码器 | 使用仿真关节位置，单位 rad | M5 架空逐侧核对正转符号、电机转数与轮转数之比、计数倍频和实计数/轮转。若驱动器已计入倍频，换算时直接使用实计数，避免再乘一次 |
| 主副 RTK、IMU 和落粉口 | 依次为 `(-0.20, 0, 0.28)`、`(0.20, 0, 0.28)`、`(0, 0, 0.10)`、`(-0.05, 0, -0.06)` m。RPY 全零，主到副基线沿 `+x` | M2 比较候选天线相位中心及倾斜影响，M5 用实测装配值复核四处安装坐标。角度在 YAML 中使用 rad |
| 控制与反馈 | 控制和里程计均为 50 Hz，使用关节位置反馈，控制器速度超时 `0.50 s`。协方差为联调用初值 | M5 按通讯能力、实际更新间隔和重复试验确认反馈类型、频率、协方差和超时 |
| 场地与作业 | 使用上面的合成路线，控制单位 m、s、rad | M2 记录场地 ID、ENU 经纬高原点、基准版本、A/B/C、长边方向、尺寸与场内侧。M5 确认空跑速度。M6 记录工作速度、作业顺序及开断粉时延 |
| 独立停机 | M4 使用模拟停机反馈 | M5 记录操作员触发方式、停轮和落粉关闭执行路径、停机保持、人工复位及重新使能条件 |

每组真车参数在模板的 `measurement_records` 登记人员、日期、方法和原始记录位置，配置版本由顶层 `revision` 关联。场地、作业和停机证据由各阶段的试验记录保存。

## 坐标系与发布方

| 父 → 子 | 发布方 | 含义和单位 |
| --- | --- | --- |
| `map` → `odom` | 全局 EKF | `map` 与固定 ENU 对齐，`odom` 随局部里程计连续演进。平移 m，旋转 rad（TF 传四元数） |
| `odom` → `base_link` | 局部 EKF | `base_link` 位于两驱动轮轴心中点，`+x` 前、`+y` 左、`+z` 上。平移 m，旋转 rad |
| `map` → `pitch` | 场地配置节点，经 `/tf_static` | 原点为 A，A→B 为 `+x`，左侧为 `+y`，用 C 验证场内侧。平移 m，旋转 rad |
| `base_link` → `left_wheel_link` / `right_wheel_link` | `robot_state_publisher`，用关节状态和 URDF | 左轮在 `+y`，右轮在 `−y`，两关节绕各自的 `+y`，转角 rad |
| `base_link` → `rtk_primary_link` / `rtk_secondary_link` / `imu_link` / `powder_outlet_link` | `robot_state_publisher`，用 URDF 固定关节 | 安装位置为相对轮轴中点的 xyz，单位 m，姿态单位 rad |

差速控制器发布轮式里程计消息，生成配置将其 `enable_odom_tf` 置为 `false`。直行时左右轮均正转，原地左转时左负右正。正向速度单位为 m/s，绕 `+z` 的逆时针角速度为正，单位 rad/s。[ROS REP 103](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0103.rst) · [Humble EKF 坐标系](https://raw.githubusercontent.com/cra-ros-pkg/robot_localization/humble-devel/doc/state_estimation_nodes.rst)

## 联调接口基线

下列名称为单车默认命名空间下的联调约定，仿真和真车沿用同一套 ROS 类型。后续在对应里程碑用 `ros2 topic info -v`、`ros2 topic hz` 和 `ros2 action info` 记录实际结果。仿真用 `/clock`，真车用已同步时钟。含 `Header` 的测量使用对应 ROS 时钟的采样时间，消费方同时检查接收间隔。无 `Header` 的消息用最后接收时间计算新鲜度。

| 话题或动作 | 发布方 → 消费方 | ROS 类型和坐标 | 时间与仿真频率 | 失效动作 |
| --- | --- | --- | --- | --- |
| `/follow_path` | 任务层 → Nav2 控制服务器 | `nav2_msgs/action/FollowPath`，路径为 `map` | 每段提交一次，路径与位姿保留各自 `Header` | 任务执行失败或取消时撤销落粉许可，停车并记录原因 |
| `/nav/cmd_vel` | Nav2，重映射 `cmd_vel` → 任务层 | `geometry_msgs/msg/Twist`，近似 `base_link`，取 `linear.x`、`angular.z` | 接收时间，目标 20 Hz | 运动阶段超过 `0.25 s` 时关粉、发零速并屏蔽后续非零输入 |
| `/diff_drive_controller/cmd_vel_unstamped` | 任务层速度入口 → 差速控制器 | `geometry_msgs/msg/Twist`，`base_link` | 接收时间，运动时目标 20 Hz | 超过 `0.50 s` 由控制器让速度目标归零。M1 隔离仿真用同一入口发测试速度 |
| `/joint_states` | `joint_state_broadcaster` → `robot_state_publisher`、联调记录 | `sensor_msgs/msg/JointState`，关节名标识，位置 rad、速度 rad/s。控制器从状态接口取反馈 | 控制更新时刻，目标 50 Hz | 反馈丢失或错误时暂停作业，停轮并记录故障 |
| `/diff_drive_controller/odom` | 差速控制器 → 局部和全局 EKF、联调记录 | `nav_msgs/msg/Odometry`，位姿 `odom`，速度 `base_link` | 控制更新时刻，50 Hz | 停止融合过期反馈并上报，作业暂停 |
| `/imu/data` | IMU 适配器或 Gazebo → 两级 EKF、RTK 补偿 | `sensor_msgs/msg/Imu`，`imu_link`，角速度 rad/s、姿态四元数 | 采样时间，目标 50 Hz | 停止送入过期观测，RTK 姿态补偿无法保证时暂停作业 |
| `/rtk/fix` | RTK 位置适配器 → ENU 转换和健康判断 | `sensor_msgs/msg/NavSatFix`，相位中心 `rtk_primary_link`，经纬度 °、高程 m、位置协方差 m² | 采样时间，目标 10 Hz | 解状态或新鲜度不合格时停止输出有效位置，关粉停车 |
| `/rtk/position_quality` | RTK 位置适配器 → ENU 转换和任务层 | `diagnostic_msgs/msg/DiagnosticArray`，沿用 `/rtk/fix` 的 Header | 与同笔位置严格同戳，目标 10 Hz | 无匹配质量记录、浮点解、无解或质量超限皆视为位置失效 |
| `/rtk/position_enu` | ENU 转换与偏移补偿 → 全局 EKF | `geometry_msgs/msg/PoseWithCovarianceStamped`，`map` 中的 `base_link`，融合 x/y 与对应协方差 | 沿用匹配的 `/rtk/fix` 采样时间，目标 10 Hz | 缺失同一时刻的补偿姿态或原始位置质量失效时暂停位置更新 |
| `/rtk/heading_enu` | 双天线航向适配器 → 全局 EKF、RTK 补偿 | `geometry_msgs/msg/PoseWithCovarianceStamped`，`map` 中的 `base_link` 偏航四元数与 yaw 方差 rad²，仅融合 yaw | 接收机采样时间，目标 10 Hz | 基线航向失效或无有效对应质量时停止航向更新并关粉停车 |
| `/rtk/heading_quality` | 双天线航向适配器 → 航向有效性判断和任务层 | `diagnostic_msgs/msg/DiagnosticArray`，沿用 `/rtk/heading_enu` 的 Header | 与同笔航向严格同戳，目标 10 Hz | 缺质量标志、低质量或超时皆视为航向失效 |
| `/odometry/local` | 局部 EKF → Nav2 控制侧、任务层、联调记录 | `nav_msgs/msg/Odometry`，`odom` / `base_link` | 滤波输出时刻，目标 30 Hz | 暂停作业，检查轮里程计和 IMU 新鲜度 |
| `/odometry/global` | 全局 EKF → 任务层、落粉口投影、联调记录 | `nav_msgs/msg/Odometry`，`map` / `base_link` | 滤波输出时刻，目标 30 Hz | 失效或跳变时暂停作业。滤波器仍在预测时保留原始质量闭锁 |
| `/marking/powder_permit` | 任务层 → 模拟或实物落粉执行器 | `std_msgs/msg/Bool`，无坐标 | 接收时间，心跳目标 20 Hz | 默认关闭。`false`、断流超过 `0.25 s` 或独立停机时关闭 |
| `/marking/fault_status` | 任务层 → 操作界面、记录器 | `diagnostic_msgs/msg/DiagnosticArray`，无坐标。携带故障原因、活动段、闭锁状态 | 状态更新时间，变更即发并以 10 Hz 心跳 | 状态不可用时显示失联并禁止恢复使能 |

RTK 位置质量 `DiagnosticStatus.name` 约定为 `rtk_position`，`values[fix_state]` 为 `fixed`、`float` 或 `invalid`，同时核对 `position_covariance_type` 与协方差。航向质量名为 `rtk_heading`，`values[heading_state]` 为 `valid` 或 `invalid`，同时核对接收机航向质量和偏航方差。`level=OK` 只用于通过本路质量门限的观测。实际接收机字段、质量门限和参考点待 M2、M5 用候选设备登记。若接收机给出从真北顺时针的方位角，先计算 `π/2 − 方位角`，再减去已知基线方向相对车头的角度并归一化。位置偏移补偿由 ENU 转换节点应用一次。[Humble NavSatFix](https://raw.githubusercontent.com/ros2/common_interfaces/humble/sensor_msgs/msg/NavSatFix.msg) · [FollowPath 定义](https://raw.githubusercontent.com/ros-navigation/navigation2/humble/nav2_msgs/action/FollowPath.action) · [Humble 差速控制器](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)

## 仿真指标与真车确认清单

下表仿真值作为 `m0-sim-v2` 的首轮试验条件。修改时更新记录版本，保留修改前后用例并复测。真车实测和验收值均待相应阶段确认。

| 项目 | 仿真试验值 | 真车确认阶段、方法和责任人 |
| --- | --- | --- |
| 场地选择、基准复测和旧线补画 | 合成场地，平面已知点复测误差 `≤ 0.010 m`，旧线只作对照 | M2 在独立 A/B/C 参考点量测并确认复测阈值。场地选择和旧线范围由项目负责人确认 |
| 虚拟线宽、覆盖率和最大连续缺口 | 名义宽度 `0.10 m`（几何显示值）。目标覆盖率 `≥ 99%`，连续缺口 `≤ 0.05 m` | M6 用独立基准量粉线双边、累计有效长度和最长断口，由现场验收负责人确认线宽范围、覆盖率和缺口限值 |
| 拐角缺口、重叠和越界 | 沿适用段测量缺口和重叠，各 `≤ 0.05 m`，转向时关闭落粉 | M6 用地面基准、尺量和照片确认，由现场验收负责人确认限值与堆粉判据 |
| 横向及端点 | 直线横向绝对误差 P95 `≤ 0.030 m`，圆弧 `≤ 0.050 m`，起点和终点沿线绝对误差各 `≤ 0.050 m` | M6 用独立参考线和逐轮统计，项目负责人和现场验收负责人共同确认。仿真采用 M6 讨论值 |
| 传感器和链路超时 | 轮里程计、轮反馈和 IMU `0.20 s`。RTK 位置、航向独立 `0.35 s`。两级 EKF 输出 `0.25 s`。Nav2 输入 `0.25 s`、底盘看门狗 `0.50 s`、落粉许可 `0.25 s` | M2/M4 做过期消息和单路断流。M5 硬件联调负责人按健康样本的采样与接收间隔和故障复测确认 |
| 定位跳变 | 与同一时段局部运动比较，位置残差 `> 0.10 m` 或最短航向角残差 `> 10°`，50 Hz 检查 | M4 注入低于和超过门限的变化。M5 定位负责人按正常残差和漏检、误停结果确认 |
| 停车耗时和距离 | 在车速 `≤ 0.20 m/s` 时，从故障注入到确认停稳 `≤ 1.00 s`，沿轨迹 `≤ 0.25 m`。停稳定义为两轮 `≤ 0.05 rad/s` 并持续 `0.20 s` | M4 从真值与轮速验证。M5 硬件联调负责人先架空验证停机，再在隔离试验区独立量时间、距离和关粉时刻 |
| 恢复稳定时间 | 全部输入有效且无新跳变连续 `≥ 2.00 s`，还需操作员确认与关粉对准 | M4 注入并发故障和重复失效。M5 定位和硬件联调负责人复测并确认 |

## 误差预算及候选 RTK 待测项

分配值单位为 mm，端点指沿起止切向的绝对误差，对每个端点分别预算。各行按同一采样点的绝对误差上界相加，作为设计分配。实测仍分别汇报 P95、最大值和样本数。数值是试验前分配，定型由 M2 与真实粉线试验结果确认。

| 误差项 | 直线横向 | 圆弧径向 | 沿线端点 | 验证 |
| --- | ---: | ---: | ---: | --- |
| 场地放样 | 5 | 7 | 6 | A/B/C 固定基准复测，另测远端和侧点 |
| RTK 位置 | 7 | 10 | 8 | 独立参考点静置、已知朝向和重启复测 |
| 天线偏移、航向与倾斜 | 4 | 7 | 6 | 固定轴心，分别比较仅偏航与同步横滚、俯仰补偿 |
| 落粉口几何偏移 | 3 | 6 | 4 | 测相对轴心的偏移，比较左右转弯和直线的投影残差 |
| 底盘跟踪与进度判断 | 11 | 20 | 9 | 以落粉口轨迹对照独立路线和进度，分别记录位置与时刻 |
| 开断粉时延 | 0 | 0 | 17 | 仿真先查端点时序，M6 用固定低速与对时录像分别量启停。转向关粉，转角异常另测 |
| 合计 | 30 | 50 | 50 | 作为首轮仿真横向和端点目标 |

以仿真的 `0.28 m` 天线高度作为示例，只考虑垂直偏移时，`5°` 倾斜带来的水平位移约为 `0.28 × sin(5°) = 24 mm`，大于表中的安装误差分配。M2 用实测倾角、完整偏移向量和同步姿态比较候选安装位。端点时延分配 `17 mm` 在 `0.20 m/s` 下相当于约 `85 ms` 的补偿残差，用于设计和复测启停时序。

| 候选 RTK 待测项 | 方法与需保留的记录 |
| --- | --- |
| 设备和差分基准 | 用临时支架记录设备型号、固件、差分源、基准版本、主副端口及候选基线长度和方向 |
| 独立位置与朝向 | 用独立于候选设备建立的参考点及已知方向，静置记录位置固定率和航向有效率。分开统计误差、采样数、质量和协方差字段 |
| 重启和重新固定 | 在同一套参考点和朝向下重启，记录重启后偏移、重新固定耗时及航向恢复时间 |
| 候选位置与倾斜 | 台架固定轮轴中点，比较水平、已知横滚/俯仰、不同朝向和至少两处候选安装位。用实测倾角范围核对仅偏航及全姿态补偿的残差 |

候选 RTK 项目状态为待测。定位负责人在 M2 登记观测日期、原始数据位置和预算核对结论，底盘安装定型前完成复测。

## M0 验收记录

2026-12-01，按 M0 方案重新编写两份参数文件和生成脚本，并对 `m0-sim-v2` 和 `m0-real-template-v2` 重新验收。环境为 Python 3.10.12、PyYAML 5.4.1 和 ROS 2 Humble。生成文件和合成验证输入使用临时目录。

| 核对项 | 结果 |
| --- | --- |
| 同样输入生成两次，分别写入新目录和已有空目录 | URDF 与控制器 YAML 均逐字节一致。非空目录拒绝覆盖 |
| 模型与参数可解析 | `check_urdf` 通过，根链接 `base_link` 有两个轮子和四个安装子链接。Humble 的 ROS `--params-file` 解析通过 |
| 差速换算 | 生成参数为 `0.10 m` 半径、`0.40 m` 轮距。用生成参数离线核对前进、原地左转、原地右转和左弧，理论轮速分别为 `(2, 2)`、`(−1, 1)`、`(1, −1)`、`(1.6, 2.4) rad/s` |
| 真车缺值与配置隔离 | 空模板返回 `2`，列出 35 项必填缺值，未生成目录。将仿真输入指定为真车时也拒绝输出。非法编码器方向、零水平 RTK 基线和超过控制更新频率的里程计频率均被拒绝 |
| 几何与有效参数独立 | 临时合成参数保留 `0.20 m` 几何轮径，验证 `0.18/0.22 m` 有效轮径、`0.42 m` 有效轮距与速度反馈的换算和选择 |

以上为 M0 的静态生成和接口验收。Gazebo 中的控制器激活与运动验证交给 M1。候选 RTK 和实物测量采用上面的待测清单。
