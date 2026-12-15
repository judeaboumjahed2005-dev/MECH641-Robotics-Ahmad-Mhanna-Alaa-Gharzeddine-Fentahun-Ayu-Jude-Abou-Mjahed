"""Find the tray's QR code and say how far (mm) the camera is from its centre.

Subscribes /qr_detections (from qr_detector). Publishes /tray_offset
(geometry_msgs/Point: x = right, y = down, in mm in the image; z = 1 if centred).
Dry run only: it does not move the robot yet.
"""
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from geometry_msgs.msg import Point


class TrayCenter(Node):
    def __init__(self):
        super().__init__('tray_center')
        self.declare_parameter('target', 'TRAY')        # text inside the tray QR
        self.declare_parameter('qr_size_mm', 60.0)      # printed side length
        self.declare_parameter('tolerance_mm', 3.0)
        self.target = self.get_parameter('target').value
        self.size_mm = float(self.get_parameter('qr_size_mm').value)
        self.tol = float(self.get_parameter('tolerance_mm').value)
        self.pub = self.create_publisher(Point, '/tray_offset', 10)
        self.create_subscription(String, '/qr_detections', self.cb, 10)
        self.get_logger().info(f'Looking for QR "{self.target}" ({self.size_mm} mm)')

    def cb(self, msg):
        data = json.loads(msg.data)
        tray = [d for d in data['detections'] if d['data'] == self.target]
        if not tray:
            self.get_logger().info('tray QR not visible', throttle_duration_sec=2.0)
            return
        d = tray[0]
        mm_per_px = self.size_mm / d['size']           # scale from the known QR size
        dx = (d['cx'] - data['width'] / 2) * mm_per_px  # + = tray is right of centre
        dy = (d['cy'] - data['height'] / 2) * mm_per_px  # + = tray is below centre
        ok = abs(dx) < self.tol and abs(dy) < self.tol
        self.pub.publish(Point(x=dx, y=dy, z=1.0 if ok else 0.0))
        self.get_logger().info(
            f'tray offset: right {dx:+.1f} mm, down {dy:+.1f} mm'
            + ('  -> CENTRED' if ok else ''), throttle_duration_sec=0.5)


def main():
    rclpy.init()
    rclpy.spin(TrayCenter())


if __name__ == '__main__':
    main()
