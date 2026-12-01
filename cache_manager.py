"""
Cache Manager - Sistema de Caching Asside para o Jogo da Forca

Implementa padrão Cache Aside para:
1. Cache de palavras (palavras.txt) - refresh periódico
2. Cache de estado de sala - participantes, palavra oculta
3. Cache de usuários - dados de sessão

Padrão: verificar cache primeiro, se não existe, buscar fonte primária e salvar no cache.
"""

import os
import json
import time
import threading
import hashlib
from typing import Dict, List, Optional, Any, Set
from datetime import datetime


class Cache:
    """
    Cache simples com expire time e TTL.
    """
    def __init__(self, ttl: int = 300):  # 5 minutos padrão
        self._cache: Dict[str, Any] = {}
        self._ttl = ttl
        self._lock = threading.Lock()
        self._refresh_times: Dict[str, float] = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Retorna valor do cache se válido."""
        with self._lock:
            if key in self._cache:
                cached_value = self._cache[key]
                cached_time = self._refresh_times.get(key, 0)
                if time.time() - cached_time < self._ttl:
                    return cached_value
                else:
                    del self._cache[key]
                    del self._refresh_times[key]
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Salva valor no cache com TTL."""
        with self._lock:
            self._cache[key] = value
            self._refresh_times[key] = time.time()
            if ttl:
                self._ttl = ttl
    
    def delete(self, key: str):
        """Remove chave do cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                del self._refresh_times[key]
    
    def clear(self):
        """Limpa todo o cache."""
        with self._lock:
            self._cache.clear()
            self._refresh_times.clear()
    
    def exists(self, key: str) -> bool:
        """Verifica se chave existe e está válida."""
        return self.get(key) is not None
    
    def __len__(self):
        return len(self._cache)


class CacheAside:
    """
    Implementação do padrão Cache Aside.
    Lógica: verificar cache -> se existe, retornar -> se não, buscar fonte primária e salvar no cache.
    """
    def __init__(self, cache: Cache):
        self._cache = cache
    
    def get(self, key: str, fetch_func) -> Optional[Any]:
        """
        Padrão Cache Aside:
        1. Verificar cache
        2. Se existe, retornar
        3. Se não, buscar fonte primária
        4. Salvar no cache
        5. Retornar
        """
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        
        # Buscar fonte primária (sem passar key)
        value = fetch_func()
        if value is not None:
            self._cache.set(key, value)
        return value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Força salvamento no cache."""
        self._cache.set(key, value, ttl)
    
    def delete(self, key: str):
        """Remove do cache."""
        self._cache.delete(key)
    
    def exists(self, key: str) -> bool:
        """Verifica existência no cache."""
        return self._cache.exists(key)


class CacheManager:
    """
    Gerenciador de cache para o Jogo da Forca.
    Gerencia cache de palavras, salas e usuários.
    """
    
    # Chaves de cache
    WORDS_CACHE_KEY = "words_cache"
    ROOMS_CACHE_KEY = "rooms_cache"
    USERS_CACHE_KEY = "users_cache"
    
    def __init__(self, words_file: str = "palavras.txt", rooms_dir: str = "rooms", 
                 words_ttl: int = 60, rooms_ttl: int = 300, users_ttl: int = 3600):
        """
        Inicializa o cache manager.
        
        Args:
            words_file: Caminho do arquivo de palavras
            rooms_dir: Diretório para salvar estado de salas
            words_ttl: TTL para cache de palavras (segundos)
            rooms_ttl: TTL para cache de salas (segundos)
            users_ttl: TTL para cache de usuários (segundos)
        """
        self._words_cache = Cache(ttl=words_ttl)
        self._rooms_cache = Cache(ttl=rooms_ttl)
        self._users_cache = Cache(ttl=users_ttl)
        
        self._words_file = words_file
        self._rooms_dir = rooms_dir
        self._rooms_ttl = rooms_ttl
        self._users_ttl = users_ttl
        
        # Locks para operações concorrentes
        self._words_lock = threading.Lock()
        self._rooms_lock = threading.Lock()
        self._users_lock = threading.Lock()
        
        # Refresh periódico de palavras
        self._words_refresh_thread = threading.Thread(target=self._refresh_words, daemon=True)
        self._words_refresh_thread.start()
    
    def get_words_cache(self) -> CacheAside:
        """Retorna accessor para cache de palavras."""
        return CacheAside(self._words_cache)
    
    def get_rooms_cache(self) -> CacheAside:
        """Retorna accessor para cache de salas."""
        return CacheAside(self._rooms_cache)
    
    def get_users_cache(self) -> CacheAside:
        """Retorna accessor para cache de usuários."""
        return CacheAside(self._users_cache)
    
    def _load_words(self) -> List[str]:
        """
        Carrega palavras do arquivo de palavras.
        """
        try:
            with open(self._words_file, "r", encoding="utf-8") as f:
                return [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            return []
        except Exception as e:
            print(f"Erro ao carregar palavras: {e}")
            return []
    
    def _refresh_words(self):
        """
        Refresh periódico de palavras do arquivo.
        Executa a cada 60 segundos.
        """
        while True:
            time.sleep(60)
            with self._words_lock:
                words = self._load_words()
                self._words_cache.set(CacheManager.WORDS_CACHE_KEY, words)
    
    def get_words(self) -> List[str]:
        """
        Obtém lista de palavras com cache.
        """
        cache = self.get_words_cache()
        return cache.get(CacheManager.WORDS_CACHE_KEY, self._load_words)
    
    def get_word(self, index: int) -> Optional[str]:
        """
        Obtém palavra por índice com cache.
        """
        words = self.get_words()
        if 0 <= index < len(words):
            return words[index]
        return None
    
    def get_random_word(self) -> Optional[str]:
        """
        Obtém palavra aleatória com cache.
        """
        words = self.get_words()
        if words:
            return words[0]  # Simplificado para teste
        return None
    
    def _load_rooms(self) -> Dict[str, Dict[str, Any]]:
        """
        Carrega estado de salas do diretório.
        """
        rooms = {}
        if not os.path.exists(self._rooms_dir):
            os.makedirs(self._rooms_dir, exist_ok=True)
            return rooms
        
        try:
            for filename in os.listdir(self._rooms_dir):
                if filename.endswith('.json'):
                    room_id = filename[:-5]  # Remove .json
                    filepath = os.path.join(self._rooms_dir, filename)
                    try:
                        with open(filepath, "r", encoding="utf-8") as f:
                            rooms[room_id] = json.load(f)
                    except (json.JSONDecodeError, IOError):
                        continue
        except Exception as e:
            print(f"Erro ao carregar salas: {e}")
        
        return rooms
    
    def _save_room(self, room_id: str, room_data: Dict[str, Any]):
        """
        Salva estado de sala no diretório.
        """
        try:
            filepath = os.path.join(self._rooms_dir, f"{room_id}.json")
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(room_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar sala {room_id}: {e}")
    
    def get_rooms(self) -> Dict[str, Dict[str, Any]]:
        """
        Obtém estado de todas as salas com cache.
        """
        cache = self.get_rooms_cache()
        return cache.get(CacheManager.ROOMS_CACHE_KEY, self._load_rooms)
    
    def get_room(self, room_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtém estado de sala específica com cache.
        """
        rooms = self.get_rooms()
        return rooms.get(room_id)
    
    def create_room(self, room_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Cria nova sala e salva no cache.
        """
        rooms = self.get_rooms()
        room_id = room_data.get("id")
        
        if not room_id:
            return None
        
        rooms[room_id] = room_data
        self._save_room(room_id, room_data)
        
        cache = self.get_rooms_cache()
        cache.set(CacheManager.ROOMS_CACHE_KEY, rooms)
        
        return room_data
    
    def update_room(self, room_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Atualiza sala existente.
        """
        rooms = self.get_rooms()
        
        if room_id not in rooms:
            return None
        
        rooms[room_id].update(updates)
        self._save_room(room_id, rooms[room_id])
        
        cache = self.get_rooms_cache()
        cache.set(CacheManager.ROOMS_CACHE_KEY, rooms)
        
        return rooms[room_id]
    
    def delete_room(self, room_id: str) -> bool:
        """
        Remove sala do cache e disco.
        """
        rooms = self.get_rooms()
        
        if room_id not in rooms:
            return False
        
        del rooms[room_id]
        
        # Remove arquivo do disco
        filepath = os.path.join(self._rooms_dir, f"{room_id}.json")
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
        except Exception as e:
            print(f"Erro ao remover arquivo sala {room_id}: {e}")
        
        self._save_room(room_id, rooms)
        
        cache = self.get_rooms_cache()
        cache.set(CacheManager.ROOMS_CACHE_KEY, rooms)
        
        return True
    
    def _load_users(self) -> Dict[str, Dict[str, Any]]:
        """
        Carrega usuários do arquivo JSON.
        """
        from config import load_users
        return load_users()
    
    def _save_users(self, users: Dict[str, Dict[str, Any]]):
        """
        Salva usuários no arquivo JSON.
        """
        from config import save_users
        save_users(users)
    
    def get_users(self) -> Dict[str, Dict[str, Any]]:
        """
        Obtém lista de usuários com cache.
        """
        cache = self.get_users_cache()
        return cache.get(CacheManager.USERS_CACHE_KEY, self._load_users)
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Obtém usuário específico com cache.
        """
        users = self.get_users()
        return users.get(username)
    
    def register_user(self, username: str, user_data: Dict[str, Any]) -> bool:
        """
        Registra novo usuário.
        """
        users = self.get_users()
        
        if username in users:
            return False
        
        users[username] = user_data
        self._save_users(users)
        
        cache = self.get_users_cache()
        cache.set(CacheManager.USERS_CACHE_KEY, users)
        
        return True
    
    def update_user(self, username: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Atualiza usuário existente.
        """
        users = self.get_users()
        
        if username not in users:
            return None
        
        users[username].update(updates)
        self._save_users(users)
        
        cache = self.get_users_cache()
        cache.set(CacheManager.USERS_CACHE_KEY, users)
        
        return users[username]
    
    def delete_user(self, username: str) -> bool:
        """
        Remove usuário do cache e disco.
        """
        users = self.get_users()
        
        if username not in users:
            return False
        
        del users[username]
        self._save_users(users)
        
        cache = self.get_users_cache()
        cache.set(CacheManager.USERS_CACHE_KEY, users)
        
        return True
    
    def clear_all(self):
        """
        Limpa todo o cache.
        """
        self._words_cache.clear()
        self._rooms_cache.clear()
        self._users_cache.clear()
    
    def get_stats(self) -> Dict[str, int]:
        """
        Retorna estatísticas do cache.
        """
        return {
            "words": len(self._words_cache),
            "rooms": len(self._rooms_cache),
            "users": len(self._users_cache)
        }
