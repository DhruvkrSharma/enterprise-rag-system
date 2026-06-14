#!/bin/bash

# Start the FastAPI backend in the background
echo "Starting FastAPI Backend..."
python3 main.py &

# Wait a few seconds for the backend to start up
sleep 5

# Start the Streamlit frontend on port 7860 (HF Spaces default port)
echo "Starting Streamlit UI..."
streamlit run ui.py --server.port 7860 --server.address 0.0.0.0
