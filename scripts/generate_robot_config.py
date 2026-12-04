#!/usr/bin/env python3
"""Generate the M0 layout and ROS 2 Humble controller parameters."""

import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as xml

import yaml


SIDES = ("left", "right")
FRAMES = ("rtk_primary_link", "rtk_secondary_link", "imu_link", "powder_outlet_link")
ZERO = (0, 0, 0)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def positive(value):
    return finite(value) and value > 0


def count(value):
    return type(value) is int and 0 < value <= 2**63 - 1


def vector(value, length, check=finite):
    return isinstance(value, list) and len(value) == length and all(check(item) for item in value)


def validate(config, profile):
    if not isinstance(config, dict) or config.get("profile") != profile:
        raise ValueError(f"profile 必须为 {profile}，请选择对应环境的配置")

    problems = []

    def expect(path, check, description):
        value = config
        for part in path.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if value is None:
            problems.append(f"{path}：缺少必填值")
        elif not check(value):
            problems.append(f"{path}：{description}")

    expect("revision", lambda v: isinstance(v, str) and v.strip(), "须为非空版本号")
    expect("body.size_m", lambda v: vector(v, 3, positive), "须为 3 个正数")
    expect("body.center_m", lambda v: vector(v, 3), "须为 3 个有限数")

    for field in ("body.mass_kg", "drive.geometric_track_m", "drive.effective_track_m",
                  "controller.odom_hz", "controller.command_timeout_s"):
        expect(field, positive, "须为正数")
    for side in SIDES:
        prefix = f"drive.{side}"
        for field in ("geometric_diameter_m", "effective_diameter_m", "width_m", "mass_kg"):
            expect(f"{prefix}.{field}", positive, "须为正数")
        if profile == "real":
            encoder = f"{prefix}.encoder"
            expect(f"{encoder}.forward_sign", lambda v: type(v) is int and v in (-1, 1), "须为 1 或 -1")
            expect(f"{encoder}.motor_turns_per_wheel_turn", positive, "须为正数")
            for field in ("count_multiplier", "counts_per_wheel_turn"):
                expect(f"{encoder}.{field}", count, "须为正整数")

    for frame in FRAMES:
        for field in ("xyz_m", "rpy_rad"):
            expect(f"frames.{frame}.{field}", lambda v: vector(v, 3), "须为 3 个有限数")
    expect("controller.update_hz", count, "须为正整数")
    expect("controller.position_feedback", lambda v: type(v) is bool, "须为 true 或 false")
    for field in ("pose_covariance_diagonal", "twist_covariance_diagonal"):
        expect(f"controller.{field}", lambda v: vector(v, 6, lambda x: finite(x) and x >= 0), "须为 6 个非负数")

    if problems:
        raise ValueError("配置不完整或不合法\n  " + "\n  ".join(problems))
    frames = config["frames"]
    if frames["rtk_primary_link"]["xyz_m"][:2] == frames["rtk_secondary_link"]["xyz_m"][:2]:
        raise ValueError("frames.rtk_primary_link.xyz_m 与 frames.rtk_secondary_link.xyz_m 的水平基线为零")
    controller = config["controller"]
    if controller["odom_hz"] > controller["update_hz"]:
        raise ValueError("controller.odom_hz 不能超过 controller.update_hz")


def coordinates(values):
    return " ".join(format(value, ".12g") for value in values)


def shaped_link(robot, name, geometry, dimensions, mass, moments, *, center=ZERO, roll=0):
    link = xml.SubElement(robot, "link", name=name)
    for tag in ("visual", "collision"):
        part = xml.SubElement(link, tag)
        xml.SubElement(part, "origin", xyz=coordinates(center), rpy=coordinates((roll, 0, 0)))
        xml.SubElement(xml.SubElement(part, "geometry"), geometry, dimensions)
    inertial = xml.SubElement(link, "inertial")
    xml.SubElement(inertial, "origin", xyz=coordinates(center), rpy="0 0 0")
    xml.SubElement(inertial, "mass", value=format(mass, ".12g"))
    diagonal = dict(zip(("ixx", "iyy", "izz"), (format(value, ".12g") for value in moments)))
    xml.SubElement(inertial, "inertia", diagonal, ixy="0", ixz="0", iyz="0")


def joint(robot, child, xyz, rpy=ZERO, *, wheel=False):
    name = child.removesuffix("_link") + "_joint"
    element = xml.SubElement(robot, "joint", name=name, type="continuous" if wheel else "fixed")
    xml.SubElement(element, "parent", link="base_link")
    xml.SubElement(element, "child", link=child)
    xml.SubElement(element, "origin", xyz=coordinates(xyz), rpy=coordinates(rpy))
    if wheel:
        xml.SubElement(element, "axis", xyz="0 1 0")


def layout(config):
    robot = xml.Element("robot", name="wheel_robot")
    body = config["body"]
    length, width, height = body["size_m"]
    mass = body["mass_kg"]
    box_inertia = tuple(mass * edges / 12 for edges in (
        width**2 + height**2, length**2 + height**2, length**2 + width**2,
    ))
    shaped_link(robot, "base_link", "box", {"size": coordinates(body["size_m"])},
                mass, box_inertia, center=body["center_m"])

    drive = config["drive"]
    half_track = drive["geometric_track_m"] / 2
    for side, lateral in zip(SIDES, (half_track, -half_track)):
        wheel = drive[side]
        radius = wheel["geometric_diameter_m"] / 2
        width, mass = wheel["width_m"], wheel["mass_kg"]
        transverse = mass * (3 * radius**2 + width**2) / 12
        inertia = (transverse, mass * radius**2 / 2, transverse)
        dimensions = {"radius": format(radius, ".12g"), "length": format(width, ".12g")}
        child = f"{side}_wheel_link"
        shaped_link(robot, child, "cylinder", dimensions, mass, inertia, roll=-math.pi / 2)
        joint(robot, child, (0, lateral, 0), wheel=True)

    for name in FRAMES:
        pose = config["frames"][name]
        xml.SubElement(robot, "link", name=name)
        joint(robot, name, pose["xyz_m"], pose["rpy_rad"])
    xml.indent(robot)
    return xml.tostring(robot, encoding="utf-8", xml_declaration=True) + b"\n"


def controllers(config):
    drive, control = config["drive"], config["controller"]
    left, right = (drive[side]["effective_diameter_m"] / 2 for side in SIDES)
    nominal_radius = (left + right) / 2
    clock = {"use_sim_time": config["profile"] == "sim"}
    manager = {
        **clock,
        "update_rate": control["update_hz"],
        "joint_state_broadcaster": {"type": "joint_state_broadcaster/JointStateBroadcaster"},
        "diff_drive_controller": {"type": "diff_drive_controller/DiffDriveController"},
    }
    wheels = {
        **clock,
        "left_wheel_names": ["left_wheel_joint"],
        "right_wheel_names": ["right_wheel_joint"],
        "wheels_per_side": 1,
        "wheel_separation": float(drive["effective_track_m"]),
        "wheel_radius": nominal_radius,
        "left_wheel_radius_multiplier": left / nominal_radius,
        "right_wheel_radius_multiplier": right / nominal_radius,
        "base_frame_id": "base_link",
        "odom_frame_id": "odom",
        "tf_frame_prefix_enable": False,
        "enable_odom_tf": False,
        "open_loop": False,
        "use_stamped_vel": False,
        "position_feedback": control["position_feedback"],
        "cmd_vel_timeout": float(control["command_timeout_s"]),
        "publish_rate": float(control["odom_hz"]),
        "pose_covariance_diagonal": [float(value) for value in control["pose_covariance_diagonal"]],
        "twist_covariance_diagonal": [float(value) for value in control["twist_covariance_diagonal"]],
    }
    return yaml.safe_dump({
        "controller_manager": {"ros__parameters": manager},
        "joint_state_broadcaster": {"ros__parameters": clock},
        "diff_drive_controller": {"ros__parameters": wheels},
    }, sort_keys=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=("sim", "real"))
    parser.add_argument("--input", type=Path, help="默认读取 config/robot_<profile>.yaml")
    parser.add_argument("--output-dir", required=True, type=Path, help="新目录或已有空目录")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    source = args.input or root / "config" / f"robot_{args.profile}.yaml"
    target = args.output_dir.absolute()
    try:
        config = yaml.safe_load(source.read_text(encoding="utf-8"))
        validate(config, args.profile)
        urdf, parameters = layout(config), controllers(config)
        if target.is_symlink() or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
            raise ValueError(f"输出目录必须为空或尚未创建：{target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Stage the files together so validation and write failures leave no partial output.
        with TemporaryDirectory(dir=target.parent, prefix=".m0-") as temporary:
            stage = Path(temporary) / "output"
            stage.mkdir()
            (stage / "wheel_robot.urdf").write_bytes(urdf)
            (stage / "ros2_controllers.yaml").write_text(parameters, encoding="utf-8")
            stage.rename(target)
    except (OSError, ValueError, ArithmeticError, yaml.YAMLError) as error:
        parser.exit(2, f"{source}: {error}\n")
    print(f"{config['revision']} → {target}")


if __name__ == "__main__":
    main()
