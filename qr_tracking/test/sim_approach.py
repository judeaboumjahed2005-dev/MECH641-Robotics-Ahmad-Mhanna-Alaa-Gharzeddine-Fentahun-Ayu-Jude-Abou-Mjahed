"""Offline test (no ROS, no robot): simulated camera above the tray QR.
Run:  python3 test/sim_approach.py [seed] [true_hfov_deg]
Prints each step; it should end with "done" ~120 mm from the QR, centred."""
import sys, types, math, cv2, numpy as np
for m in ['rclpy','rclpy.node','sensor_msgs','sensor_msgs.msg','std_msgs','std_msgs.msg','cv_bridge']:
    sys.modules[m]=types.ModuleType(m)
sys.modules['rclpy.node'].Node=object; sys.modules['sensor_msgs.msg'].Image=object
sys.modules['std_msgs.msg'].String=object; sys.modules['cv_bridge'].CvBridge=object
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from qr_tracking.qr_detector import detect_qrs
from qr_tracking.approach_logic import ApproachLogic
rng=np.random.default_rng(int(sys.argv[1]) if len(sys.argv)>1 else 0)
W,H=640,480; true_hfov=float(sys.argv[2]) if len(sys.argv)>2 else 66
fx=(W/2)/math.tan(math.radians(true_hfov)/2)
K=np.array([[fx,0,W/2],[0,fx,H/2],[0,0,1]])
# world: tray at z=0, QR centre at origin. Tool axes in world:
Tx=np.array([0,-1,0.]); Ty=np.array([1,0,0.]); Tz=np.array([0,0,-1.])
# camera axes (right, down, forward) with a 3 deg tilt about world X
t=math.radians(3); Rt=np.array([[1,0,0],[0,math.cos(t),-math.sin(t)],[0,math.sin(t),math.cos(t)]])
right=Rt@np.array([1,0,0.]); down=Rt@np.array([0,-1,0.]); fwd=Rt@np.array([0,0,-1.])
R_cw=np.stack([right,down,fwd])            # world -> camera rotation
cam_off=np.array([0,25,-40.])              # camera relative to tool point (world)
q=cv2.QRCodeEncoder.create().encode('TRAY'); qr=cv2.resize(q,(250,250),interpolation=cv2.INTER_NEAREST)  # 25 modules
side_total=60*25/21                          # mm incl quiet zone
def render(P):
    C=P+cam_off
    src=np.float32([[0,0],[250,0],[250,250],[0,250]])
    h=side_total/2
    world=[np.array([-h,h,0]),np.array([h,h,0]),np.array([h,-h,0]),np.array([-h,-h,0])]  # image of QR: right=+X, down=-Y
    dst=[]
    for w in world:
        pc=R_cw@(w-C); u=K@pc; dst.append(u[:2]/u[2])
    M=cv2.getPerspectiveTransform(src,np.float32(dst))
    bg=np.full((H,W),150,np.uint8)
    warp=cv2.warpPerspective(qr,M,(W,H),borderValue=0); mask=cv2.warpPerspective(np.full_like(qr,255),M,(W,H))
    img=np.where(mask>0,warp,bg).astype(np.uint8)
    img=cv2.GaussianBlur(img,(3,3),0); img=np.clip(img+rng.normal(0,4,img.shape),0,255).astype(np.uint8)
    return cv2.cvtColor(img,cv2.COLOR_GRAY2BGR)
P=np.array([70.,-50.,480.])   # tool point start, camera ~520 above tray
L=ApproachLogic(img_right_axis='+y',img_down_axis='+x',approach_axis='+z',hfov_deg=60,stop_distance_mm=120)
for k in range(60):
    for tries in range(10):   # like waiting for a few camera frames
        img=render(P); dets=[d for d in detect_qrs(img,cv2.QRCodeDetector()) if d['data']=='TRAY']
        if dets: break
    st,mv,info=L.step(dets[0] if dets else None,W,H)
    C=P+cam_off; axis_hit=C+fwd*(-C[2]/fwd[2])
    true_d=np.dot(np.array([0,0,0])-C,fwd)
    print(f'{k:2d} {st:5s} {info:55s} true dist={true_d:6.1f} optical axis hits tray at ({axis_hit[0]:+6.1f},{axis_hit[1]:+6.1f})')
    if st!='move': break
    d=Tx*mv[0]+Ty*mv[1]+Tz*mv[2]; P=P+d*(1+rng.normal(0,0.03))
if k in (0,): pass

