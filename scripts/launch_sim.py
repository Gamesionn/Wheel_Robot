#!/usr/bin/env python3
"""Start the Wheel Robot M1 on the local Gazebo Fortress flat world."""

import argparse
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as xml
from xml.etree.ElementTree import SubElement as sub

from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription, LaunchService
from launch.actions import EmitEvent, ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch_ros.actions import Node
import yaml
from generate_robot_config import CONFIG, add_frames, controllers, coordinates, load_config


ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "models" / "双轮差速小车"
CAD_URDF = CAD_DIR / "urdf/双轮差速小车.urdf"
ROBOT_NAME = "wheel_robot"
WORLD_NAME = "m1_flat"
REAR_WHEEL_RADIUS = 0.110
DRIVE_JOINTS = ("left_wheel_joint", "right_wheel_joint")
CASTER_JOINTS = ("FL_Yaw_Joint", "FL_Wheel_Joint", "FR_Yaw_Joint", "FR_Wheel_Joint")


def wheel_contact(robot, link, radius, width, friction, yaw=0):
    # 圆柱接地，避免胎面网格干扰轮速与转向。
    collision = robot.find(f"link[@name='{link}']/collision")
    collision.find("origin").set("rpy", coordinates((-math.pi / 2, 0, yaw)))
    geometry = collision.find("geometry")
    geometry.clear()
    sub(geometry, "cylinder", radius=str(radius), length=str(width))
    surface = sub(robot, "gazebo", reference=link)
    sub(surface, "mu1").text = friction
    sub(surface, "mu2").text = friction


def simulation_description(config, parameter_file):
    robot = xml.parse(CAD_URDF).getroot()
    robot.set("name", ROBOT_NAME)
    # Gazebo 通过绝对路径加载导出的 ROS 1 网格。
    for mesh in robot.findall(".//mesh"):
        relative_path = mesh.attrib["filename"].removeprefix(f"package://{CAD_DIR.name}/")
        mesh.set("filename", str((CAD_DIR / relative_path).resolve(strict=True)))

    # 保留后轴中点为原点，统一底盘和后轮命名。
    links = {link.get("name"): link for link in robot.findall("link")}
    joints = {j.get("name"): j for j in robot.findall("joint")}
    links["Base_Link"].set("name", "base_link")
    for parent in robot.findall("joint/parent[@link='Base_Link']"):
        parent.set("link", "base_link")

    def xyz(node):
        return tuple(map(float, node.get("xyz").split()))

    rear_offsets = []
    for source, side in (("RL_Wheel", "left"), ("RR_Wheel", "right")):
        drive_joint = joints[f"{source}_Joint"]
        rear_offsets.append(xyz(drive_joint.find("origin"))[1])
        drive_joint.set("name", f"{side}_wheel_joint")
        # 两侧转轴统一沿 +Y，正轮速表示向前。
        drive_joint.find("axis").set("xyz", "0 1 0")
        link = f"{side}_wheel_link"
        links[source].set("name", link)
        drive_joint.find("child").set("link", link)
        wheel_contact(robot, link, REAR_WHEEL_RADIUS, 0.010, "1.2")

    # 右前万向轮误用了左侧铰点，叉架网格需平移两个半轮距。
    caster_x, caster_y, caster_z = xyz(joints["FL_Yaw_Joint"].find("origin"))
    swivel = joints["FR_Yaw_Joint"].find("origin")
    swivel.set("xyz", coordinates((caster_x, -caster_y, caster_z)))
    swivel.set("rpy", coordinates((0, 0, -math.pi / 2)))
    for origin in links["FR_Yaw"].findall("*/origin"):
        x, y, z = xyz(origin)
        origin.set("xyz", coordinates((x - 2 * caster_y, y, z)))

    rolling = joints["FR_Wheel_Joint"]
    axis_x, axis_y, _ = xyz(rolling.find("axis"))
    yaw = math.atan2(-axis_x, -axis_y)
    drop_x, _, drop_z = xyz(joints["FL_Wheel_Joint"].find("origin"))
    # 右前轮保持原网格和惯量，补偿导出轴向使实际滚动轴与左前轮平行。
    rolling.find("origin").set("xyz", coordinates((0, drop_x, drop_z)))
    rolling.find("origin").set("rpy", coordinates((0, 0, math.pi / 2 + yaw)))
    wheel_contact(robot, "FL_Wheel", 0.050, 0.029, "0.25")
    wheel_contact(robot, "FR_Wheel", 0.050, 0.029, "0.25", yaw=-yaw)
    for name in CASTER_JOINTS:
        damping = "0.002" if name.endswith("Yaw_Joint") else "0.0002"
        sub(joints[name], "dynamics", damping=damping)

    add_frames(robot, config)
    hardware = sub(robot, "ros2_control", name="GazeboSimSystem", type="system")
    sub(sub(hardware, "hardware"), "plugin").text = "gz_ros2_control/GazeboSimSystem"
    for name in DRIVE_JOINTS + CASTER_JOINTS:
        interface = sub(hardware, "joint", name=name)
        if name in DRIVE_JOINTS:
            sub(interface, "command_interface", name="velocity")
        sub(interface, "state_interface", name="position")
        sub(interface, "state_interface", name="velocity")

    gazebo = sub(robot, "gazebo")

    def plugin(filename, name, **settings):
        element = sub(gazebo, "plugin", filename=filename, name=name)
        for key, value in settings.items():
            sub(element, key).text = str(value)

    plugin("gz_ros2_control-system", "gz_ros2_control::GazeboSimROS2ControlPlugin",
           robot_param="robot_description", robot_param_node="robot_state_publisher", parameters=parameter_file)
    # 世界坐标位姿作为真值，与轮式里程计对照。
    plugin("ignition-gazebo-odometry-publisher-system", "ignition::gazebo::systems::OdometryPublisher",
           odom_frame="world", robot_base_frame="base_link", dimensions=3, odom_publish_frequency=50)
    xml.indent(robot)
    return xml.tostring(robot, encoding="unicode"), abs(rear_offsets[0] - rear_offsets[1])


def launch_description(urdf_file, parameter_file, spawn_height, failures, *, gui=False):
    truth_topic = f"/model/{ROBOT_NAME}/odometry"
    # Fortress 从这个变量查找 ROS 安装目录中的 gz_ros2_control 系统插件。
    plugin_variable = "IGN_GAZEBO_SYSTEM_PLUGIN_PATH"
    ros_plugins = Path(get_package_prefix("gz_ros2_control")) / "lib"
    plugin_paths = os.pathsep.join(filter(None, (str(ros_plugins), os.environ.get(plugin_variable))))
    mode = [] if gui else ["-s"]
    server = ExecuteProcess(cmd=["ign", "gazebo", *mode, "-r", "-v", "2", str(ROOT / "worlds/m1_flat.sdf")],
                            additional_env={plugin_variable: plugin_paths}, output="screen")
    publisher = Node(package="robot_state_publisher", executable="robot_state_publisher", output="screen",
                     parameters=[{"robot_description": urdf_file.read_text(), "use_sim_time": True}])
    # 单向桥接仿真时钟与真值。
    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
                  arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
                             f"{truth_topic}@nav_msgs/msg/Odometry[gz.msgs.Odometry"],
                  remappings=[(truth_topic, "/ground_truth/odom")], parameters=[{"use_sim_time": True}])

    spawn = Node(package="ros_gz_sim", executable="create", output="screen",
                 arguments=["-world", WORLD_NAME, "-name", ROBOT_NAME, "-file", str(urdf_file), "-z", str(spawn_height)])
    broadcast, drive = [
        Node(package="controller_manager", executable="spawner", output="screen",
             arguments=[name, "--param-file", str(parameter_file), "--controller-manager-timeout", "20"])
        for name in ("joint_state_broadcaster", "diff_drive_controller")
    ]

    # 创建模型后依次激活两个控制器。常驻进程退出或启动失败时联动关闭。
    next_steps = {spawn: [broadcast], broadcast: [drive], drive: []}

    def on_exit(event, context):
        if context.is_shutdown or event.action not in (server, publisher, bridge, *next_steps):
            return []
        if event.returncode == 0 and event.action in next_steps:
            return next_steps[event.action]
        failures.append(event.process_name)
        return [EmitEvent(event=Shutdown(reason=f"{event.process_name} exited ({event.returncode})"))]

    monitor = RegisterEventHandler(OnProcessExit(on_exit=on_exit))
    return LaunchDescription([monitor, server, publisher, bridge, spawn])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui", action="store_true", help="Open the Gazebo 3D window.")
    args = parser.parse_args()

    config = load_config("sim", CONFIG / "robot_sim.yaml")
    overrides = yaml.safe_load((CONFIG / "m1_controllers.yaml").read_text())
    # 各进程共享临时文件，仿真退出后自动清理。
    with TemporaryDirectory(prefix="wheel-robot-m1-") as temporary:
        directory = Path(temporary)
        param_file = directory / "ros2_controllers.yaml"
        urdf, track = simulation_description(config, param_file)
        overrides.update(wheel_separation=track, wheel_radius=REAR_WHEEL_RADIUS,
                         left_wheel_radius_multiplier=1.0, right_wheel_radius_multiplier=1.0)
        param_file.write_text(controllers(config, **overrides))
        urdf_file = directory / "wheel_robot.urdf"
        urdf_file.write_text(urdf)
        failures = []
        service = LaunchService()
        service.include_launch_description(
            launch_description(urdf_file, param_file, REAR_WHEEL_RADIUS + 0.002, failures, gui=args.gui)
        )
        return service.run() or bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
