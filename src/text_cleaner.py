# src/text_cleaner.py - پاک‌سازی متن
import re
from typing import Optional

class TextProcessor:
    """پردازش و پاک‌سازی متن"""
    
    def init(self):
        # الگوهای پاک‌سازی
        self.patterns = {
            'links': r'https?://\S+|www\.\S+',
            'mentions': r'@\w+',
            'hashtags': r'#\w+',
            'html_tags': r'<[^>]+>',
            'extra_spaces': r'\s+',
            'multiple_newlines': r'\n\s*\n',
        }
        
        # کلمات توقف فارسی
        self.persian_stopwords = {
            'و', 'در', 'به', 'از', 'که', 'این', 'با', 'را', 'برای', 'است',
            'را', 'اگر', 'اما', 'یا', 'هم', 'یکی', 'همه', 'هیچ', 'چون',
            'بر', 'تا', 'همچنین', 'ولی', 'بنابراین', 'زیرا', 'اگرچه'
        }
    
    def process(self, text: str, source: str = "", destination: str = "") -> str:
        """پردازش کامل متن"""
        if not text:
            return ""
        
        # ۱. پاک‌سازی اولیه
        cleaned = self._basic_clean(text)
        
        # ۲. حذف کلمات توقف (اختیاری)
        # cleaned = self._remove_stopwords(cleaned)
        
        # ۳. اضافه کردن اطلاعات منبع
        if source:
            cleaned = f"{cleaned}\n\n📰 @{source}"
        
        # ۴. اضافه کردن کانال مقصد
        if destination:
            cleaned = f"{cleaned}\n\n{destination}"
        
        return cleaned.strip()
    
    def _basic_clean(self, text: str) -> str:
        """پاک‌سازی اولیه متن"""
        # حذف لینک‌ها
        text = re.sub(self.patterns['links'], '', text)
        
        # حذف @مشن‌ها
        text = re.sub(self.patterns['mentions'], '', text)
        
        # حذف هشتگ‌ها
        text = re.sub(self.patterns['hashtags'], '', text)
        
        # حذف تگ‌های HTML
        text = re.sub(self.patterns['html_tags'], '', text)
        
        # حذف خطوط خالی متوالی
        text = re.sub(self.patterns['multiple_newlines'], '\n', text)
        
        # حذف فضاهای اضافی
        text = re.sub(self.patterns['extra_spaces'], ' ', text)
        
        return text.strip()
    
    def _remove_stopwords(self, text: str) -> str:
        """حذف کلمات توقف فارسی"""
        words = text.split()
        filtered = [w for w in words if w not in self.persian_stopwords]
        return ' '.join(filtered)
    
    def extract_main_content(self, text: str, max_length: int = 500) -> str:
        """استخراج محتوای اصلی از متن"""
        cleaned = self._basic_clean(text)
        
        # اگر متن خیلی طولانی است، خلاصه‌سازی
        if len(cleaned) > max_length:
            # برش به نزدیکترین جمله کامل
            sentences = re.split(r'[.!?۔؟]+', cleaned)
            result = ""
            for sentence in sentences:
                if len(result) + len(sentence) <= max_length:
                    result += sentence + '. '
                else:
                    break
            
            cleaned = result.strip()
        
        return cleaned
    
    def normalize_persian_text(self, text: str) -> str:
        """نرمال‌سازی متن فارسی"""
        # تبدیل ارقام فارسی به انگلیسی
        persian_digits = '۰۱۲۳۴۵۶۷۸۹'
        english_digits = '0123456789'
        
        for p, e in zip(persian_digits, english_digits):
            text = text.replace(p, e)
        
        # حذف علائم نگارشی اضافی
        text = re.sub(r'[^\u0600-\u06FF\s\d\.\,\?\!\(\)\:\-\–]', ' ', text)
        
        # یکسان‌سازی فاصله‌ها
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip().lower()