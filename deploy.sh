#!/bin/bash
# VPS Deployment Script for Vivu Bot
echo "🚀 Starting Vivu Bot Deployment..."

# Update and install dependencies
sudo apt update && sudo apt install -y python3 python3-pip mongodb

# Install python requirements
pip3 install -r requirements.txt

# Instructions for MongoDB
echo "⚠️ Make sure MONGO_URI is set in your environment variables!"
echo "Usage: BOT_TOKEN='xxx' MONGO_URI='xxx' OWNER_ID='xxx' python3 Vivu.py"

echo "✅ Setup complete. Use 'python3 Vivu.py' to run."
