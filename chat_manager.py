"""Chat Manager - Gerenciador de chat em tempo real para o jogo da forca multiplayer."""

import socket
import threading
import json
from typing import Optional, Dict, Any
from datetime import datetime


class ChatManager:
    """Gerencia conexões de chat em tempo real."""
    
    def __init__(self, host: str = 'localhost', port: int = 8080, username: str = None):
        self.host = host
        self.port = port
        self.username = username
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
    def connect(self) -> bool:
        """Estabelece conexão com o servidor de chat."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.host, self.port))
            self.connected = True
            print(f"Conectado ao chat em {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Falha ao conectar ao chat: {e}")
            return False
    
    def disconnect(self):
        """Encerra conexão com o servidor de chat."""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        self.connected = False
        print("Desconectado do chat")
    
    def send(self, message: str) -> bool:
        """Envia uma mensagem para o chat."""
        if not self.connected or not self.socket:
            return False
        try:
            payload = {
                'type': 'chat_message',
                'username': self.username,
                'message': message,
                'timestamp': datetime.now().isoformat()
            }
            data = json.dumps(payload).encode('utf-8')
            self.socket.sendall(data)
            return True
        except Exception as e:
            print(f"Erro ao enviar mensagem: {e}")
            return False
    
    def receive_message(self) -> Optional[Dict[str, Any]]:
        """Recebe uma mensagem do servidor de chat."""
        if not self.connected or not self.socket:
            return None
        try:
            buffer = b''
            while b'\n\n' not in buffer:
                chunk = self.socket.recv(1024)
                if not chunk:
                    return None
                buffer += chunk
            data = buffer.split(b'\n\n')[0].decode('utf-8')
            return json.loads(data)
        except Exception as e:
            print(f"Erro ao receber mensagem: {e}")
            return None
    
    def get_status(self) -> Dict[str, Any]:
        """Retorna o status atual da conexão."""
        return {
            'connected': self.connected,
            'host': self.host,
            'port': self.port,
            'username': self.username
        }


def create_chat_manager(host: str = 'localhost', port: int = 8080, username: str = None) -> ChatManager:
    """Cria uma nova instância de ChatManager."""
    return ChatManager(host=host, port=port, username=username)
