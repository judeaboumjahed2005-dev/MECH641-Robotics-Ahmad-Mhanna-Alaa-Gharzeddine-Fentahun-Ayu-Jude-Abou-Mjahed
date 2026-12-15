"""Robot Snack Bar order page. Run: ros2 run snack_order order_web --share"""
import json, sys
import gradio as gr
import rclpy
from std_msgs.msg import String
from snack_order.llm_order import ask_gemini, check
rclpy.init()
node = rclpy.create_node('order_web')
pub = node.create_publisher(String, '/order', 10)


def text(c):
    if isinstance(c, list):
        return ' '.join(p.get('text', '') if isinstance(p, dict) else str(p) for p in c)
    return c if isinstance(c, str) else str(c)


def chat(message, history):
    msgs = [{'role': m['role'], 'content': text(m['content'])} for m in history]
    msgs.append({'role': 'user', 'content': text(message)})
    try:
        order, reply = check(ask_gemini(msgs))
    except Exception as e:
        print('Gemini error:', e, flush=True)
        return 'Sorry, the order service is down. Please try again.'
    if order:
        pub.publish(String(data=json.dumps(order)))
        print('ORDER:', order, flush=True)
        items = ', '.join(f"{i['qty']} {i['snack']}" for i in order['items'])
        reply += f"\n\nOrder sent to the robot: {items} -> table {order['table']}."
    return reply


def main():
    gr.ChatInterface(chat, title='Robot Snack Bar',
        description='Menu: KitKat, Twix, Mars, granola bar. Say what you want and your table number.',
        examples=['2 granolas and 1 kitkat for table 3', 'a twix please']
    ).launch(server_name='0.0.0.0', server_port=7860, share='--share' in sys.argv)


if __name__ == '__main__':
    main()
