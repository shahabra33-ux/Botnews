# main.py - فایل اجرای اصلی
import asyncio
import logging
import sys
from datetime import datetime
import signal

# اضافه کردن مسیر src
sys.path.append('./src')

from config import *
from src.channel_reader import PublicChannelReader
from src.ai_detector import AINewsDetector
from src.telegram_poster import TelegramMediaPoster
from src.text_cleaner import TextProcessor

class SmartNewsBot:
    """کلاس اصلی بات"""
    
    def init(self):
        # راه‌اندازی logging
        self._setup_logging()
        
        # کامپوننت‌ها
        self.reader = PublicChannelReader()
        self.ai_detector = AINewsDetector(SIMILARITY_THRESHOLD)
        self.poster = TelegramMediaPoster(BOT_TOKEN, DESTINATION_CHANNEL)
        self.text_processor = TextProcessor()
        
        # وضعیت
        self.running = True
        self.stats = {
            "channels_checked": 0,
            "posts_found": 0,
            "posts_published": 0,
            "duplicates_filtered": 0,
            "errors": 0,
            "start_time": datetime.now()
        }
        
        # ثبت signal handler
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("🤖 بات خبرخوان هوشمند راه‌اندازی شد")
        self._print_banner()
    
    def _setup_logging(self):
        """تنظیم سیستم logging"""
        logging.basicConfig(
            level=getattr(logging, LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(LOG_FILE, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(name)
    
    def _print_banner(self):
        """نمایش بنر شروع"""
        print("\n" + "="*70)
        print("🎯 SMART NEWS BOT - نسخه نهایی")
        print("="*70)
        print(f"📍 کانال مقصد: {DESTINATION_CHANNEL}")
        print(f"📡 کانال‌های منبع: {len(SOURCE_CHANNELS)} کانال")
        print(f"🧠 حساسیت AI: {SIMILARITY_THRESHOLD}")
        print(f"⏰ بازه بررسی: هر {CHECK_INTERVAL} ثانیه")
        print("="*70)
        print("✅ بدون نیاز به عضویت در کانال‌های منبع")
        print("✅ قابلیت خواندن متن، عکس و ویدیو")
        print("✅ هوش مصنوعی تشخیص اخبار تکراری")
        print("✅ پاک‌سازی خودکار متن")
        print("="*70 + "\n")
    
    def _signal_handler(self, signum, frame):
        """مدیریت سیگنال‌های توقف"""
        self.logger.info("📩 دریافت سیگنال توقف...")
        self.running = False
    
    async def start(self):
        """شروع اصلی بات"""
        try:
            # راه‌اندازی کامپوننت‌ها
            await self.reader.initialize()
            await self.poster.initialize()
            
            self.logger.info("✅ تمام کامپوننت‌ها راه‌اندازی شدند")
            
            # حلقه اصلی
            while self.running:
                try:
                    await self._check_all_channels()
                    self._log_stats()
                    
                    # انتظار برای چک بعدی
                    for i in range(CHECK_INTERVAL):
                        if not self.running:
                            break
                        await asyncio.sleep(1)
                        
                except Exception as e:
                    self.stats["errors"] += 1
                    self.logger.error(f"خطا در حلقه اصلی: {e}")
                    await asyncio.sleep(30)
                    
        except KeyboardInterrupt:
            self.logger.info("توقف توسط کاربر")
        except Exception as e:
            self.logger.error(f"خطای غیرمنتظره: {e}")
        finally:
            await self.shutdown()
    
    async def _check_all_channels(self):
        """بررسی تمام کانال‌های منبع"""
        self.logger.info(f"🔍 شروع بررسی {len(SOURCE_CHANNELS)} کانال...")

        for channel in SOURCE_CHANNELS:
            if not self.running:
                break
                
            try:
                self.stats["channels_checked"] += 1
                
                # خواندن پست‌های جدید
                posts = await self.reader.get_channel_posts(
                    channel, 
                    limit=MAX_POSTS_PER_CHANNEL
                )
                
                if not posts:
                    continue
                
                self.stats["posts_found"] += len(posts)
                
                # پردازش هر پست
                for post in posts:
                    if not self.running:
                        break
                    
                    await self._process_post(post, channel)
                    
                # تأخیر بین کانال‌ها
                await asyncio.sleep(2)
                
            except Exception as e:
                self.logger.error(f"خطا در کانال @{channel}: {e}")
                await asyncio.sleep(5)
    
    async def _process_post(self, post: dict, source_channel: str):
        """پردازش یک پست"""
        try:
            # فیلتر پست‌های غیرخبری
            if self._should_filter_post(post):
                return
            
            # پردازش متن
            processed_text = self.text_processor.process(
                post.get('text', ''),
                source_channel,
                DESTINATION_CHANNEL
            )
            
            if not processed_text and not post.get('has_media'):
                return
            
            # بررسی تکراری بودن با AI
            is_duplicate, similarity = self.ai_detector.check_duplicate(
                processed_text or post.get('text', '')
            )
            
            if is_duplicate:
                self.stats["duplicates_filtered"] += 1
                self.logger.info(
                    f"🚫 تکراری از @{source_channel} "
                    f"(تشابه: {similarity:.1%})"
                )
                return
            
            # ارسال به تلگرام
            success = await self.poster.send_post(
                post=post,
                text=processed_text,
                source=source_channel
            )
            
            if success:
                self.stats["posts_published"] += 1
                self.logger.info(f"✅ ارسال از @{source_channel}")
                
                # تأخیر بین ارسال پست‌ها
                await asyncio.sleep(1)
                
        except Exception as e:
            self.logger.error(f"خطا در پردازش پست: {e}")
    
    def _should_filter_post(self, post: dict) -> bool:
        """فیلتر پست‌های غیرمرتبط"""
        text = post.get('text', '').lower()
        
        # فیلتر بر اساس کلمات کلیدی
        for keyword in FILTER_KEYWORDS:
            if keyword in text:
                return True
        
        # فیلتر پست‌های کوتاه
        if post.get('is_text_only') and len(text) < 20:
            return True
        
        return False
    
    def _log_stats(self):
        """ثبت آمار اجرا"""
        runtime = datetime.now() - self.stats["start_time"]
        hours = runtime.seconds // 3600
        minutes = (runtime.seconds % 3600) // 60
        
        stats_msg = (
            f"\n📊 آمار اجرا ({hours:02d}:{minutes:02d}):\n"
            f"   📡 کانال‌های بررسی شده: {self.stats['channels_checked']}\n"
            f"   📝 پست‌های یافت شده: {self.stats['posts_found']}\n"
            f"   📤 پست‌های ارسال شده: {self.stats['posts_published']}\n"
            f"   🔄 تکراری‌های فیلتر شده: {self.stats['duplicates_filtered']}\n"
            f"   ⚠️ خطاها: {self.stats['errors']}\n"
        )
        
        self.logger.info(stats_msg)
    
    async def shutdown(self):
        """خاموش کردن تمیز بات"""

        self.logger.info("🛑 در حال خاموش کردن بات...")
        
        try:
            await self.reader.close()
            await self.poster.close()
        except Exception as e:
            self.logger.error(f"خطا در shutdown: {e}")
        
        # نمایش آمار نهایی
        self._log_stats()
        self.logger.info("👋 بات متوقف شد")

async def main():
    """تابع اصلی اجرا"""
    bot = SmartNewsBot()
    await bot.start()

if name == "main":
    # ایجاد پوشه logs اگر وجود ندارد
    import os
    os.makedirs('logs', exist_ok=True)
    
    # اجرای بات
    asyncio.run(main())