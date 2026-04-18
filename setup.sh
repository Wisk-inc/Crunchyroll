#!/bin/bash

# 1. Run termux-setup-storage
echo "Setting up storage..."
termux-setup-storage

# 2. Update and upgrade
echo "Updating packages..."
pkg update -y && pkg upgrade -y

# 3. Install dependencies
echo "Installing dependencies..."
pkg install python ffmpeg curl git binutils unzip -y

# 4. Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# 5. Install requirements
echo "Installing python requirements..."
pip install -r requirements.txt

# 6. Bento4 (mp4decrypt) Note for ARM64
echo "Checking for Bento4 (mp4decrypt)..."
if ! command -v mp4decrypt &> /dev/null
then
    echo "⚠️  mp4decrypt not found."
    echo "   On Termux (ARM64), you may need to install it manually."
    echo "   Try: pkg install bento4 (if available in your repos)"
    echo "   Or download ARM64 binaries if available, or compile from source."
fi

# 7. Create directories
echo "Creating directories..."
mkdir -p ~/crunchyroll-dl/widevine
mkdir -p ~/crunchyroll-dl/logs
mkdir -p /sdcard/Download/Crunchyroll

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Place your CDM files in:"
echo "   ~/crunchyroll-dl/widevine/"
echo "   • client_id.bin"
echo "   • private_key.pem"
echo ""
echo "2. Run the downloader:"
echo "   python crunchyroll-dl.py"
