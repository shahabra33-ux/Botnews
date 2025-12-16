# src/telegram_poster.py - ارسال به تلگرام
import asyncio
import aiohttp
import io
from typing import Optional, Dict
from telegram import Bot
from telegram.error import TelegramError
import logging

class TelegramMediaPoster:
    """ارسال محتوای چندرسانه‌ای به تلگرام"""
    
    def init(self, bot_token: str, destination_channel: str):
        self.bot_token = bot_token
        self.destination = destination_channel
        self.bot: Optional[Bot] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.logger = logging.getLogger(name)
        
    async def initialize(self):
        """راه‌اندازی بات تلگرام"""
        try:
            self.bot = Bot(token=self.bot_token)
            self.session = aiohttp.ClientSession()
            
            # تست اتصال
            me = await self.bot.get_me()
            self.logger.info(f"✅ بات تلگرام متصل: @{me.username}")
            
            # تست کانال مقصد
            try:
                chat = await self.bot.get_chat(self.destination)
                self.logger.info(f"📍 کانال مقصد: {chat.title}")
            except TelegramError as e:
                self.logger.error(f"❌ دسترسی به کانال: {e}")
                raise
            
        except Exception as e:
            self.logger.error(f"❌ خطا در راه‌اندازی بات: {e}")
            raise
    
    async def send_post(self, post: Dict, text: str = "", source: str = "") -> bool:
        """ارسال یک پست به تلگرام"""
        try:
            # آماده‌سازی متن نهایی
            caption = self._prepare_caption(text, post.get('text', ''), source)
            
            # ارسال بر اساس نوع محتوا
            if post.get('photo_url'):
                return await self._send_photo(
                    post['photo_url'], 
                    caption
                )
            elif post.get('video_url'):
                return await self._send_video(
                    post['video_url'], 
                    caption
                )
            else:
                return await self._send_text(caption)
                
        except Exception as e:
            self.logger.error(f"❌ خطا در ارسال پست: {e}")
            return False
    
    def _prepare_caption(self, processed_text: str, original_text: str, source: str) -> str:
        """آماده‌سازی کپشن برای پست"""
        # استفاده از متن پردازش شده یا اصلی
        text = processed_text if processed_text else original_text
        
        # اضافه کردن منبع
        if source:
            text = f"{text}\n\n📰 @{source}"
        
        # اضافه کردن کانال مقصد
        text = f"{text}\n\n{self.destination}"
        
        # محدودیت طول تلگرام
        return text[:1024]  # محدودیت کپشن تلگرام
    
    async def _send_photo(self, photo_url: str, caption: str) -> bool:
        """ارسال عکس"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # دانلود عکس
            async with self.session.get(photo_url) as response:
                if response.status != 200:
                    return False
                
                photo_data = await response.read()
            
            # ارسال به تلگرام
            await self.bot.send_photo(
                chat_id=self.destination,
                photo=io.BytesIO(photo_data),
                caption=caption
            )
            
            self.logger.info(f"📸 عکس ارسال شد")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ خطا در ارسال عکس: {e}")
            return False
    
    async def _send_video(self, video_url: str, caption: str) -> bool:
        """ارسال ویدیو"""
        try:
            # برای ویدیوها معمولاً فقط لینک می‌فرستیم
            # چون دانلود ویدیو سنگین است
    message = f"{caption}\n\n🎬 ویدیو: {video_url}"
            
            await self.bot.send_message(
                chat_id=self.destination,
                text=message[:4000],
                disable_web_page_preview=True
            )
            
            self.logger.info(f"🎬 لینک ویدیو ارسال شد")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ خطا در ارسال ویدیو: {e}")
            return False
    
    async def _send_text(self, text: str) -> bool:
        """ارسال متن"""
        try:
            await self.bot.send_message(
                chat_id=self.destination,
                text=text,
                disable_web_page_preview=True
            )
            
            self.logger.info(f"📝 متن ارسال شد")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ خطا در ارسال متن: {e}")
            return False
    
    async def close(self):
        """بستن منابع"""
        try:
            if self.session:
                await self.session.close()
        except Exception as e:
            self.logger.error(f"خطا در بستن session: {e}")
    
    def del(self):
        """دستکتور - اصلاح شده"""
        if self.session and not self.session.closed:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(self.close())
                else:
                    loop.run_until_complete(self.close())
            except:
                pass