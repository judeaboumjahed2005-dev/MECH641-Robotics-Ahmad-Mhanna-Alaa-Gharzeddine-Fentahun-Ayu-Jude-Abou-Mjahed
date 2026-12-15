# snack_order - AI order page (Gemini)

Customer types an order ("2 granolas and 1 kitkat for table 3"), Gemini reads it,
and the complete order is published on /order as JSON:
{"items": [{"snack": "granola_bar", "qty": 2}, {"snack": "kitkat", "qty": 1}], "table": 3}

## Install (once)
pip install google-genai gradio "numpy<2"
echo 'export GEMINI_API_KEY=YOUR_OWN_KEY' >> ~/.bashrc && source ~/.bashrc
cd ~/ros2_ws/src && tar xzf ~/snack_order.tar.gz
cd ~/ros2_ws && colcon build --packages-select snack_order && source install/setup.bash

## Run
ros2 run snack_order order_web --share     # page: http://localhost:7860 + public gradio.live link
ros2 topic echo /order                     # second terminal: see the orders

Menu, limits, model: top of snack_order/llm_order.py
