from glob import glob
from setuptools import find_packages, setup

package_name = "my_robot_operator_tools"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (f"share/{package_name}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="yj",
    maintainer_email="heyyoungjin@gmail.com",
    description="Operator-facing ROS2 tools for robot logging and control.",
    license="TODO: License declaration",
    entry_points={
        "console_scripts": [
            "launcher_gui = my_robot_operator_tools.launcher_gui:main",
            "extruder_gui = my_robot_operator_tools.extruder_gui:main",
            "logging_cli = my_robot_operator_tools.logging_cli:main",
            "logging_gui = my_robot_operator_tools.logging_gui:main",
        ],
    },
)
