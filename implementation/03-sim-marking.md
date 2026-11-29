# M3 路径与划线仿真

用 Nav2 RPP 跟踪作业线，先用虚拟落粉验证整条作业链。前置条件为 [M2](02-localization-pitch.md) 的 TF、场地配置和落粉口投影可用。

## 实施步骤

1. **定义任务数据。** 在 `pitch` 中记录场地和基准版本、作业顺序、线段端点、圆弧圆心和半径、起止角、旋转方向、作业速度及段是否允许落粉。20 m 直线、90° 两段作业线、半径约 1 m 圆弧和整圆分别保存为独立用例。整圆用带方向的完整转角表示一圈。生成前校验长度、半径、方向、段编号和场地范围，画出路线供目视核对。
2. **生成 Nav2 路径。** 按沿线距离离散，保留精确的起止点，姿态取路径切向。先按约 0.05 m 间距做仿真，再按跟踪和计算效果调整。圆弧按弧长采样，角点拆成两个作业段。通过固定的 `map → pitch` 变换把作业线转换到 Nav2 使用的地图坐标，生成 `nav_msgs/Path`。同时保留原始几何，用它计算误差和作业进度。
3. **接通控制。** 启动 Nav2 控制器和局部代价地图，配置车体外形、里程计输入和可用的 TF。向 `FollowPath` 提交路径、RPP 的 `controller_id` 和适用于作业段的 `goal_checker_id`。把 Nav2 车速输出经过任务层的速度许可入口送进差速控制器。Humble 的 Nav2 控制器输出 `Twist`，首版可用 `use_stamped_vel: false` 接到差速控制器的 `~/cmd_vel_unstamped`，联调时以 `ros2 topic info -v` 核对实际话题类型。上游 `Twist` 无源时间戳，超时按最后接收时刻判断。开启收发记录，验证控制器有输入而且左右轮反馈方向正常。[Humble FollowPath 定义](https://raw.githubusercontent.com/ros-navigation/navigation2/humble/nav2_msgs/action/FollowPath.action) · [Humble 控制器源码](https://raw.githubusercontent.com/ros-navigation/navigation2/humble/nav2_controller/src/controller_server.cpp) · [差速控制器文档](https://control.ros.org/humble/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)
4. **实现作业状态。** 执行待命、转场、对准、划线、段完成、故障暂停等状态。转场、对准、转向及暂停时撤销开粉许可。进入划线前确认定位健康、落粉口接近作业起点且车头与路径方向匹配。按落粉口在当前段的沿线进度控制虚拟开关粉，沿活动圆弧连续计算进度，处理角度绕回。记录许可的发出和实际模拟出粉状态。实物启停延迟由 M6 测量。
5. **跑通三种线型。** 直线验证沿线方向和端点；90° 拐角先做第一段，关粉后转向和对准，再做第二段；圆弧验证向内外偏差、切向姿态和结束角。若场地允许，作业线前后可配置对准或减速余量。车身跟踪终点容差由专用目标检查器设置。Humble 的默认 0.25 m 位置容差在这里仅作参考，应按 5 cm 粉线端点讨论值分配误差预算，并验证提前结束和低速无法到点两类用例。[Humble SimpleGoalChecker 源码](https://raw.githubusercontent.com/ros-navigation/navigation2/humble/nav2_controller/plugins/simple_goal_checker.cpp)
6. **实现整圆的到点判定。** 整圆使用专用 `GoalChecker`。只有当前任务段的进度有效且达到整圈弧长容差，才检查终点位置和朝向。进度从对准的起点开始，将落粉口投影在圆上的角度展开为连续有向弧长。以指定方向为正，按净角度变化计算进度，轻微回摆计入反向量，异常跳变或过期数据暂不用于判定。新段清除旧进度，故障续画按已确认的剩余弧段重新初始化。测试起终点位姿相同、接缝附近静置、顺逆向过角度边界，以及圆周中途暂停。用 Gazebo 真值验证实际行程，检查 RPP 在首尾重合处未跳到末端。若改用多个弧段衔接，需重新验证连续速度、关开粉时机和接缝。[Humble SimpleGoalChecker 源码](https://raw.githubusercontent.com/ros-navigation/navigation2/humble/nav2_controller/plugins/simple_goal_checker.cpp)
7. **形成理想仿真基线。** 每轮记录规划路径、Gazebo 真值、估计位姿、两种落粉口轨迹、控制指令和开关粉事件。直线以到几何线的带符号垂距度量横向误差，圆弧用到圆心的距离减半径。端点用实际开关粉位置沿起止切向的投影误差，圆弧只统计已作业区间。先用 [M6](06-powder-acceptance.md) 的直线、圆弧和端点误差讨论值对照理想仿真，保存 P95、最大值和样本数。整圆额外保存累计弧长、到点时间和起终点接缝结果。若直线和弯道难以共用一组参数，先用同一路线对比 RPP 参数和速度，再考虑调整跟踪方法。

## 验收与交付

- [ ] 四条测试路线可由任务文件重建，段号、方向、切向姿态和坐标可视化核对通过。
- [ ] Nav2 可逐段执行，虚拟落粉只发生在作业区间。直角转向关粉。圆弧行程连续，段结束后关粉。
- [ ] 有仿真真值和估计轨迹对照，三类路线达到本阶段选定的跟踪及端点目标。超出目标时先检查坐标、生成路径、目标容差和落粉口偏移，再调整 RPP 并重跑。
- [ ] 整圆在起点保持未完成，顺逆向均实际走完一圈才允许到点。接缝抖动、途中暂停、恢复和新任务启动均有回归记录。
- [ ] 交付任务样例、路线生成配置、Nav2 配置、状态日志和基准轨迹，供 M4 故障注入、M6 现场对照及 M7 整圆复测。
