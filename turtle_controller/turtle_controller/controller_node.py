import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup

from geometry_msgs.msg import Twist
from turtlesim.msg import Pose
from turtle_interfaces.srv import SetMode
from turtle_interfaces.action import FollowTrajectory

import math
import time

# 3 puntos de trayectoria
WAYPOINTS = [
    (2.0, 2.0),
    (9.0, 2.0),
    (5.5, 9.0),
]

class TurtleController(Node):

    def __init__(self):
        super().__init__('turtle_controller')
        self.cb_group = ReentrantCallbackGroup()

        # Estado
        self.mode = 'manual'
        self.direction = 'ccw'
        self.current_pose = None

        # Publisher de velocidad
        self.vel_pub = self.create_publisher(Twist, '/turtle1/cmd_vel', 10)

        # Subscriber de pose
        self.pose_sub = self.create_subscription(
            Pose, '/turtle1/pose', self.pose_callback, 10)

        # Servicio para cambiar modo
        self.mode_srv = self.create_service(
            SetMode, 'set_mode', self.set_mode_callback,
            callback_group=self.cb_group)

        # Accion para trayectoria
        self.action_server = ActionServer(
            self,
            FollowTrajectory,
            'follow_trajectory',
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            execute_callback=self.execute_trajectory,
            callback_group=self.cb_group)

        # Timer para modo circulos
        self.circle_timer = self.create_timer(
            0.1, self.circle_callback, callback_group=self.cb_group)

        self.get_logger().info('TurtleController listo. Modo: manual')

    def pose_callback(self, msg):
        self.current_pose = msg

    def set_mode_callback(self, request, response):
        requested = request.mode.lower().strip()
        valid_modes = ['manual', 'circles', 'trajectory']

        if requested not in valid_modes:
            response.success = False
            response.current_mode = self.mode
            response.message = f'Modo invalido: {requested}. Usa: {valid_modes}'
            return response

        if requested == 'circles':
            dir_ = request.direction.lower().strip()
            if dir_ not in ['cw', 'ccw']:
                response.success = False
                response.current_mode = self.mode
                response.message = "direction debe ser 'cw' o 'ccw'"
                return response
            self.direction = dir_

        self.mode = requested
        self.get_logger().info(f'Modo cambiado a: {self.mode}')

        if self.mode != 'circles':
            self.vel_pub.publish(Twist())

        response.success = True
        response.current_mode = self.mode
        response.message = f'Modo establecido: {self.mode}'
        return response

    def circle_callback(self):
        if self.mode != 'circles':
            return
        msg = Twist()
        msg.linear.x = 1.5
        msg.angular.z = 1.0 if self.direction == 'ccw' else -1.0
        self.vel_pub.publish(msg)

    def goal_callback(self, goal_request):
        if self.mode != 'trajectory':
            self.get_logger().warn('Modo no es trajectory, rechazando accion')
            return GoalResponse.REJECT
        self.get_logger().info('Trayectoria aceptada')
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        self.get_logger().info('Cancelacion solicitada')
        return CancelResponse.ACCEPT

    def execute_trajectory(self, goal_handle):
        self.get_logger().info('Ejecutando trayectoria...')
        feedback_msg = FollowTrajectory.Feedback()
        result = FollowTrajectory.Result()

        for i, (wx, wy) in enumerate(WAYPOINTS):
            if goal_handle.is_cancel_requested:
                self.get_logger().info('Trayectoria cancelada')
                self.mode = 'manual'
                self.vel_pub.publish(Twist())
                result.completed = False
                result.message = 'Cancelada por el usuario'
                goal_handle.canceled()
                return result

            self.get_logger().info(f'Yendo al punto {i+1}: ({wx}, {wy})')
            success = self.go_to_point(wx, wy, goal_handle, feedback_msg, i)

            if not success:
                result.completed = False
                result.message = 'Cancelado en trayecto'
                return result

        self.get_logger().info('Trayectoria completada. Volviendo a manual.')
        self.mode = 'manual'
        self.vel_pub.publish(Twist())
        goal_handle.succeed()
        result.completed = True
        result.message = 'Trayectoria completada exitosamente'
        return result

    def go_to_point(self, tx, ty, goal_handle, feedback_msg, point_index):
        tolerance = 0.15

        while True:
            if goal_handle.is_cancel_requested:
                self.mode = 'manual'
                self.vel_pub.publish(Twist())
                goal_handle.canceled()
                return False

            if self.current_pose is None:
                time.sleep(0.1)
                continue

            dx = tx - self.current_pose.x
            dy = ty - self.current_pose.y
            distance = math.sqrt(dx**2 + dy**2)

            if distance < tolerance:
                self.vel_pub.publish(Twist())
                return True

            target_angle = math.atan2(dy, dx)
            angle_error = target_angle - self.current_pose.theta

            while angle_error > math.pi:
                angle_error -= 2 * math.pi
            while angle_error < -math.pi:
                angle_error += 2 * math.pi

            msg = Twist()
            msg.linear.x = min(1.5, 1.5 * distance)
            msg.angular.z = 4.0 * angle_error
            self.vel_pub.publish(msg)

            feedback_msg.current_point = point_index + 1
            feedback_msg.distance_remaining = distance
            goal_handle.publish_feedback(feedback_msg)

            time.sleep(0.1)


def main(args=None):
    rclpy.init(args=args)
    node = TurtleController()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
