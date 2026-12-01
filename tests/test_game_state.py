"""
Testes para Game State Manager - Persistência de estado de jogo
"""

import pytest
import json
import os
import tempfile
from pathlib import Path
from game_state_manager import GameStateManager, get_game_state_manager, save_game_state, load_game_state, get_session_state


class TestGameStateManager:
    """Testes básicos para o Game State Manager."""
    
    @pytest.fixture
    def game_state_manager(self):
        """Cria instância do Game State Manager."""
        return GameStateManager()
    
    def test_singleton_pattern(self, game_state_manager):
        """Testa padrão singleton."""
        manager2 = GameStateManager()
        assert manager2 is game_state_manager
    
    def test_save_and_load_state(self, game_state_manager):
        """Testa salvar e carregar estado do jogo."""
        session_id = 'test_session_123'
        room_code = 'TEST_ROOM'
        game_state = {
            'score': 100,
            'level': 5,
            'lives': 3,
            'position': {'x': 10, 'y': 20}
        }
        
        # Salva estado
        assert game_state_manager.save_state(session_id, room_code, game_state) is True
        
        # Carrega estado
        loaded_state = game_state_manager.load_state(session_id, room_code)
        assert loaded_state is not None
        assert loaded_state['score'] == 100
        assert loaded_state['level'] == 5
    
    def test_get_session_state(self, game_state_manager):
        """Testa obtenção de estado completo da sessão."""
        session_id = 'test_session_456'
        room_code = 'TEST_ROOM_2'
        game_state = {
            'score': 200,
            'level': 10,
            'lives': 2
        }
        
        # Salva estado
        game_state_manager.save_state(session_id, room_code, game_state)
        
        # Obtém estado completo
        session_state = game_state_manager.get_session_state(session_id)
        assert session_state is not None
        assert session_state['session_id'] == session_id
        assert session_state['room_code'] == room_code
        assert session_state['game_state']['score'] == 200
    
    def test_save_state_with_special_characters(self, game_state_manager):
        """Testa salvar estado com caracteres especiais."""
        session_id = 'test_session_789'
        room_code = 'TEST_ROOM_3'
        game_state = {
            'score': 300,
            'message': 'Teste com caracteres: ñ, é, ç, @#$%',
            'nested': {'key': 'value', 'list': [1, 2, 3]}
        }
        
        # Salva estado
        assert game_state_manager.save_state(session_id, room_code, game_state) is True
        
        # Carrega estado
        loaded_state = game_state_manager.load_state(session_id, room_code)
        assert loaded_state is not None
        assert loaded_state['message'] == game_state['message']
    
    def test_cleanup_old_states(self, game_state_manager):
        """Testa limpeza de estados antigos."""
        session_id = 'test_session_cleanup'
        room_code = 'TEST_ROOM_CLEANUP'
        game_state = {'score': 999}
        
        # Salva estado
        game_state_manager.save_state(session_id, room_code, game_state)
        
        # Limpa estados antigos
        game_state_manager.cleanup_old_states(max_age_hours=0)
        
        # Verifica se estado foi limpo
        loaded_state = game_state_manager.load_state(session_id, room_code)
        assert loaded_state is None
    
    def test_reset_session(self, game_state_manager):
        """Testa reset de sessão."""
        session_id = 'test_session_reset'
        room_code = 'TEST_ROOM_RESET'
        game_state = {'score': 500}
        
        # Salva estado
        game_state_manager.save_state(session_id, room_code, game_state)
        
        # Reseta sessão
        game_state_manager.reset_session(session_id)
        
        # Verifica se estado foi removido
        loaded_state = game_state_manager.load_state(session_id, room_code)
        assert loaded_state is None


class TestConvenienceFunctions:
    """Testes para funções de conveniência."""
    
    @pytest.fixture
    def game_state_manager(self):
        """Cria instância do Game State Manager."""
        return GameStateManager()
    
    def test_save_game_state_convenience(self, game_state_manager):
        """Testa função de conveniência para salvar estado."""
        session_id = 'test_session_conv'
        room_code = 'TEST_ROOM_CONV'
        game_state = {'score': 100}
        
        # Salva usando função de conveniência
        assert save_game_state(session_id, room_code, game_state) is True
        
        # Verifica se estado foi salvo
        loaded_state = load_game_state(session_id, room_code)
        assert loaded_state is not None
        assert loaded_state['score'] == 100
    
    def test_load_game_state_convenience(self, game_state_manager):
        """Testa função de conveniência para carregar estado."""
        session_id = 'test_session_conv2'
        room_code = 'TEST_ROOM_CONV2'
        game_state = {'score': 200}
        
        # Salva usando função de conveniência
        save_game_state(session_id, room_code, game_state)
        
        # Carrega usando função de conveniência
        loaded_state = load_game_state(session_id, room_code)
        assert loaded_state is not None
        assert loaded_state['score'] == 200
    
    def test_get_session_state_convenience(self, game_state_manager):
        """Testa função de conveniência para obter estado de sessão."""
        session_id = 'test_session_conv3'
        room_code = 'TEST_ROOM_CONV3'
        game_state = {'score': 300}
        
        # Salva usando função de conveniência
        save_game_state(session_id, room_code, game_state)
        
        # Obtém estado usando função de conveniência
        session_state = get_session_state(session_id)
        assert session_state is not None
        assert session_state['session_id'] == session_id
        assert session_state['game_state']['score'] == 300