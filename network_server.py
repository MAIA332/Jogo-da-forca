"""
Network Server - Implementação de multiplayer em rede via TCP sockets
Permite conexão em tempo real entre clientes e servidor
"""

import socket
import threading
import json
import hashlib
import secrets
from typing import Dict, Optional, Any, Set, List
from datetime import datetime
import os

# Import do Game State Manager
from game_state_manager import get_game_state_manager, save_game_state, load_game_state, get_session_state


class NetworkServer:
    """
    Servidor de rede para multiplayer em tempo real.
    Gerencia conexões TCP e sincronização de estado do jogo.
    """
    
    def _get_available_port(self) -> int:
        """Encontra um port disponível."""
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('0.0.0.0', 0))
        port = s.getsockname()[1]
        s.close()
        return port
    
    def __init__(self, host: str = '0.0.0.0', port: Optional[int] = None):
        self.host = host
        self.port = port or self._get_available_port()
        self.server_socket: Optional[socket.socket] = None
        self.clients: Dict[str, Dict[str, Any]] = {}  # session_id -> client_data
        self.client_sockets: Dict[str, Optional[socket.socket]] = {}  # session_id -> socket
        self.rooms: Dict[str, Dict[str, Any]] = {}  # room_code -> room_data
        self.game_states: Dict[str, Dict[str, Any]] = {}  # room_code -> game_state
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
    def start(self):
        """Inicia o servidor de rede."""
        self._running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        print(f"[SERVER] Servidor de rede iniciado em {self.host}:{self.port}")
        
        self._thread = threading.Thread(target=self._accept_connections, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Para o servidor de rede."""
        self._running = False
        if self.server_socket:
            self.server_socket.close()
            self.server_socket = None
        if self._thread:
            self._thread.join(timeout=2.0)
    
    def _accept_connections(self):
        """Loop principal para aceitar conexões de clientes."""
        while self._running:
            try:
                client_socket, addr = self.server_socket.accept()
                session_id = secrets.token_urlsafe(16)
                
                client_data = {
                    'session_id': session_id,
                    'address': addr,
                    'connected_at': datetime.now().isoformat(),
                    'username': None,
                    'role': None,
                    'room_code': None
                }
                
                with self._lock:
                    self.clients[session_id] = client_data
                    self.client_sockets[session_id] = client_socket
                
                # Inicia thread dedicada para este cliente
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, client_data),
                    daemon=True
                )
                client_thread.start()
                
                print(f"[SERVER] Cliente conectado: {session_id} ({addr[0]}:{addr[1]})")
                
            except Exception as e:
                print(f"[SERVER] Erro ao aceitar conexão: {e}")
    
    def _handle_client(self, client_socket: socket.socket, client_data: Dict[str, Any]):
        """Gerencia a conexão de um cliente em thread dedicada."""
        try:
            buffer = b''
            
            while self._running and client_socket.fileno() != -1:
                try:
                    # Recebe dados do cliente
                    data = client_socket.recv(4096)
                    if not data:
                        break
                    
                    buffer += data
                    
                    # Processa mensagens completas
                    while b'\n\n' in buffer:
                        msg_end = buffer.find(b'\n\n')
                        message = buffer[:msg_end].decode('utf-8', errors='ignore').strip()
                        buffer = buffer[msg_end + 2:]
                        
                        if message:
                            self._process_client_message(client_data, message)
                            
                except Exception as e:
                    break
                    
        except Exception as e:
            print(f"[SERVER] Erro ao processar cliente {client_data['session_id']}: {e}")
        finally:
            self._remove_client(client_data['session_id'])
            if client_socket:
                try:
                    client_socket.close()
                except:
                    pass
    
    def _process_client_message(self, client_data: Dict[str, Any], message: str):
        """Processa mensagem recebida do cliente."""
        try:
            # Separa comando e argumentos
            parts = message.strip().split(' ', 1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ''
            
            if command == 'login':
                self._handle_login(client_data, args)
            elif command == 'create_room':
                self._handle_create_room(client_data, args)
            elif command == 'join_room':
                self._handle_join_room(client_data, args)
            elif command == 'leave_room':
                self._handle_leave_room(client_data, args)
            elif command == 'guess':
                self._handle_guess(client_data, args)
            elif command == 'chat':
                self._handle_chat(client_data, args)
            elif command == 'quit':
                self._handle_quit(client_data)
            elif command == 'status':
                self._handle_status(client_data)
            elif command == 'reconnect':
                self._handle_reconnect(client_data, args)
            
        except Exception as e:
            print(f"[SERVER] Erro ao processar comando: {e}")
    
    def _handle_login(self, client_data: Dict[str, Any], args: str):
        """Processa login do cliente."""
        if not args:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Login requer username e password'
            }))
            return
        
        try:
            user_data = json.loads(args)
            username = user_data.get('username', '')
            password = user_data.get('password', '')
            
            # Verifica autenticação (simulado - em produção usar auth.py)
            if not self._authenticate_user(username, password):
                self._send_to_client(client_data['session_id'], json.dumps({
                    'type': 'error',
                    'message': 'Credenciais inválidas'
                }))
                return
            
            client_data['username'] = username
            client_data['role'] = 'ADMIN' if username == 'admin' else 'MEMBER'
            
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'success',
                'message': f'Login bem-sucedido, {username}',
                'role': client_data['role']
            }))
            
        except Exception as e:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': f'Erro no login: {e}'
            }))
    
    def _authenticate_user(self, username: str, password: str) -> bool:
        """Autentica usuário (simulado - verificar com auth.py)"""
        # Em produção, verificar com auth.py
        # Para teste, permite login simples
        return True
    
    def _handle_create_room(self, client_data: Dict[str, Any], args: str):
        """Processa criação de sala."""
        if client_data['role'] != 'ADMIN':
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Apenas ADMIN pode criar salas'
            }))
            return
        
        room_code = hashlib.sha256(f"{client_data['session_id']}{datetime.now()}".encode()).hexdigest()[:6]
        
        room_data = {
            'code': room_code,
            'created_by': client_data['session_id'],
            'created_at': datetime.now().isoformat(),
            'users': {client_data['session_id']},
            'status': 'active'
        }
        
        with self._lock:
            self.rooms[room_code] = room_data
            client_data['room_code'] = room_code
        
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': f'Sala criada com código: {room_code}',
            'room_code': room_code
        }))
    
    def _handle_join_room(self, client_data: Dict[str, Any], args: str):
        """Processa entrada em sala."""
        if not args:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Código da sala é obrigatório'
            }))
            return
        
        room_code = args.strip()
        
        with self._lock:
            if room_code not in self.rooms:
                self._send_to_client(client_data['session_id'], json.dumps({
                    'type': 'error',
                    'message': f'Sala {room_code} não existe'
                }))
                return
            
            room = self.rooms[room_code]
            if client_data['session_id'] not in room['users']:
                room['users'].add(client_data['session_id'])
                client_data['room_code'] = room_code
        
        other_users = [uid for uid in room['users'] if uid != client_data['session_id']]
        
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': f'Entrou na sala {room_code}',
            'room_code': room_code,
            'other_users': other_users
        }))
    
    def _handle_leave_room(self, client_data: Dict[str, Any], args: str):
        """Processa saída de sala."""
        if not args:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Código da sala é obrigatório'
            }))
            return
        
        room_code = args.strip()
        
        with self._lock:
            if room_code in self.rooms:
                room = self.rooms[room_code]
                if client_data['session_id'] in room['users']:
                    room['users'].discard(client_data['session_id'])
                    client_data['room_code'] = None
        
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': 'Saiu da sala'
        }))
    
    def _handle_guess(self, client_data: Dict[str, Any], args: str):
        """Processa chute de letra."""
        if not args:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Letra é obrigatória'
            }))
            return
        
        letter = args.strip().lower()
        
        # Verifica se já foi chutado
        if len(letter) != 1 or not letter.isalpha():
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Letra inválida'
            }))
            return
        
        # Simula verificação (em produção verificar com game state)
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': f'Chute processado: {letter}',
            'letter': letter
        }))
    
    def _handle_chat(self, client_data: Dict[str, Any], args: str):
        """Processa mensagem de chat."""
        if not args:
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': 'Mensagem é obrigatória'
            }))
            return
        
        message = args.strip()
        
        if client_data['room_code']:
            room_code = client_data['room_code']
            chat_msg = {
                'sender': client_data['session_id'],
                'username': client_data['username'],
                'message': message,
                'timestamp': datetime.now().isoformat(),
                'room': room_code
            }
            
            # Broadcast para todos na sala
            with self._lock:
                if room_code in self.rooms:
                    for user_id in self.rooms[room_code]['users']:
                        if user_id != client_data['session_id']:
                            self._send_to_user(user_id, chat_msg)
        
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': 'Mensagem enviada'
        }))
    
    def _handle_quit(self, client_data: Dict[str, Any]):
        """Processa saída do cliente."""
        self._send_to_client(client_data['session_id'], json.dumps({
            'type': 'success',
            'message': 'Saindo do servidor'
        }))
        self._remove_client(client_data['session_id'])
    
    def _handle_status(self, client_data: Dict[str, Any]):
        """Retorna status do cliente."""
        status = {
            'username': client_data['username'],
            'role': client_data['role'],
            'room_code': client_data['room_code'],
            'connected_at': client_data['connected_at']
        }
        self._send_to_client(client_data['session_id'], json.dumps(status))
    
    def _handle_reconnect(self, client_data: Dict[str, Any], args: str):
        """Processa reconexão do cliente."""
        try:
            # Verifica se o cliente já está conectado
            if client_data['session_id'] in self.clients:
                self._send_to_client(client_data['session_id'], json.dumps({
                    'type': 'error',
                    'message': 'Já conectado a este servidor'
                }))
                return
            
            # Verifica se existe estado salvo para esta sessão
            session_state = get_session_state(client_data['session_id'])
            
            if not session_state:
                self._send_to_client(client_data['session_id'], json.dumps({
                    'type': 'success',
                    'message': 'Reconexão iniciada, mas sem estado salvo',
                    'room_code': None
                }))
                return
            
            # Verifica se existe sala associada
            room_code = session_state.get('room_code')
            
            if not room_code:
                self._send_to_client(client_data['session_id'], json.dumps({
                    'type': 'success',
                    'message': 'Reconexão iniciada, mas sem sala associada',
                    'room_code': None
                }))
                return
            
            # Verifica se a sala ainda existe
            with self._lock:
                if room_code not in self.rooms:
                    self._send_to_client(client_data['session_id'], json.dumps({
                        'type': 'error',
                        'message': f'Sala {room_code} não existe mais'
                    }))
                    return
                
                # Verifica se o cliente ainda está na sala
                if client_data['session_id'] not in self.rooms[room_code]['users']:
                    self._send_to_client(client_data['session_id'], json.dumps({
                        'type': 'error',
                        'message': 'Você não está mais nesta sala'
                    }))
                    return
            
            # Restaura o estado do jogo
            game_state = session_state.get('game_state', {})
            
            # Atualiza o cliente com o estado restaurado
            client_data['room_code'] = room_code
            
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'success',
                'message': 'Reconexão bem-sucedida, estado restaurado',
                'room_code': room_code,
                'game_state': game_state,
                'restored_at': datetime.now().isoformat()
            }))
            
            # Notifica outros jogadores da sala
            other_users = [uid for uid in self.rooms[room_code]['users'] if uid != client_data['session_id']]
            broadcast_msg = {
                'type': 'reconnect',
                'session_id': client_data['session_id'],
                'username': client_data.get('username', 'Unknown'),
                'room_code': room_code,
                'timestamp': datetime.now().isoformat()
            }
            
            with self._lock:
                if other_users:
                    for user_id in other_users:
                        self._send_to_user(user_id, broadcast_msg)
            
        except Exception as e:
            print(f"[SERVER] Erro ao processar reconexão: {e}")
            self._send_to_client(client_data['session_id'], json.dumps({
                'type': 'error',
                'message': f'Erro na reconexão: {e}'
            }))
    
    def _send_to_client(self, session_id: str, message: str):
        """Envia mensagem para cliente específico."""
        if session_id not in self.clients:
            return
        
        client_data = self.clients[session_id]
        
        try:
            client_socket = self._get_client_socket(session_id)
            if client_socket:
                encoded = message.encode('utf-8') + b'\n\n'
                client_socket.sendall(encoded)
        except Exception as e:
            print(f"[SERVER] Erro ao enviar para {session_id}: {e}")
    
    def _send_to_user(self, user_id: str, message: Dict[str, Any]):
        """Envia mensagem para todos os usuários na sala."""
        if not user_id:
            return
        
        try:
            client_socket = self._get_client_socket(user_id)
            if client_socket:
                encoded = json.dumps(message).encode('utf-8') + b'\n\n'
                client_socket.sendall(encoded)
        except Exception as e:
            print(f"[SERVER] Erro ao enviar para {user_id}: {e}")
    
    def _get_client_socket(self, session_id: str) -> Optional[socket.socket]:
        """Retorna socket do cliente."""
        if session_id not in self.clients:
            return None
        
        client_data = self.clients[session_id]
        return self.client_sockets.get(session_id)
    
    def _remove_client(self, session_id: str):
        """Remove cliente do servidor."""
        if session_id in self.clients:
            del self.clients[session_id]
        if session_id in self.client_sockets:
            del self.client_sockets[session_id]
        print(f"[SERVER] Cliente desconectado: {session_id}")
    
    def get_client_count(self) -> int:
        """Retorna número de clientes conectados."""
        with self._lock:
            return len(self.clients)
    
    def get_room_users(self, room_code: str) -> List[str]:
        """Retorna lista de usuários em sala."""
        with self._lock:
            if room_code in self.rooms:
                return list(self.rooms[room_code]['users'])
            return []
    
    def broadcast_to_room(self, room_code: str, message: Dict[str, Any]):
        """Broadcast mensagem para todos na sala."""
        with self._lock:
            if room_code not in self.rooms:
                return
            
            for user_id in self.rooms[room_code]['users']:
                self._send_to_user(user_id, message)


def create_network_server() -> NetworkServer:
    """Cria instância de servidor de rede."""
    return NetworkServer()


if __name__ == '__main__':
    server = create_network_server()
    server.start()
    print("[SERVER] Servidor rodando em loop...")
    server.stop()
    print("[SERVER] Servidor encerrado")