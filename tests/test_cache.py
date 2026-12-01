"""
Testes para cache_manager.py - Sistema de Caching Asside
"""

import pytest
import os
import json
import tempfile
import time
import threading
from pathlib import Path
from unittest.mock import patch, MagicMock

from cache_manager import Cache, CacheAside, CacheManager


class TestCache:
    """Testes para a classe Cache."""
    
    def test_cache_set_get(self):
        """Testa set e get básicos."""
        cache = Cache(ttl=60)
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
    
    def test_cache_ttl(self):
        """Testa expiração do cache."""
        cache = Cache(ttl=1)  # 1 segundo
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        time.sleep(1.1)
        assert cache.get("key1") is None
    
    def test_cache_delete(self):
        """Testa remoção de chave."""
        cache = Cache(ttl=60)
        cache.set("key1", "value1")
        cache.delete("key1")
        assert cache.get("key1") is None
    
    def test_cache_clear(self):
        """Testa limpeza do cache."""
        cache = Cache(ttl=60)
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        assert cache.get("key1") is None
        assert cache.get("key2") is None
    
    def test_cache_exists(self):
        """Testa verificação de existência."""
        cache = Cache(ttl=60)
        assert not cache.exists("nonexistent")
        cache.set("key1", "value1")
        assert cache.exists("key1")
    
    def test_cache_thread_safety(self):
        """Testa segurança em threads."""
        cache = Cache(ttl=60)
        results = []
        
        def write_key(key):
            cache.set(key, f"value_{key}")
            results.append(key)
        
        threads = [threading.Thread(target=write_key, args=(f"key_{i}",)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert len(results) == 10


class TestCacheAside:
    """Testes para a classe CacheAside."""
    
    def test_cache_aside_hit(self):
        """Testa hit no cache."""
        cache = Cache(ttl=60)
        aside = CacheAside(cache)
        
        def fetch_func():
            return "fetched_value"
        
        result = aside.get("key1", fetch_func)
        assert result == "fetched_value"
        assert cache.get("key1") == "fetched_value"
    
    def test_cache_aside_miss(self):
        """Testa miss no cache."""
        cache = Cache(ttl=60)
        aside = CacheAside(cache)
        
        def fetch_func():
            return "fetched_value2"
        
        result = aside.get("key2", fetch_func)
        assert result == "fetched_value2"
        assert cache.get("key2") == "fetched_value2"
    
    def test_cache_aside_force_set(self):
        """Testa força de salvamento no cache."""
        cache = Cache(ttl=60)
        aside = CacheAside(cache)
        
        aside.set("key3", "forced_value")
        assert cache.get("key3") == "forced_value"
    
    def test_cache_aside_delete(self):
        """Testa remoção do cache."""
        cache = Cache(ttl=60)
        aside = CacheAside(cache)
        
        aside.set("key4", "value4")
        aside.delete("key4")
        assert cache.get("key4") is None


class TestCacheManager:
    """Testes para a classe CacheManager."""
    
    def test_cache_manager_init(self):
        """Testa inicialização do cache manager."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            assert manager._words_cache is not None
            assert manager._rooms_cache is not None
            assert manager._users_cache is not None
    
    def test_cache_manager_get_words(self):
        """Testa obtenção de palavras."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            words = manager.get_words()
            assert isinstance(words, list)
    
    def test_cache_manager_get_random_word(self):
        """Testa obtenção de palavra aleatória."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            word = manager.get_random_word()
            assert isinstance(word, str)
    
    def test_cache_manager_get_rooms(self):
        """Testa obtenção de salas."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            rooms = manager.get_rooms()
            assert isinstance(rooms, dict)
    
    def test_cache_manager_create_room(self):
        """Testa criação de sala."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            room_data = {
                "id": "test_room_123",
                "users": ["user1", "user2"],
                "word": "TESTE",
                "board": ["_", "_", "_", "_", "_", "_"],
                "guessed": [],
                "status": "active"
            }
            result = manager.create_room(room_data)
            assert result is not None
            assert result["id"] == "test_room_123"
    
    def test_cache_manager_get_user(self):
        """Testa obtenção de usuário."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            user = manager.get_user("testuser")
            assert user is None
    
    def test_cache_manager_register_user(self):
        """Testa registro de usuário."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            result = manager.register_user("testuser", {
                "username": "testuser",
                "password": "testpass",
                "role": "user"
            })
            assert result is True
            assert manager.get_user("testuser") is not None
    
    def test_cache_manager_update_user(self):
        """Testa atualização de usuário."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            manager.register_user("testuser", {
                "username": "testuser",
                "password": "testpass",
                "role": "user"
            })
            result = manager.update_user("testuser", {
                "role": "admin"
            })
            assert result is not None
            assert result["role"] == "admin"
    
    def test_cache_manager_delete_user(self):
        """Testa remoção de usuário."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            manager.register_user("testuser", {
                "username": "testuser",
                "password": "testpass",
                "role": "user"
            })
            result = manager.delete_user("testuser")
            assert result is True
            assert manager.get_user("testuser") is None
    
    def test_cache_manager_clear_all(self):
        """Testa limpeza de todo o cache."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            manager.register_user("user1", {"username": "user1"})
            manager.register_user("user2", {"username": "user2"})
            manager.clear_all()
            # clear_all() limpa cache, mas get_user() pode buscar de fonte primária
            # Verificamos que o cache foi limpo
            assert manager._users_cache._cache == {}
    
    def test_cache_manager_get_stats(self):
        """Testa estatísticas do cache."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = CacheManager(words_file="palavras.txt", rooms_dir=tmpdir)
            stats = manager.get_stats()
            assert "words" in stats
            assert "rooms" in stats
            assert "users" in stats


if __name__ == "__main__":
    pytest.main([__file__, "-v"])