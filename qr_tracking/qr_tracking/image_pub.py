"""Test without a camera: publish a photo on /image_raw, 5 times a second.
ros2 run qr_tracking image_pub --ros-args -p file:=/path/to/photo.jpg
"""
import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class ImagePub(Node):
    def __init__(self):
        super().__init__('image_pub')
        self.declare_parameter('file', '')
        path = self.get_parameter('file').value
        self.img = cv2.imread(path)
        if self.img is None:
            raise SystemExit(f'Cannot read image: {path!r}')
        self.br = CvBridge()
        self.pub = self.create_publisher(Image, '/image_raw', 1)
        self.create_timer(0.2, self.tick)
        self.get_logger().info(f'Publishing {path} on /image_raw')

    def tick(self):
        m = self.br.cv2_to_imgmsg(self.img, 'bgr8')
        m.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(m)


def main():
    rclpy.init()
    rclpy.spin(ImagePub())


if __name__ == '__main__':
    main()
