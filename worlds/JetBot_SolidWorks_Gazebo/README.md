# JetBot 65 mm 双轮差速仿真

底盘、相机支架和万向轮座来自桌面 `jetbot/assets/jetbot_65mm.step`，由 SolidWorks 2024 导出为一份毫米制 STL。仿真里的左右驱动轮和被动支撑球采用简化几何。驱动轮直径为 65 mm，轮宽 26 mm、轮距 120 mm 和惯量采用仿真取值。

## 在 Gazebo Sim Harmonic 中启动

在 Ubuntu 22.04 的终端中进入当前目录。已安装 Gazebo Sim Harmonic 后运行以下命令。

```bash
export GZ_SIM_RESOURCE_PATH="$PWD/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
gz sdf --check worlds/jetbot_demo.sdf
gz sim -r worlds/jetbot_demo.sdf
```

保持仿真运行，在另一个终端逐条发送前进、原地左转和停止指令。最后一条将速度归零。

```bash
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.12}'
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'angular: {z: 0.8}'
gz topic -t /cmd_vel -m gz.msgs.Twist -p 'linear: {x: 0.0}, angular: {z: 0.0}'
```

## 接入 ROS 2 Humble

安装 Harmonic 对应的 `ros-humble-ros-gzharmonic` 桥接套件后，在当前目录新开终端。

```bash
source /opt/ros/humble/setup.bash
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:="$PWD/bridge.yaml"
```

在另一个已加载 ROS 2 环境的终端运行 `ros2 run teleop_twist_keyboard teleop_twist_keyboard` 进行键盘控制。速度命令用 `/cmd_vel`，里程计可用 `ros2 topic echo /odom` 查看。仿真时间通过 `/clock` 提供。

## 模型文件

- `models/jetbot_65mm/model.sdf` 定义底盘、碰撞体、左右驱动轮、被动支撑球和差速控制。
- `models/jetbot_65mm/meshes/jetbot_fixed_solidworks_mm.stl` 是 SolidWorks 导出的固定件网格。SDF 将它缩放到米制，并把 Gazebo 模型的 X 轴对准车头、Y 轴对准左轮、Z 轴朝上。
- `worlds/jetbot_demo.sdf` 是含地面和光源的试车场景。

已检查 SolidWorks 导出结果、网格比例和轮轴坐标、SDF 文件引用及三点接地几何。Gazebo 动态试车和 ROS 2 桥接需在 Ubuntu 环境中运行。

[JetBot 上游项目](https://github.com/NVIDIA-AI-IOT/jetbot) · [Gazebo 差速控制](https://gazebosim.org/docs/harmonic/moving_robot/) · [Humble 与 Harmonic 配套安装](https://gazebosim.org/docs/harmonic/ros_installation/#gazebo-harmonic-with-ros-2-humble)
