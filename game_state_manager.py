"""
Game State Manager - Gerenciador de estado de jogo com persistência
Permite recuperação de partidas após desconexão
"""

import json
import os
import hashlib
import secrets
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import threading


class GameStateManager:
    """
    Gerencia o estado de jogo e persistência em disco.
    Suporta recuperação de partidas após desconexão.
    """
    
    _instance: Optional['GameStateManager'] = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._lock = threading.Lock()
        self._state_dir = Path(os.environ.get('GAME_STATE_DIR', 'game_states'))
        self._state_dir.mkdir(exist_ok=True)
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        # Carregar estados salvos ao iniciar
        self._load_saved_states()
    
    def _load_saved_states(self):
        """Carrega estados salvos do disco."""
        if not self._state_dir.exists():
            return
        
        for file_path in self._state_dir.glob('*.json'):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    state_data = json.load(f)
                    session_id = state_data.get('session_id')
                    if session_id:
                        self._sessions[session_id] = state_data
            except (json.JSONDecodeError, IOError):
                pass
    
    def save_state(self, session_id: str, room_code: str, game_state: Dict[str, Any]) -> bool:
        """
        Salva estado do jogo para recuperação após desconexão.
        
        Args:
            session_id: ID da sessão do cliente
            room_code: Código da sala
            game_state: Estado atual do jogo
            
        Returns:
            True se salvo com sucesso
        """
        try:
            with self._lock:
                # Gerar nome de arquivo único para esta sessão
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                unique_id = f"{session_id}_{room_code}_{timestamp}"
                file_path = self._state_dir / f"{unique_id}.json"
                
                state_data = {
                    'session_id': session_id,
                    'room_code': room_code,
                    'game_state': game_state,
                    'saved_at': datetime.now().isoformat(),
                    'last_updated': datetime.now().isoformat()
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(state_data, f, indent=2, default=str)
                
                # Atualizar cache
                self._sessions[session_id] = state_data
                
                return True
        except IOError as e:
            print(f"[GAME_STATE] Erro ao salvar estado: {e}")
            return False
    
    def load_state(self, session_id: str, room_code: str) -> Optional[Dict[str, Any]]:
        """
        Carrega estado salvo para recuperação após desconexão.
        
        Args:
            session_id: ID da sessão do cliente
            room_code: Código da sala
            
        Returns:
            Estado do jogo ou None se não encontrado
        """
        try:
            with self._lock:
                # Tentar carregar do cache primeiro
                if session_id in self._sessions:
                    state = self._sessions[session_id]
                    if state.get('room_code') == room_code:
                        return state.get('game_state')
                
                # Tentar carregar do disco
                for file_path in self._state_dir.glob(f"{session_id}*.json"):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            state_data = json.load(f)
                            if state_data.get('session_id') == session_id:
                                return state_data.get('game_state')
                    except (json.JSONDecodeError, IOError):
                        pass
                
                return None
        except Exception as e:
            print(f"[GAME_STATE] Erro ao carregar estado: {e}")
            return None
    
    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtém estado completo da sessão (para reconexão).
        
        Args:
            session_id: ID da sessão do cliente
            
        Returns:
            Estado completo da sessão ou None
        """
        try:
            with self._lock:
                if session_id in self._sessions:
                    return self._sessions[session_id]
                
                # Tentar carregar do disco
                for file_path in self._state_dir.glob(f"{session_id}*.json"):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            state_data = json.load(f)
                            if state_data.get('session_id') == session_id:
                                return state_data
                    except (json.JSONDecodeError, IOError):
                        pass
                
                return None
        except Exception as e:
            print(f"[GAME_STATE] Erro ao obter estado de sessão: {e}")
            return None
    
    def cleanup_old_states(self, max_age_hours: int = 24):
        """
        Limpa estados antigos para liberar espaço.
        
        Args:
            max_age_hours: Idade máxima em horas para manter estados
        """
        try:
            cutoff = datetime.now().timestamp() - (max_age_hours * 3600)
            
            for file_path in list(self._state_dir.glob('*.json')):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        state_data = json.load(f)
                    
                    saved_at = state_data.get('saved_at')
                    if saved_at:
                        saved_timestamp = datetime.fromisoformat(saved_at).timestamp()
                        if saved_timestamp < cutoff:
                            file_path.unlink()
                            # Remover do cache se o nome do arquivo for session_id
                            session_id = state_data.get('session_id')
                            if session_id and file_path.name.startswith(session_id):
                                if session_id in self._sessions:
                                    del self._sessions[session_id]
                except (json.JSONDecodeError, IOError):
                    pass
        except Exception as e:
            print(f"[GAME_STATE] Erro ao limpar estados antigos: {e}")
    
    def reset_session(self, session_id: str):
        """
        Reseta sessão, removendo estado salvo.
        
        Args:
            session_id: ID da sessão do cliente
        """
        try:
            with self._lock:
                if session_id in self._sessions:
                    del self._sessions[session_id]
                
                # Remover arquivos do disco
                for file_path in list(self._state_dir.glob(f"{session_id}*.json")):
                    file_path.unlink()
        except Exception as e:
            print(f"[GAME_STATE] Erro ao resetar sessão: {e}")


# Singleton instance
_game_state_manager = GameStateManager()

def get_game_state_manager() -> GameStateManager:
    """Retorna instância única do Game State Manager."""
    return _game_state_manager

def save_game_state(session_id: str, room_code: str, game_state: Dict[str, Any]) -> bool:
    """Conveniente para salvar estado do jogo."""
    return _game_state_manager.save_state(session_id, room_code, game_state)

def load_game_state(session_id: str, room_code: str) -> Optional[Dict[str, Any]]:
    """Conveniente para carregar estado do jogo."""
    return _game_state_manager.load_state(session_id, room_code)

def get_session_state(session_id: str) -> Optional[Dict[str, Any]]:
    """Conveniente para obter estado completo da sessão."""
    return _game_state_manager.get_session_state(session_id)