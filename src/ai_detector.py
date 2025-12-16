# src/ai_detector.py - هوش مصنوعی تشخیص تکراری
import hashlib
import numpy as np
from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import deque
import pickle
import os

class AINewsDetector:
    """سیستم هوش مصنوعی تشخیص اخبار تکراری"""
    
    def init(self, threshold: float = 0.75):
        self.threshold = threshold
        
        # کش حافظه
        self.news_cache = deque(maxlen=1000)
        self.embeddings_cache = {}
        
        # مدل‌های AI
        self._setup_models()
        
        # مسیر ذخیره cache
        self.cache_file = "news_cache.pkl"
        self._load_cache()
    
    def _setup_models(self):
        """راه‌اندازی مدل‌های AI"""
        try:
            # استفاده از Sentence Transformers برای embeddings
            from sentence_transformers import SentenceTransformer
            self.embedding_model = SentenceTransformer(
                'paraphrase-multilingual-MiniLM-L12-v2'
            )
            self.use_ai = True
        except ImportError:
            # fallback به روش ساده
            self.use_ai = False
            print("⚠️ استفاده از روش ساده برای تشخیص تکراری")
    
    def check_duplicate(self, text: str) -> Tuple[bool, float]:
        """بررسی تکراری بودن متن"""
        if not text or len(text.strip()) < 20:
            return False, 0.0
        
        # نرمال‌سازی متن
        normalized = self._normalize_text(text)
        
        # ایجاد fingerprint
        text_hash = self._create_fingerprint(normalized)
        
        # بررسی سریع با hash
        for cached in self.news_cache:
            if cached['hash'] == text_hash:
                return True, 1.0
        
        # بررسی با AI
        max_similarity = 0.0
        
        if self.use_ai:
            # تولید embedding
            new_embedding = self._get_embedding(normalized)
            
            # مقایسه با اخبار قبلی
            for cached in list(self.news_cache)[-100:]:
                if 'embedding' in cached:
                    similarity = self._cosine_similarity(
                        new_embedding, 
                        cached['embedding']
                    )
                    max_similarity = max(max_similarity, similarity)
        
        # بررسی با روش keyword-based
        if max_similarity < self.threshold:
            keywords = self._extract_keywords(normalized)
            for cached in list(self.news_cache)[-50:]:
                if 'keywords' in cached:
                    keyword_sim = self._keyword_similarity(
                        keywords, 
                        cached['keywords']
                    )
                    max_similarity = max(max_similarity, keyword_sim * 0.8)
        
        is_duplicate = max_similarity >= self.threshold
        
        # ذخیره اگر تکراری نبود
        if not is_duplicate:
            news_item = {
                'text': text,
                'normalized': normalized,
                'hash': text_hash,
                'time': datetime.now(),
                'keywords': self._extract_keywords(normalized)
            }
            
            if self.use_ai:
                news_item['embedding'] = self._get_embedding(normalized)
            
            self.news_cache.append(news_item)
            self._save_cache()
        
        return is_duplicate, max_similarity
    
    def _normalize_text(self, text: str) -> str:
        """نرمال‌سازی متن فارسی"""
        import re
        
        # حذف علائم نگارشی و فضاهای اضافی
        text = re.sub(r'[^\u0600-\u06FF\s\d]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip().lower()
    
    def _create_fingerprint(self, text: str) -> str:
        """ایجاد fingerprint برای متن"""
        # استفاده از کلمات کلیدی برای ایجاد hash

        words = text.split()
        if len(words) > 10:
            important_words = sorted(set(words))[:10]
        else:
            important_words = sorted(set(words))
        
        fingerprint = ' '.join(important_words)
        return hashlib.md5(fingerprint.encode()).hexdigest()
    
    def _extract_keywords(self, text: str) -> List[str]:
        """استخراج کلمات کلیدی فارسی"""
        import re
        from collections import Counter
        
        # کلمات توقف فارسی
        stopwords = {
            'و', 'در', 'به', 'از', 'که', 'این', 'با', 'را', 'برای', 'است',
            'را', 'اگر', 'اما', 'یا', 'هم', 'یکی', 'همه', 'هیچ', 'چون'
        }
        
        # استخراج کلمات فارسی
        words = re.findall(r'[\u0600-\u06FF]{3,}', text)
        
        # حذف stopwords
        filtered = [w for w in words if w not in stopwords]
        
        # انتخاب پرتکرارترین‌ها
        if filtered:
            word_counts = Counter(filtered)
            return [word for word, _ in word_counts.most_common(10)]
        
        return []
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """تولید embedding برای متن"""
        if not self.use_ai:
            return np.zeros(10)
        
        # استفاده از کش
        text_hash = hashlib.md5(text.encode()).hexdigest()
        if text_hash in self.embeddings_cache:
            return self.embeddings_cache[text_hash]
        
        # تولید embedding جدید
        embedding = self.embedding_model.encode(text)
        self.embeddings_cache[text_hash] = embedding
        
        # مدیریت سایز کش
        if len(self.embeddings_cache) > 1000:
            # حذف قدیمی‌ترین‌ها
            keys = list(self.embeddings_cache.keys())
            for key in keys[:-500]:
                del self.embeddings_cache[key]
        
        return embedding
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """محاسبه cosine similarity"""
        if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
            return 0.0
        
        dot_product = np.dot(vec1, vec2)
        norm_product = np.linalg.norm(vec1) * np.linalg.norm(vec2)
        
        return dot_product / norm_product
    
    def _keyword_similarity(self, keywords1: List[str], keywords2: List[str]) -> float:
        """محاسبه تشابه کلمات کلیدی"""
        set1 = set(keywords1)
        set2 = set(keywords2)
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def _save_cache(self):
        """ذخیره cache در فایل"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(list(self.news_cache), f)
        except Exception as e:
            print(f"خطا در ذخیره cache: {e}")
    
    def _load_cache(self):
        """بارگذاری cache از فایل"""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                    self.news_cache = deque(cached_data, maxlen=1000)
        except Exception as e:
            print(f"خطا در بارگذاری cache: {e}")
    
    def cleanup_old_entries(self, hours: int = 24):
        """پاک‌سازی ورودی‌های قدیمی"""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        new_cache = deque(maxlen=1000)
        for item in self.news_cache:
            if item['time'] > cutoff:
                new_cache.append(item)
        
        self.news_cache = new_cache
        self._save_cache()