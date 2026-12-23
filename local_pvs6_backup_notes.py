# OPTIONAL BACKUP COLLECTOR (LOCAL HOME WI-FI DIRECT TO PVS6 BUILD 61846)
# Only needed if you ever cancel SunStrong Cloud or SunStrong changes their cloud login.
# Requires Python + pypvs (`pip install pypvs`) on your Windows 11 PC while connected to home Wi-Fi.
# Firmware 61846 supports SunStrong's official local varserver API!

import asyncio
import os
import json
import urllib.request
from datetime import datetime, timezone

# Fill these in ONLY if you ever switch to local Wi-Fi polling:
PVS6_LOCAL_IP = "192.168.1.100"       # Your PVS6 IP address on your home router
PVS6_SERIAL_LAST5 = "ABCDE"           # Last 5 characters of your PVS6 serial number (local password)
SUPABASE_URL = "YOUR_SUPABASE_URL"
SUPABASE_SERVICE_KEY = "YOUR_SUPABASE_SERVICE_KEY"

print("This is an optional local Wi-Fi backup script for PVS6 firmware 61846.")
print("Your primary cloud collector (collector.py) runs 100% free in GitHub Actions!")
