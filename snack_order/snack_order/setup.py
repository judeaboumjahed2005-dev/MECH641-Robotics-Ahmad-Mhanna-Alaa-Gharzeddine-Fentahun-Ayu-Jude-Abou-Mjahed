from setuptools import setup
package_name = 'snack_order'
setup(
    name=package_name, version='0.1.0', packages=[package_name],
    data_files=[('share/ament_index/resource_index/packages', ['resource/' + package_name]),
                ('share/' + package_name, ['package.xml'])],
    install_requires=['setuptools'], zip_safe=True,
    maintainer='team', maintainer_email='none@example.com',
    description='AI (Gemini) order page for the robot snack bar', license='MIT',
    entry_points={'console_scripts': ['order_web = snack_order.order_web:main']},
)
