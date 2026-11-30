import os
import json
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional, Any

def get_db_path():
    return os.path.join(os.path.dirname(__file__), "data", "app.db")

def get_users_file_path():
    return os.path.join(os.path.dirname(__file__), "data", "users.json")

def load_users() -> dict:
    """Carrega os usuários do arquivo JSON. Retorna um dicionário vazio se não existir."""
    try:
        with open(get_users_file_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return {}
            return data
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}
    except Exception:
        return {}

def save_users(users: dict):
    """Salva os usuários no arquivo JSON."""
    try:
        os.makedirs(os.path.dirname(get_users_file_path()), exist_ok=True)
        with open(get_users_file_path(), "w", encoding="utf-8") as f:
            json.dump(users, f, indent=4, ensure_ascii=False)
    except IOError:
        raise

def hash_password(password: str) -> str:
    """Hasha a senha usando SHA-256."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def register_user(username: str, password: str, role: str = "MEMBER") -> bool:
    """Registra um novo usuário. Retorna True se sucesso, False se falha."""
    users = load_users()
    
    # Validações básicas
    if not username or not password:
        return False
    
    if username in users:
        return False
    
    # Validação de permissão (apenas ADMIN pode criar ADMIN)
    if role == "ADMIN" and username != "admin":
        return False
    
    # Hash da senha
    hashed_password = hash_password(password)
    
    users[username] = {
        "password": hashed_password,
        "role": role,
        "created_at": datetime.now().isoformat()
    }
    
    save_users(users)
    return True

def authenticate_user(username: str, password: str) -> dict:
    """Autentica um usuário. Retorna um dicionário com dados da sessão ou None."""
    users = load_users()
    
    if username not in users:
        return None
    
    user_data = users[username]
    
    # Verifica senha
    if user_data["password"] != hash_password(password):
        return None
    
    # Cria token de sessão
    session_token = secrets.token_urlsafe(32)
    session_expires = datetime.now() + timedelta(hours=24)
    
    return {
        "username": username,
        "role": user_data["role"],
        "token": session_token,
        "expires": session_expires.isoformat()
    }

def validate_session(session_data: dict) -> bool:
    """Valida se a sessão ainda é válida."""
    if not session_data or "expires" not in session_data:
        return False
    
    try:
        expires_str = session_data["expires"]
        expires = datetime.fromisoformat(expires_str)
        return datetime.now() < expires
    except (ValueError, TypeError):
        return False

class SessionManager:
    """
    Gerencia sessões de usuários.
    """
    def __init__(self):
        self.sessions: Dict[str, dict] = {}
    
    def create_session(self, user_data: dict) -> str:
        """Cria uma nova sessão para o usuário."""
        session_token = secrets.token_urlsafe(32)
        session_expires = datetime.now() + timedelta(hours=24)
        
        self.sessions[session_token] = {
            "user_data": user_data,
            "expires": session_expires.isoformat()
        }
        
        return session_token
    
    def get_session(self, token: str) -> Optional[dict]:
        """Recupera a sessão pelo token."""
        if token not in self.sessions:
            return None
        
        session = self.sessions[token]
        
        # Verifica se a sessão ainda é válida
        try:
            expires = datetime.fromisoformat(session["expires"])
            if datetime.now() >= expires:
                del self.sessions[token]
                return None
        except (ValueError, TypeError):
            del self.sessions[token]
            return None
        
        return session["user_data"]
    
    def invalidate_session(self, token: str):
        """Invalida uma sessão."""
        if token in self.sessions:
            del self.sessions[token]
    
    def is_valid_session(self, token: str) -> bool:
        """Verifica se uma sessão é válida."""
        session = self.get_session(token)
        return session is not None

class AuthService:
    """
    Serviço de autenticação para o sistema.
    """
    def __init__(self):
        self.session_manager = SessionManager()
    
    def register(self, username: str, password: str, role: str = "MEMBER") -> bool:
        """Registra um novo usuário."""
        return register_user(username, password, role)
    
    def login(self, username: str, password: str) -> Optional[str]:
        """Autentica um usuário e retorna o token de sessão."""
        user_data = authenticate_user(username, password)
        
        if user_data:
            return self.session_manager.create_session(user_data)
        return None
    
    def validate_token(self, token: str) -> Optional[dict]:
        """Valida um token de sessão e retorna os dados do usuário."""
        return self.session_manager.get_session(token)
    
    def logout(self, token: str):
        """Invalida um token de sessão."""
        self.session_manager.invalidate_session(token)
    
    def get_current_user(self, token: str) -> Optional[dict]:
        """Retorna os dados do usuário atual com base no token."""
        user_data = self.validate_token(token)
        return user_data
    
    def get_user_role(self, token: str) -> Optional[str]:
        """Retorna o role do usuário atual com base no token."""
        user_data = self.validate_token(token)
        return user_data.get("role") if user_data else None