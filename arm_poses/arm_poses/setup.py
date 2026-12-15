from setuptools import setup
package_name = 'arm_poses'
setup(
    name=package_name, version='0.1.0', packages=[package_name],
    data_files=[('share/ament_index/resource_index/packages', ['resource/' + package_name]),
                ('share/' + package_name, ['package.xml']),
                ('share/' + package_name + '/config', ['config/poses.yaml'])],
    install_requires=['setuptools'], zip_safe=True,
    maintainer='team', maintainer_email='none@example.com',
    description='Saved Dobot CR10 poses (initial, tray_above) and tools to move to them',
    license='MIT',
    entry_points={'console_scripts': [
        'go_pose = arm_poses.go_pose:main',
        'save_pose = arm_poses.save_pose:main',
        'demo = arm_poses.demo:main']},
)
