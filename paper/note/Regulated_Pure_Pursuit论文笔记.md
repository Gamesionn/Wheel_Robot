# Regulated Pure Pursuit 论文笔记

Steve Macenski、Shrijit Singh、Francisco Martín、Jonatan Ginés，*Regulated Pure Pursuit for Robot Path Tracking*，Autonomous Robots，2023。[英文原版](../originals/05_Regulated_Pure_Pursuit_2023.pdf) · [中英双语版](../translation/05_Regulated_Pure_Pursuit_2023.zh.dual.pdf) · [arXiv](https://arxiv.org/abs/2305.20026)

## 核心贡献

Regulated Pure Pursuit（RPP）在自适应纯追踪（APP）的基础上，加入**急弯减速、近障减速和沿当前指令圆弧的碰撞检查**。它在 Nav2 中担任路径跟踪控制器，输入是规划器给出的路径，输出是底盘要执行的线速度和角速度。

## 从前视点到速度指令

1. **选择前视点。** 控制器沿路径向前选一个目标点。APP 的前视距离随当前速度变化，速度高时看得远，速度低时看得近。Nav2 实现允许设置前视距离的上下限。
2. **计算跟踪曲率。** 将前视点变换到车体坐标系，记为 $(x,y)$，其中 $x$ 向前、$y$ 向左。连接车辆当前位置和前视点的切向圆弧曲率为：

   $$
   \kappa=\frac{2y}{x^2+y^2}
   $$

3. **调整线速度。** 当跟踪圆弧半径进入设定阈值时，半径越小，速度限制越低。机器人靠近局部代价地图上的障碍物时，也降低线速度。Nav2 Jazzy 先取这两项给出的较低值，再应用最低跟踪速度和终点减速等约束。用调节后的线速度 $v$ 计算 $\omega=v\kappa$，线速度下降时角速度按同样比例下降，保留目标曲率。
4. **检查指令是否会引发碰撞。** 将 $(v,\omega)$ 向前投影，在短时间内沿预测圆弧检查机器人轮廓是否与局部代价地图中的障碍相交。发现碰撞风险时拒绝该跟踪指令，上层 Nav2 流程可以按配置重试、恢复或重规划。

[原文第 2–4 节](https://arxiv.org/pdf/2305.20026#page=3) · [Nav2 Jazzy 速度约束源码](https://github.com/ros-navigation/navigation2/blob/jazzy/nav2_regulated_pure_pursuit_controller/src/regulated_pure_pursuit_controller.cpp#L420-L440)

## 实验结果

作者用 TurtleBot 3 做了急弯仿真，用 TIAGo 做了盲弯、窄走廊和综合路线三组真车实验。四组实验都关闭重规划，以便比较各控制器跟踪既定路径的表现。

| 场景与指标 | 普通纯追踪 PP | 自适应纯追踪 APP | RPP |
|---|---:|---:|---:|
| 急弯仿真，平均路径误差 | 19 cm | 10 cm | **3 cm** |
| 真车盲弯，停车与障碍物的平均间距 | 15 cm | 16 cm | **24 cm** |
| 真车窄走廊，平均路径误差 | 10.0 cm | 5.9 cm | **5.2 cm** |
| 真车综合路线，平均路径误差 | 6.2 cm | 4.9 cm | **4.3 cm** |
| 真车综合路线，平均用时 | 85.6 s | 94.3 s | 88.6 s |

盲弯实验三种算法使用相同的碰撞检查，各做 10 次，均未碰撞。RPP 相比 APP 平均多留出 8 cm 的停车间距，体现了入弯减速的作用。综合路线中，RPP 的平均用时介于另外两种方法之间。以上结果来自论文的路径、速度和传感器配置。[原文第 5 节，图 3–7、表 1–3](https://arxiv.org/pdf/2305.20026#page=6)

## 双轮差速车调试笔记

| 现象 | 检查内容 |
|---|---|
| 直角弯切角 | 看前视点是否过早越过弯角、线速度是否在入弯前下降。核对前视距离和曲率减速阈值。 |
| 贴墙过门时速度偏高 | 看局部代价地图中的机器人轮廓与障碍膨胀，确认近障减速已启用，且减速距离与膨胀半径配合。 |
| 盲弯发现障碍后停车余量小 | 对照实际速度、传感器可见范围和碰撞检查的时间范围，检查入弯速度及障碍物进入代价地图的时机。 |

用同一条包含直角弯和窄门的路线重复测试，记录路径偏差、入弯速度、通行时间和停车间距。RPP 需要一条底盘可执行的路径，控制效果也依赖位姿估计和局部代价地图的质量。[Nav2 Jazzy RPP 参数文档](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/)

## 相关笔记

- [The Marathon 2 与 Nav2 导航架构](The_Marathon_2_Nav2论文笔记.md)
- [SLAM Toolbox 建图与定位](SLAM_Toolbox论文笔记.md)
- [UMBmark 双轮差速里程计标定](UMBmark双轮差速里程计标定笔记.md)
