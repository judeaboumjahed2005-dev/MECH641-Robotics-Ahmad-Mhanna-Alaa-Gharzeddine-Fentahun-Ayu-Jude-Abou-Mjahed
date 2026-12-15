from setuptools import setup
import os
from glob import glob
pkg = 'qr_tracking'
setup(
    name=pkg, version='0.1.0', packages=[pkg],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + pkg]),
        ('share/' + pkg, ['package.xml']),
        (os.path.join('share', pkg, 'launch'), glob('launch/*.py')),
    ],
    install_requires=['setuptools'], zip_safe=True,
    entry_points={'console_scripts': [
        'qr_detector = qr_tracking.qr_detector:main',
        'tray_center = qr_tracking.tray_center:main',
        'image_pub = qr_tracking.image_pub:main',
        'tray_approach = qr_tracking.tray_approach:main']},
)
