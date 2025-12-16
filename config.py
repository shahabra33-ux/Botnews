# config.py - تنظیمات اصلی
import os
from datetime import datetime

# تنظیمات تلگرام
BOT_TOKEN = os.getenv("BOT_TOKEN", "8212564063:AAHRS3qHgSGvHdFNNMXI9lQvML3tdTiDDR8")
DESTINATION_CHANNEL = os.getenv("DEST_CHANNEL", "@shahabraee_bot")

# کانال‌های منبع عمومی
SOURCE_CHANNELS = [
    "sportfars", 
    "TasnimSport"

]

# تنظیمات AI
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.75"))
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))  # ثانیه

# تنظیمات پرفورمنس
MAX_POSTS_PER_CHANNEL = 5
MAX_CACHE_SIZE = 1000
LOG_LEVEL = "INFO"

# مسیرهای فایل
LOG_FILE = f"logs/bot_{datetime.now().strftime('%Y%m%d')}.log"

# کلمات کلیدی فیلتر (اخبار غیرمرتبط)
FILTER_KEYWORDS = [
    "نظرسنجی" , "قرعه کشی", "جشنواره",
    "poll", "contest", "giveaway"
]