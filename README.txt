22 GOVERNORS (8.70 kW) SOLAR MONITOR & 15-MINUTE RECORDER
=========================================================
Pre-configured for:
- Home Name: 22 Governors
- System Size: 8.70 kW
- PVS6 Firmware: Build 61846
- Utility Plan: 23.60 cents/kWh ($0.2360) + $9.62/month fixed charge, 1-for-1 kWh Net Metering Credits

FILES INCLUDED IN THIS ZIP:
1. supabase_setup.sql                  -> Paste into Supabase SQL Editor to create your database tables
2. collector.py                        -> Runs every 15 minutes in GitHub Actions to record live SunStrong data
3. .github/workflows/collect_solar.yml -> Free cloud schedule (every 15 minutes, 24/7)
4. index.html, manifest.json, sw.js    -> Your iPhone + Windows 11 App (with 1-click Yearly PDF Report)
5. local_pvs6_backup_notes.py          -> Notes on your PVS6 firmware 61846 local Wi-Fi backup capability

TIP: Double-click `index.html` on your Windows 11 computer right now to preview the dashboard and test downloading a Yearly PDF Report!
