"""
drawer_node.py
--------------
ROS2 node that draws an image on Turtlesim.

Workflow:
  1. Wait for turtlesim services to be ready.
  2. Load & process the image (via image_processor).
  3. For each contour path:
       a. Lift pen  →  teleport to first point  →  lower pen
       b. Navigate through every point with a P-controller
  4. Lift pen and park the turtle in a corner.
"""

import math
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from turtlesim.srv import SetPen, TeleportAbsolute
from Face_on_turtlesim.image_processor import load_and_process


class DrawerNode(Node): # node class is inherited 
    """Draw image contours on the Turtlesim canvas."""

    # ── Tunables ──────────────────────────────────────────────────────────
    KP_LINEAR = 1.5       # proportional gain for linear velocity
    KP_ANGULAR = 6.0      # proportional gain for angular velocity
    MAX_LINEAR = 3.0       # cap on forward speed
    GOAL_TOLERANCE = 0.15  # metres — "close enough" to target
    TIMER_PERIOD = 0.02    # 50 Hz control loop

    # see that only p controller is used so i and d are not used
    
    def __init__(self):
        super().__init__('drawer_node')

        # ── Parameters ───────────────────────────────────────────────────
        # Make all the changes here 
        self.declare_parameter('image_path', '')
        self.declare_parameter('pen_r', 255)
        self.declare_parameter('pen_g', 255)
        self.declare_parameter('pen_b', 255)
        self.declare_parameter('pen_width', 3)
        self.declare_parameter('canny_low', 50)  # make it 100 for good face drawings
        self.declare_parameter('canny_high', 150) # make it 200 for good face drawings 
        self.declare_parameter('epsilon_factor', 0.005)

        # ── Service clients ──────────────────────────────────────────────
        self.set_pen_cli = self.create_client(SetPen, '/turtle1/set_pen')
        self.teleport_cli = self.create_client(
            TeleportAbsolute, '/turtle1/teleport_absolute'
        )

        # ── Publisher / Subscriber ───────────────────────────────────────
        self.cmd_pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)
        self.pose_sub = self.create_subscription(
            Pose, '/turtle1/pose', self._pose_cb, 10
        )

        # ── State ────────────────────────────────────────────────────────
        self.pose: Pose | None = None # used for storing pose and it is updated with the _pose_cb method
        self.paths = [] 
        # list of contour paths
        self.path_idx = 0         # current contour index
        self.point_idx = 0        # current point within contour
        self.state = 'INIT'       # INIT → DRAW → DONE
        self.services_ready = False

        # ── Control timer ────────────────────────────────────────────────
        self.timer = self.create_timer(self.TIMER_PERIOD, self._control_loop) # for running the control loop at TIMER_PERIOD

        self.get_logger().info('DrawerNode started — waiting for services …')

    # ══════════════════════════════════════════════════════════════════════
    #  Callbacks
    # ══════════════════════════════════════════════════════════════════════
    def _pose_cb(self, msg: Pose):
        self.pose = msg # stores the position of the turtle

    # ══════════════════════════════════════════════════════════════════════
    #  Main control loop (state machine)
    # ══════════════════════════════════════════════════════════════════════
    def _control_loop(self):
        # ---- wait for services & first pose ----
        if not self.services_ready:
            if (
                self.set_pen_cli.service_is_ready()
                and self.teleport_cli.service_is_ready()
                and self.pose is not None
            ):
                self.services_ready = True
                self.get_logger().info('Services ready — loading image …')
                self._load_image()
            return

        # ---- state machine ----
        if self.state == 'LIFT_PEN':
            self._set_pen(off=True)
            self.state = 'TELEPORT'

        elif self.state == 'TELEPORT':
            target = self.paths[self.path_idx][0]
            self._teleport(target[0], target[1])
            self.point_idx = 1  # first point is the teleport destination
            self.state = 'LOWER_PEN'

        elif self.state == 'LOWER_PEN':
            self._set_pen(off=False)
            self.state = 'NAVIGATE'

        elif self.state == 'NAVIGATE':
            self._navigate()

        elif self.state == 'DONE':
            self._set_pen(off=True)
            self._stop()
            self.timer.cancel()
            self.get_logger().info(' Drawing complete!')

    # ══════════════════════════════════════════════════════════════════════
    #  Image loading
    # ══════════════════════════════════════════════════════════════════════
    def _load_image(self):
        image_path = (
            self.get_parameter('image_path').get_parameter_value().string_value
        )
        if not image_path:
            self.get_logger().error(
                'No image_path parameter supplied!  '
                'Use:  --ros-args -p image_path:=/full/path/to/image.png'
            )
            self.state = 'DONE'
            return

        canny_low = (
            self.get_parameter('canny_low')
            .get_parameter_value()
            .integer_value
        )
        canny_high = (
            self.get_parameter('canny_high')
            .get_parameter_value()
            .integer_value
        )
        epsilon_factor = (
            self.get_parameter('epsilon_factor')
            .get_parameter_value()
            .double_value
        )

        try:
            self.paths = load_and_process( # load_and_process is defined in image_processor.py
                image_path,                 # passing the image path and other parameters to it 
                canny_low=canny_low,
                canny_high=canny_high,
                epsilon_factor=epsilon_factor,
            )
        except FileNotFoundError as e: # we defined this error in image_processor.py
            self.get_logger().error(str(e))
            self.state = 'DONE'
            return

        total_points = sum(len(p) for p in self.paths)
        self.get_logger().info(
            f'Loaded {len(self.paths)} contours  '
            f'({total_points} total points)'
        )

        if not self.paths:
            self.get_logger().warn('No contours found in image — nothing to draw.')
            self.state = 'DONE'
            return

        self.path_idx = 0
        self.state = 'LIFT_PEN'

    # ══════════════════════════════════════════════════════════════════════
    #  Navigation  (P-controller)
    # ══════════════════════════════════════════════════════════════════════
    def _navigate(self):
        if self.pose is None:
            return

        path = self.paths[self.path_idx]

        # If we've reached all points in this contour → next contour
        if self.point_idx >= len(path):
            self._stop()
            self.path_idx += 1
            if self.path_idx >= len(self.paths):
                self.state = 'DONE'
            else:
                self.state = 'LIFT_PEN'
                self.get_logger().info(
                    f'Contour {self.path_idx}/{len(self.paths)} …'
                )
            return

        tx, ty = path[self.point_idx]

        dx = tx - self.pose.x
        dy = ty - self.pose.y
        distance = math.hypot(dx, dy)

        if distance < self.GOAL_TOLERANCE:
            self.point_idx += 1
            return

        # Desired heading
        desired_theta = math.atan2(dy, dx)
        angle_error = self._normalize_angle(desired_theta - self.pose.theta)

        twist = Twist()
        # Only drive forward when roughly facing the target
        if abs(angle_error) < math.pi / 4:
            twist.linear.x = min(self.KP_LINEAR * distance, self.MAX_LINEAR)
        else:
            twist.linear.x = 0.0

        twist.angular.z = self.KP_ANGULAR * angle_error
        self.cmd_pub.publish(twist)

    # ══════════════════════════════════════════════════════════════════════
    #  Service helpers
    # ══════════════════════════════════════════════════════════════════════
    def _set_pen(self, off: bool):
        """Lift (off=True) or lower (off=False) the pen."""
        req = SetPen.Request() # req is a container according to the type and interface of SetPen
        if off:
            req.r = 0
            req.g = 0
            req.b = 0
            req.width = 0
            req.off = 1
        else:
            req.r = (
                self.get_parameter('pen_r') # returns a parameter object 
                .get_parameter_value()      # returns the value of the parameter 
                .integer_value              # access the integer value only
            )
            req.g = (
                self.get_parameter('pen_g')
                .get_parameter_value()
                .integer_value
            )
            req.b = (
                self.get_parameter('pen_b')
                .get_parameter_value()
                .integer_value
            )
            req.width = (
                self.get_parameter('pen_width')
                .get_parameter_value()
                .integer_value
            )
            req.off = 0

        self.set_pen_cli.call_async(req)  # sends the request asynchronously using the client to the service
 
    def _teleport(self, x: float, y: float):
        """Teleport the turtle to (x, y) facing right."""
        req = TeleportAbsolute.Request()
        req.x = x
        req.y = y
        req.theta = 0.0
        self.teleport_cli.call_async(req)

    def _stop(self):
        """Publish a zero-velocity command."""
        self.cmd_pub.publish(Twist())

    # ══════════════════════════════════════════════════════════════════════
    #  Utilities
    # ══════════════════════════════════════════════════════════════════════
    @staticmethod
    def _normalize_angle(angle: float) -> float:
        """Wrap angle to [−π, π]."""
        while angle > math.pi:
            angle -= 2.0 * math.pi
        while angle < -math.pi:
            angle += 2.0 * math.pi
        return angle


# ══════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════
def main(args=None):
    rclpy.init(args=args)
    node = DrawerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
