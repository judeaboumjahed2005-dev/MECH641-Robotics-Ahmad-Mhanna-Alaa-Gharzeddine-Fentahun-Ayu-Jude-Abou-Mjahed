import json
import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge


def _single(frame, detector):
    """Try harder on one code: as is, then 2x larger, then sharpened black/white."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    big = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    bw = cv2.threshold(cv2.GaussianBlur(big, (3, 3), 0), 0, 255,
                       cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    for img, scale in ((gray, 1.0), (big, 2.0), (bw, 2.0)):
        text, pts, _ = detector.detectAndDecode(img)
        if text and pts is not None:
            return text, pts.reshape(4, 2) / scale
    return '', None


def detect_qrs(frame, detector):
    """Return list of dicts: data, center (px), size (px), offset (-1..1), corners."""
    h, w = frame.shape[:2]
    out = []
    ok, texts, pts, _ = detector.detectAndDecodeMulti(frame)
    if not ok or pts is None or not any(texts):
        # the multi detector sometimes misses a code the single one reads
        text, p1 = _single(frame, detector)
        if not text:
            return out
        texts, pts = [text], p1.reshape(1, 4, 2)
    for text, quad in zip(texts, pts):
        if not text:                      # detected but not decodable
            continue
        cx, cy = quad.mean(axis=0)
        # side length = mean of the 4 edge lengths
        size = sum(((quad[i] - quad[(i + 1) % 4]) ** 2).sum() ** 0.5
                   for i in range(4)) / 4
        out.append({
            'data': text,
            'cx': float(cx), 'cy': float(cy), 'size': float(size),
            'ex': float((cx - w / 2) / (w / 2)),    # + = target right of center
            'ey': float((cy - h / 2) / (h / 2)),    # + = target below center
            'corners': quad.tolist(),
        })
    return out


class QrDetector(Node):
    def __init__(self):
        super().__init__('qr_detector')
        self.declare_parameter('image_topic', '/image_raw')
        self.bridge = CvBridge()
        self.detector = cv2.QRCodeDetector()
        topic = self.get_parameter('image_topic').value
        self.create_subscription(Image, topic, self.cb, 1)
        self.pub = self.create_publisher(String, '/qr_detections', 10)
        self.dbg = self.create_publisher(Image, '/qr_debug_image', 1)
        self.get_logger().info(f'Listening on {topic}')

    def cb(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        dets = detect_qrs(frame, self.detector)
        self.pub.publish(String(data=json.dumps({
            'stamp': msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9,
            'width': frame.shape[1], 'height': frame.shape[0],
            'detections': dets})))
        for d in dets:
            q = [tuple(map(int, p)) for p in d['corners']]
            for i in range(4):
                cv2.line(frame, q[i], q[(i + 1) % 4], (0, 255, 0), 2)
            cv2.putText(frame, d['data'], (q[0][0], q[0][1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        self.dbg.publish(self.bridge.cv2_to_imgmsg(frame, 'bgr8'))


def main():
    rclpy.init()
    rclpy.spin(QrDetector())


if __name__ == '__main__':
    main()
