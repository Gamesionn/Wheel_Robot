# Wheel_Robot 项目基本信息

Wheel_Robot 是一个双轮差速足球场划线机器人项目，采用落粉方式绘制球场标线。项目重点是底盘控制、室外定位和路径跟踪。

- **定位传感器**　双天线 RTK、IMU 和左右轮编码器。
- **软件平台**　Ubuntu 22.04、ROS 2 Humble，仿真采用 Gazebo Fortress。
- **控制框架**　底盘采用 `ros2_control` 的 `diff_drive_controller`，首版路径跟踪采用 Nav2 的 Regulated Pure Pursuit（RPP）。
- **当前阶段**　底盘仍在设计，实物尺寸与传感器安装位置待测量。项目按先仿真、再做实物的顺序推进。
- **实施入口**　[里程碑实施方案](../../implementation/README.md)汇总各阶段的步骤、验收条件和交付记录。

## 协作约定

- 每次回答用户问题时，称呼用户为帅哥。
- 仿真开发、硬件接入和实物测试在用户明确指示后开始。
