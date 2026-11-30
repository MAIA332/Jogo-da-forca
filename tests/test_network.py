"""
Testes para NetworkServer - Implementação de multiplayer em rede via TCP sockets
"""

import pytest
import socket
import threading
import time
import json
from network_server import NetworkServer, create_network_server


class TestNetworkServer:
    """Testes básicos para o servidor de rede."""
    
    @pytest.fixture
    def server(self):
        """Cria e inicia servidor de rede para testes."""
        server = create_network_server()
        server.start()
        time.sleep(0.5)  # Espera servidor iniciar
        yield server
        server.stop()
    
    def test_server_start(self, server):
        """Testa se servidor inicia corretamente."""
        assert server._running is True
        assert server.server_socket is not None
    
    def test_client_connection(self, server):
        """Testa conexão de cliente com servidor."""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('127.0.0.1', server.port))
            
            # Verifica se cliente foi registrado
            time.sleep(0.3)
            assert server.get_client_count() >= 1
            
            client_socket.close()
        except Exception as e:
            pytest.fail(f"Erro ao conectar cliente: {e}")
    
    def test_client_disconnection(self, server):
        """Testa desconexão de cliente."""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('127.0.0.1', server.port))
            client_socket.close()
            
            # Espera desconexão ser processada
            time.sleep(0.5)
            
            # Verifica se cliente foi removido
            assert server.get_client_count() == 0
        except Exception as e:
            pytest.fail(f"Erro ao testar desconexão: {e}")
    
    def test_message_processing(self, server):
        """Testa processamento de mensagens do cliente."""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('127.0.0.1', server.port))
            
            # Envia mensagem de teste
            message = json.dumps({
                'type': 'test',
                'data': 'test_message'
            }).encode('utf-8') + b'\n\n'
            client_socket.sendall(message)
            
            # Espera processamento
            time.sleep(0.3)
            
            client_socket.close()
        except Exception as e:
            pytest.fail(f"Erro ao processar mensagem: {e}")
    
    def test_room_management(self, server):
        """Testa gerenciamento de salas."""
        try:
            # Cria sala
            room_code = 'TEST_ROOM_123'
            room_data = {
                'code': room_code,
                'users': [],
                'game_state': {}
            }
            server._lock.acquire()
            server.rooms[room_code] = room_data
            server._lock.release()
            
            # Verifica sala criada
            assert room_code in server.rooms
            assert len(server.rooms[room_code]['users']) == 0
            
            # Remove sala
            del server.rooms[room_code]
            assert room_code not in server.rooms
            
        except Exception as e:
            pytest.fail(f"Erro ao gerenciar sala: {e}")
    
    def test_client_socket_storage(self, server):
        """Testa armazenamento de sockets de clientes."""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('127.0.0.1', server.port))
            
            # Espera cliente ser processado
            time.sleep(0.3)
            
            # Verifica se cliente está no dicionário
            assert server.get_client_count() >= 1
            
            client_socket.close()
            time.sleep(0.3)
            
            # Verifica se cliente foi removido
            assert server.get_client_count() == 0
            
        except Exception as e:
            pytest.fail(f"Erro ao testar armazenamento de socket: {e}")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])