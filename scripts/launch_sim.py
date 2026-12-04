#!/usr/bin/env python3
"""Start the Wheel Robot M1 on the local Gazebo Fortress flat world."""

import argparse
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as xml

from ament_index_python.packages import get_package_prefix
from launch import LaunchDescription, LaunchService
from launch.actions import EmitEvent, ExecuteProcess, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch_ros.actions import Node
import yaml
from generate_robot_config import SIDES, controllers, coordinates, layout, shaped_link, validate


ROOT = Path(__file__).resolve().parents[1]
JETBOT_MESH = (ROOT / "worlds/JetBot_SolidWorks_Gazebo/models/jetbot_65mm/meshes"
               / "jetbot_fixed_solidworks_mm.stl")
ROBOT_NAME = "wheel_robot"
WORLD_NAME = "m1_flat"
CASTER_JOINTS = ("front_caster_swivel_joint", "front_caster_roll_joint")


def add_front_caster(robot, track_scale, wheel_radius):
    # 回转轴装在车头球轮座，滚轮轴向后偏移，使被动轮能随着行驶方向转正。
    radius = 0.0127 * track_scale
    pivot_x = 0.08184 * track_scale
    wheel_drop = 0.035
    pivot_z = -wheel_radius + radius + wheel_drop
    wheel_trail = 0.020
    fork = "front_caster_fork_link"
    wheel = "front_caster_wheel_link"
    shaped_link(robot, fork, "box", {"size": "0.050 0.045 0.035"}, 0.08,
                (0.0000217, 0.0000248, 0.0000302), center=(-0.01, 0, -0.014))
    width, mass = 0.020, 0.10
    transverse = mass * (3 * radius**2 + width**2) / 12
    shaped_link(robot, wheel, "cylinder", {"radius": f"{radius:.9g}", "length": str(width)},
                mass, (transverse, mass * radius**2 / 2, transverse), roll=-math.pi / 2)

    # 一条竖直回转轴和一条水平滚动轴组成万向轮，两个关节均由地面接触力带动。
    joints = (
        (CASTER_JOINTS[0], "base_link", fork, (pivot_x, 0, pivot_z), "0 0 1", "0.002"),
        (CASTER_JOINTS[1], fork, wheel, (-wheel_trail, 0, -wheel_drop), "0 1 0", "0.0002"),
    )
    for name, parent, child, xyz, axis, damping in joints:
        joint = xml.SubElement(robot, "joint", name=name, type="continuous")
        xml.SubElement(joint, "parent", link=parent)
        xml.SubElement(joint, "child", link=child)
        xml.SubElement(joint, "origin", xyz=coordinates(xyz), rpy="0 0 0")
        xml.SubElement(joint, "axis", xyz=axis)
        xml.SubElement(joint, "dynamics", damping=damping)


def simulation_description(config, parameter_file, wheel_radius):
    # 复用 M0 的车体和轮关节，给 Gazebo 版本补充配色、支撑和仿真插件。
    robot = xml.fromstring(layout(config))
    base = robot.find("link[@name='base_link']")
    for link, name, color in (("base_link", "body_blue", "0.12 0.42 0.78 1"),
                              ("left_wheel_link", "wheel_gray", "0.16 0.18 0.21 1"),
                              ("right_wheel_link", "wheel_gray", "0.16 0.18 0.21 1")):
        visual = robot.find(f"link[@name='{link}']/visual")
        material = xml.SubElement(visual, "material", name=name)
        xml.SubElement(material, "color", rgba=color)

    # JetBot 的轮距为 0.120 m。按 M1 轮距缩放车身外观及其相对轮轴的安装偏移。
    visual = base.find("visual")
    track_scale = config["drive"]["geometric_track_m"] / 0.120
    # 网格掉头半圈，使原 CAD 的球轮座朝前。额外的 0.001 将 STL 毫米单位换算为米。
    body_x = 0.03084 * track_scale
    origin = visual.find("origin")
    origin.set("xyz", coordinates((body_x, 0, 0.0127 * track_scale)))
    origin.set("rpy", coordinates((math.pi / 2, 0, -math.pi / 2)))
    geometry = visual.find("geometry")
    geometry.remove(geometry.find("box"))
    mesh_scale = f"{0.001 * track_scale:.9g}"
    # Gazebo 从临时目录读取 URDF，因此网格用从工程根目录解析的绝对路径。
    xml.SubElement(geometry, "mesh", filename=str(JETBOT_MESH.resolve(strict=True)),
                   scale=" ".join([mesh_scale] * 3))

    # 车体碰撞和重心随外壳移到后轴前方，重心投影落在三轮支撑三角形内。
    # base_link 原点保留在后驱动轴中点，让差速里程计继续用该点积分。
    for kind in ("collision", "inertial"):
        origin = base.find(f"{kind}/origin")
        _, y, z = origin.attrib["xyz"].split()
        origin.set("xyz", coordinates((body_x, float(y), float(z))))
    add_front_caster(robot, track_scale, wheel_radius)

    for link, coefficient in (("front_caster_wheel_link", "0.25"),
                              ("left_wheel_link", "1.2"), ("right_wheel_link", "1.2")):
        surface = xml.SubElement(robot, "gazebo", reference=link)
        xml.SubElement(surface, "mu1").text = coefficient
        xml.SubElement(surface, "mu2").text = coefficient

    # 将轮地接触集中在轮宽中央，减小转向偏差。外观和惯量仍取 M0 的尺寸。
    for side in SIDES:
        tread = robot.find(f"link[@name='{side}_wheel_link']/collision/geometry/cylinder")
        tread.set("length", str(min(config["drive"][side]["width_m"], 0.010)))

    # 仿真关节接收轮速命令，并提供轮角位置和速度供控制器及状态广播器读取。
    hardware = xml.SubElement(robot, "ros2_control", name="GazeboSimSystem", type="system")
    xml.SubElement(xml.SubElement(hardware, "hardware"), "plugin").text = "gz_ros2_control/GazeboSimSystem"
    for side in SIDES:
        joint = xml.SubElement(hardware, "joint", name=f"{side}_wheel_joint")
        xml.SubElement(joint, "command_interface", name="velocity")
        xml.SubElement(joint, "state_interface", name="position")
        xml.SubElement(joint, "state_interface", name="velocity")
    # 万向轮仅发布回转与滚动状态，差速控制器只驱动后轴左右轮。
    for name in CASTER_JOINTS:
        joint = xml.SubElement(hardware, "joint", name=name)
        xml.SubElement(joint, "state_interface", name="position")
        xml.SubElement(joint, "state_interface", name="velocity")

    gazebo = xml.SubElement(robot, "gazebo")
    control = xml.SubElement(gazebo, "plugin", filename="gz_ros2_control-system",
                             name="gz_ros2_control::GazeboSimROS2ControlPlugin")
    xml.SubElement(control, "robot_param").text = "robot_description"
    xml.SubElement(control, "robot_param_node").text = "robot_state_publisher"
    xml.SubElement(control, "parameters").text = str(parameter_file)
    # 用 Gazebo 的世界坐标位姿作为真值，与根据轮反馈推算的里程计对照。
    truth = xml.SubElement(gazebo, "plugin", filename="ignition-gazebo-odometry-publisher-system",
                           name="ignition::gazebo::systems::OdometryPublisher")
    xml.SubElement(truth, "odom_frame").text = "world"
    xml.SubElement(truth, "robot_base_frame").text = "base_link"
    xml.SubElement(truth, "dimensions").text = "3"
    xml.SubElement(truth, "odom_publish_frequency").text = "50"
    xml.indent(robot)
    return xml.tostring(robot, encoding="unicode")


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
    # 单向把 Gazebo 的仿真时钟和真值送到 ROS 2，让 ROS 节点和录包使用同一时间基准。
    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
                  arguments=["/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
                             f"{truth_topic}@nav_msgs/msg/Odometry[gz.msgs.Odometry"],
                  remappings=[(truth_topic, "/ground_truth/odom")], parameters=[{"use_sim_time": True}])
    spawn = Node(package="ros_gz_sim", executable="create", output="screen",
                 arguments=["-world", WORLD_NAME, "-name", ROBOT_NAME, "-file", str(urdf_file), "-z", str(spawn_height)])
    spawners = [Node(package="controller_manager", executable="spawner", output="screen",
                     arguments=[name, "--param-file", str(parameter_file), "--controller-manager-timeout", "20"])
                for name in ("joint_state_broadcaster", "diff_drive_controller")]

    def start_after(process, name, next_action=None, *, keep_running=False):
        def on_exit(event, context):
            if context.is_shutdown:
                return []
            if event.returncode != 0 or keep_running:
                failures.append(name)
                return [EmitEvent(event=Shutdown(reason=f"{name} exited ({event.returncode})"))]
            return [next_action] if next_action is not None else []

        return RegisterEventHandler(OnProcessExit(target_action=process, on_exit=on_exit))

    # 创建模型成功后依次加载关节状态广播器和差速控制器，spawner 会等待控制器管理器就绪。
    return LaunchDescription([
        start_after(server, "Gazebo server", keep_running=True),
        start_after(publisher, "robot_state_publisher", keep_running=True),
        start_after(bridge, "ROS–Gazebo bridge", keep_running=True),
        start_after(spawn, "robot creation", spawners[0]),
        start_after(spawners[0], "joint state broadcaster", spawners[1]),
        start_after(spawners[1], "differential drive controller"),
        server, publisher, bridge, spawn,
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gui", action="store_true", help="Open the Gazebo 3D window.")
    args = parser.parse_args()

    config = yaml.safe_load((ROOT / "config/robot_sim.yaml").read_text())
    validate(config, "sim")
    radii = [config["drive"][side]["geometric_diameter_m"] / 2 for side in SIDES]
    wheel_radius = max(radii)
    # 先生成 M0 的轮径、轮距和超时配置，再叠加 M1 的速度限制和目标速度发布设置。
    parameters = yaml.safe_load(controllers(config))
    overrides = yaml.safe_load((ROOT / "config/m1_controllers.yaml").read_text())
    parameters["diff_drive_controller"]["ros__parameters"].update(overrides)
    # URDF 和控制器 YAML 在整次仿真中供各进程读取，仿真退出后自动清理。
    with TemporaryDirectory(prefix="wheel-robot-m1-") as temporary:
        directory = Path(temporary)
        param_file = directory / "ros2_controllers.yaml"
        param_file.write_text(yaml.safe_dump(parameters, sort_keys=False))
        urdf_file = directory / "wheel_robot.urdf"
        urdf_file.write_text(simulation_description(config, param_file, wheel_radius))
        failures = []
        service = LaunchService()
        service.include_launch_description(
            launch_description(urdf_file, param_file, wheel_radius + 0.002, failures, gui=args.gui)
        )
        return service.run() or bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
