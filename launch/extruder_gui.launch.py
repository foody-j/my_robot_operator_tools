from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package="my_robot_operator_tools",
            executable="extruder_gui",
            name="extruder_gui",
            output="screen",
        ),
    ])
