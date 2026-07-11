"""
draw.launch.py
--------------
Launch file that starts the turtlesim_node and the drawer_node together.

Usage:
  ros2 launch turtlesim_art draw.launch.py image_path:=/absolute/path/to/image.png
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # ── Launch arguments ─────────────────────────────────────────────────
    image_path_arg = DeclareLaunchArgument(
        'image_path',
        default_value='',
        description='Absolute path to the image to draw on turtlesim',
    )
    pen_r_arg = DeclareLaunchArgument('pen_r', default_value='255')
    pen_g_arg = DeclareLaunchArgument('pen_g', default_value='255')
    pen_b_arg = DeclareLaunchArgument('pen_b', default_value='255')
    pen_width_arg = DeclareLaunchArgument('pen_width', default_value='3')
    canny_low_arg = DeclareLaunchArgument('canny_low', default_value='50')
    canny_high_arg = DeclareLaunchArgument('canny_high', default_value='150')
    epsilon_factor_arg = DeclareLaunchArgument(
        'epsilon_factor', default_value='0.005'
    )

    # ── Turtlesim ────────────────────────────────────────────────────────
    turtlesim_node = Node(
        package='turtlesim',
        executable='turtlesim_node',
        name='turtlesim',
        output='screen',
    )

    # ── Drawer node ──────────────────────────────────────────────────────
    drawer_node = Node(
        package='Face_on_turtlesim',
        executable='drawer_node',
        name='drawer_node',
        output='screen',
        parameters=[
            {
                'image_path': LaunchConfiguration('image_path'),
                'pen_r': LaunchConfiguration('pen_r'),
                'pen_g': LaunchConfiguration('pen_g'),
                'pen_b': LaunchConfiguration('pen_b'),
                'pen_width': LaunchConfiguration('pen_width'),
                'canny_low': LaunchConfiguration('canny_low'),
                'canny_high': LaunchConfiguration('canny_high'),
                'epsilon_factor': LaunchConfiguration('epsilon_factor'),
            }
        ],
    )

    return LaunchDescription(
        [
            image_path_arg,
            pen_r_arg,
            pen_g_arg,
            pen_b_arg,
            pen_width_arg,
            canny_low_arg,
            canny_high_arg,
            epsilon_factor_arg,
            turtlesim_node,
            drawer_node,
        ]
    )
