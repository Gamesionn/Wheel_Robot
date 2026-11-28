# SLAM Toolbox 论文笔记

Steve Macenski、Ivona Jambrecic，*SLAM Toolbox: SLAM for the Dynamic World*，Journal of Open Source Software，6(61)，2783，2021。[英文原版](../originals/04_SLAM_Toolbox_2021.pdf) · [中英双语版](../translation/04_SLAM_Toolbox_2021.zh.dual.pdf) · [DOI](https://doi.org/10.21105/joss.02783)

## 核心贡献

SLAM Toolbox 是基于 Open Karto 的二维激光 SLAM 软件包。它可以把**完整的位姿图及关联的激光扫描数据保存下来**。下一次启动时可以加载原先的建图会话，继续扩展或修正地图。重访旧区域时，新旧扫描能形成跨会话的回环约束。论文还介绍了手动调整位姿图和合并多个已序列化地图的工具。

## 位姿图怎样修正地图

1. **轮里程计提供初值。** 根据上一时刻到当前时刻的运动估计，为激光扫描匹配提供初始位姿。
2. **扫描匹配生成约束。** 系统将选中的扫描及其位姿作为节点，根据扫描间的相对位置和朝向建立约束边。
3. **重访旧位置时尝试闭环。** 当前扫描与旧扫描可靠匹配后，两者之间增加一条回环约束。它把已经走过很长一段路的两个时刻联系起来。
4. **优化位姿并更新栅格。** 后端利用 Ceres 优化受约束的位姿，将累计偏差分摊到轨迹上。随后使用更新后的位姿生成占据栅格。例如，绕楼一圈回到起点时，如果两段原本错开的墙发生了正确回环，优化后它们就可能重新对齐。

图 2 展示手动调整位姿图时如何将单个节点的扫描和地图对齐。图 3 展示如何用两个建图会话完成同一栋办公楼的地图。[论文第 4–5 页](https://joss.theoj.org/papers/10.21105/joss.02783.pdf#page=4)

## 三种运行模式

| 模式 | 如何处理扫描 | 适用场景 |
|---|---|---|
| 同步建图 | 将待处理扫描排队，计算跟不上输入时可能积压 | 离线处理，或希望保留更多有效扫描 |
| 异步建图 | 按更新条件处理新扫描，计算繁忙时可能跳过中间帧 | 真车在线建图，优先保证位姿更新及时 |
| 纯定位 | 加载已有位姿图，用滚动缓冲区内的新扫描与历史观测匹配，过期观测从优化问题中移除 | 地图已建好，需要在其中定位。临时观测不会持久写入原图 |

同步和异步模式都可以加载原先的建图会话继续工作。作者报告了约 **24,000 m²** 的实时建图案例，以及 Open Karto **测量匹配部分约 10 倍**的提速。这两个数字分别对应案例规模和特定处理环节。[论文第 1 页](https://joss.theoj.org/papers/10.21105/joss.02783.pdf#page=1) · [论文第 4–5 页](https://joss.theoj.org/papers/10.21105/joss.02783.pdf#page=4)

## 接入双轮差速车

底盘提供 `odom → base_link`，并配置底盘到激光雷达的静态 TF。雷达发布 `/scan`。建图时，SLAM Toolbox 消费激光数据与里程计 TF，发布 `map → odom` 和占据栅格。UMBmark 校准主要改善扫描匹配的运动初值，激光匹配与回环负责在地图尺度上纠正累计漂移。[SLAM Toolbox 官方接口](https://github.com/SteveMacenski/slam_toolbox#api)

建图完成后，按用途保存两种文件：

| 保存内容 | 典型用途 |
|---|---|
| 占据栅格地图（地图图像和 YAML） | 用 Nav2 地图服务器加载，供规划和 AMCL 定位 |
| 序列化位姿图及关联扫描数据 | 用 SLAM Toolbox 继续建图、编辑位姿图，或加载到纯定位模式 |

第三篇《The Marathon 2》的校园实验采用了先用 SLAM Toolbox 建图、再用 AMCL 定位的流程。若想验证跨会话建图，可以先建一段走廊并保存位姿图，重启后从有重叠观测的位置继续建图，再绕回旧区域观察墙面与门框是否对齐。[地图保存接口](https://github.com/SteveMacenski/slam_toolbox#exposed-services) · [《The Marathon 2》第 IV-E 节](https://arxiv.org/pdf/2003.00368#page=5)

## 相关笔记

- [UMBmark 双轮差速里程计标定](UMBmark双轮差速里程计标定笔记.md)
- [The Marathon 2 与 Nav2 导航架构](The_Marathon_2_Nav2论文笔记.md)
