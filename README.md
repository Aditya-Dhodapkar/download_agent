Intelligent Downloads Cleanup Agent

AI-powered Python agent that cleans up macOS Downloads using GPT-4 to parse time ranges and classify files.

Installation

conda create -n duplicate_downloads python=3.11 -y
conda activate duplicate_downloads
pip install -r requirements.txt
echo "OPENAI_API_KEY=your_key_here" > .env

Usage

python main.py
python main.py --time-range "last 30 days" --dry-run

Features

🧠 Natural language time parsing ("last 2 days", "since March 2024")
🔗 Duplicate detection using SHA256 hashing
🤖 GPT-4 powered file classification
🔒 Safe operation with user confirmation
🏃 Dry-run mode for testing

The agent scans files within your timeframe, detects duplicates, uses GPT to identify useless files, and asks for confirmation before deletion. 