# src/channel_reader.py - خواندن کانال بدون عضویت
import aiohttp
import asyncio
import re
import json
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import urljoin
import logging

class PublicChannelReader:
    """خواندن کانال‌های عمومی تلگرام"""
    
    def init(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.base_url = "https://t.me/s/"
        self.logger = logging.getLogger(name)
        
    async def initialize(self):
        """راه‌اندازی session"""
        if not self.session:
            self.session = aiohttp.ClientSession(
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate, br',
                },
                timeout=aiohttp.ClientTimeout(total=30)
            )
    
    async def get_channel_posts(self, username: str, limit: int = 5) -> List[Dict]:
        """گرفتن پست‌های کانال"""
        if not self.session:
            await self.initialize()
        
        url = f"{self.base_url}{username.replace('@', '')}"
        
        try:
            async with self.session.get(url) as response:
                if response.status != 200:
                    self.logger.warning(f"خطای HTTP {response.status} برای {username}")
                    return []
                
                html = await response.text()
                
                # پارس کردن پست‌ها
                posts = self._parse_html_posts(html, username)
                
                # محدود کردن تعداد
                return posts[:limit]
                
        except asyncio.TimeoutError:
            self.logger.warning(f"Timeout برای کانال {username}")
            return []
        except Exception as e:
            self.logger.error(f"خطا در دریافت از {username}: {e}")
            return []
    
    def _parse_html_posts(self, html: str, username: str) -> List[Dict]:
        """پارس کردن HTML و استخراج پست‌ها"""
        posts = []
        
        try:
            # الگوی اصلی برای پیدا کردن پست‌ها
            # این الگو پست‌های تلگرام را در صفحه وب پیدا می‌کند
            post_pattern = r'<div class="tgme_widget_message[^"]*"[^>]*>.*?</time>\s*</div>\s*</div>\s*</div>'
            
            post_matches = re.finditer(post_pattern, html, re.DOTALL)
            
            for match in post_matches:
                post_html = match.group(0)
                
                # استخراج اطلاعات از پست
                post_data = self._extract_post_data(post_html, username)
                
                if post_data:
                    posts.append(post_data)
        
        except Exception as e:
            self.logger.error(f"خطا در پارس HTML: {e}")
        
        # مرتب‌سازی بر اساس زمان (جدیدترین اول)
        posts.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
        
        return posts
    
    def _extract_post_data(self, post_html: str, username: str) -> Optional[Dict]:
        """استخراج اطلاعات از یک پست HTML"""
        try:
            # استخراج متن
            text_match = re.search(
                r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>',
                post_html, 
                re.DOTALL
            )
            
            text = ""
            if text_match:
                text = self._clean_html(text_match.group(1))
            
            # استخراج لینک عکس
            photo_match = re.search(
                r'background-image:url\(\'([^\']+)\'\)',
                post_html
            )
            photo_url = photo_match.group(1) if photo_match else None