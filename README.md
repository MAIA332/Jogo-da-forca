# Jogo da Forca em Python
<!-- neve-readme-current -->

**Atualizado em 2026-11-27.**

- `Dockerfile` — Criado; +27/−0 linhas.
- `docker-compose.yml` — Criado; +19/−0 linhas.
- `Main.py` — Alterado; +62/−20 linhas.
- `auth.py` — Criado; +97/−0 linhas. Símbolos novos/alterados: `get_db_path`, `get_users_file_path`, `load_users`, `save_users`, `hash_password`, `register_user`, `authenticate_user`, `validate_session`.
- `classes.py` — Alterado; +11/−1 linhas. Símbolos novos/alterados: `join_room`.
- `config.py` — Criado; +113/−0 linhas. Símbolos novos/alterados: `get_db_path`, `get_users_file_path`, `load_users`, `save_users`, `hash_password`, `register_user`, `authenticate_user`, `validate_session`.
- `database.py` — Criado; +64/−0 linhas. Símbolos novos/alterados: `get_db_path`, `get_users_file_path`, `load_users`, `save_users`, `hash_password`, `register_user`, `authenticate_user`, `validate_session`.
- `palavras.txt` — Alterado; +2/−0 linhas.
- `room_manager.py` — Alterado; +25/−4 linhas. Símbolos novos/alterados: `RoomManager`.
- `network_server.py` — Criado; +442/−0 linhas. Símbolos novos/alterados: `NetworkServer`.

<!-- neve-readme-current -->

Bem-vindo ao repositório do Jogo da Forca em Python! Este projeto é uma implementação do clássico jogo da forca, uma oportunidade para aprimorar suas habilidades de programação e entretenimento. O jogo utiliza um arquivo externo `palavras.txt` para armazenar as palavras a serem adivinhadas.

## Objetivo

O objetivo principal deste repositório é fornecer um exemplo prático de como criar um jogo de adivinhação da forca em Python. O projeto utiliza conceitos básicos da linguagem para criar uma experiência de jogo divertida e interativa.

## Recursos e Destaques

- Funcionalidade completa do jogo da forca: Adivinhe a palavra oculta letra por letra até completar ou enforcar o personagem.
- Arquivo Externo: O arquivo `palavras.txt` contém uma lista de palavras a serem adivinhadas no jogo.
- Interatividade: O jogador pode interagir com o jogo através do terminal.
- Mensagens Descritivas: O jogo fornece mensagens claras para orientar o jogador durante o jogo.
- Simplicidade e Clareza: O código é projetado para ser fácil de entender, adequado para aprendizado.
- Design Moderno: Interface inspirada em ferramentas de monitoramento como Cloudecode e Glances, com tema escuro e elementos interativos.
- Autenticação e Controle de Acesso: Módulo `auth.py` implementa criptografia de senhas com SHA-256 e sal único por usuário, além de validação de sessões e permissões administrativas.
- Testes Automatizados: Suporte a testes unitários com fixtures isoladas (`tmp_path`, `monkeypatch`) para validação de credenciais e sessões.
- Gerenciamento de Salas: Classe `RoomManager` gerencia a criação e gestão de salas de chat.
- Configuração Dinâmica: Carregamento e salvamento de usuários via `load_users` e `save_users` no `config.py`.
- Multi-threading Avançado: Padrão de isolamento por cliente logado, com thread dedicada para cada sessão, garantindo eficiência e consistência de dados.
- Arquitetura de Rede: O jogo utiliza TCP sockets para comunicação em rede entre jogadores. O `NetworkServer` gerencia conexões e sincronização de estado do jogo, enquanto `RoomManager` e `ChatManager` coordenam a comunicação dentro das salas.
- Splash Screen de Boas-vindas: Ao autenticar, o sistema exibe uma tela de carregamento personalizada com um mascote em ASCII (estilo "claude code") e a mensagem "Olá {nome do usuário}".
- Compatibilidade Docker e Linux: O projeto é otimizado para rodar em qualquer máquina (Windows, macOS, Linux) via Docker, com suporte nativo ao sistema de arquivos VFS para arquivos de texto em Windows.

**Nota Importante sobre Conexão Remota:** Este projeto **NÃO** possui suporte para SSH remoto. A comunicação entre jogadores é feita exclusivamente via sockets TCP locais ou em containers Docker. Não há implementação de servidor SSH, autenticação SSH ou túneis remotos. Para jogar remotamente, utilize a conexão TCP descrita abaixo.

## Como Jogar

### Conexão Remota via TCP

**Atenção:** A conexão remota é feita via TCP, não SSH. O projeto não possui suporte para SSH.

#### Pré-requisitos

- Python 3.8+ instalado localmente
- Docker e Docker Compose instalados (opcional, para execução em container)
- Permissão para abrir portas TCP no firewall

#### Como Encontrar o Endereço do Servidor

1. Inicie o servidor localmente ou via Docker.
2. O servidor escuta na porta padrão configurada no `config.py` (porta TCP).
3. Para conexão remota, utilize o endereço IP do servidor ou o domínio público.

#### Comando de Conexão TCP

```bash
# Linux/macOS
python3 Main.py

# Windows
python Main.py
```

Para conexão remota, o cliente deve se conectar ao servidor TCP usando:

```bash
# Conexão TCP remota (exemplo)
nc -vz <IP_DO_SERVIDOR> <PORTA_TCP>
```

**Nota:** O cliente principal (`Main.py`) roda localmente e se conecta ao servidor TCP. Para configuração de conexão remota, verifique:
- `config.py` para porta TCP
- `network_server.py` para host e port configuration

#### Instruções para Windows (PowerShell)

```powershell
# Iniciar servidor localmente
python Main.py

# Para conexão remota, configure o firewall para permitir TCP
# Verifique a porta TCP no config.py
```

#### Instruções para Linux

```bash
# Iniciar servidor localmente
python3 Main.py

# Verificar se o servidor está rodando
netstat -tlnp | grep <PORTA_TCP>

# Para conexão remota, configure o firewall
sudo ufw allow <PORTA_TCP>/tcp
```

#### Instruções para macOS

```bash
# Iniciar servidor localmente
python3 Main.py

# Verificar se o servidor está rodando
lsof -i :<PORTA_TCP>

# Para conexão remota, configure o firewall
sudo firewallctl add-zone ssh
sudo firewallctl set-forward-ports <IP_LOCAL>:<PORTA_TCP>:<PORTA_REMOTA>
```

#### Funcionamento da Autenticação

1. O sistema utiliza autenticação baseada em usuário e senha.
2. Senhas são hashadas com SHA-256.
3. Sessões têm timeout de 1 hora.
4. Permissões: ADMIN e MEMBER.

#### O que Aparece no Terminal Após a Conexão

```text
=== Sistema de Login ===
Digite seu usuário: [seu_usuario]
Digite sua senha: [sua_senha]

Bem-vindo de volta, [usuario] ([role]).

Escolha uma opção: 1. Criar Sala  2. Entrar em Sala  3. Chute uma letra: 4. Chat Global  5. Ver Perfil:
```

#### Como Jogar

1. **Criar Sala:** Digite `1` e pressione Enter.
2. **Entrar em Sala:** Digite `2` e o código da sala.
3. **Chute uma Letra:** Digite `3` e a letra.
4. **Chat Global:** Digite `4` para abrir o chat.
5. **Ver Perfil:** Digite `5` para ver suas informações.

#### Como Criar ou Entrar em Salas

- **Criar Sala:** Opção 1 no menu principal.
- **Entrar em Sala:** Opção 2, digite o código da sala.
- **Código da Sala:** Gerado automaticamente ao criar uma sala.

#### Como Jogar e Encerrar Sessão

- **Jogar:** Chute letras da palavra oculta.
- **Verificar:** O jogo mostra se a letra está correta.
- **Encerrar:** Digite `sair` no chat ou pressione Ctrl+C.

#### Como Resolver Problemas de Conexão

1. **Porta Bloqueada:** Verifique se a porta TCP está aberta no firewall.
2. **Servidor Não Respondendo:** Verifique se o servidor está rodando.
3. **Erro de Autenticação:** Verifique credenciais em `data/users.json`.
4. **Timeout:** Verifique se a sessão não expirou (1 hora).

## Como Iniciar o Servidor

### Inicialização Local

```bash
# Verificar Python
python3 --version

# Iniciar servidor
python3 Main.py
```

### Execução com Docker

```bash
# Verificar Docker
docker --version

# Iniciar com Docker Compose
docker-compose up -d

# Verificar containers
docker ps

# Acessar logs
docker-compose logs -f
```

### Configuração de Variáveis de Ambiente

```bash
# Variáveis de ambiente necessárias
PORT=5000
HOST=0.0.0.0
```

### Publicação da Porta TCP no Docker

```yaml
# docker-compose.yml
ports:
  - "5000:5000"  # Mapeia porta TCP para acesso externo
```

### Diferença entre Endereço Interno e Externo

- **Endereço Interno:** IP local do container (ex: 172.17.0.2)
- **Endereço Externo:** IP público ou domínio do servidor

### Como Verificar se o Servidor Está Aceitando Conexões

```bash
# Linux/macOS
netstat -tlnp | grep <PORTA_TCP>

# Windows
netstat -an | findstr <PORTA_TCP>
```

### Como Consultar Logs e Diagnosticar Falhas

```bash
# Docker logs
docker-compose logs -f

# Logs do servidor
python3 -c "import network_server; print(network_server.__file__)"
```

### Como Manter o Serviço Acessível em Produção

1. Configure firewall para permitir TCP.
2. Use Docker Compose para gerenciamento de containers.
3. Monitore logs regularmente.
4. Configure backup de dados em `data/`.

## Limitações e Observações

- **NÃO há suporte para SSH remoto.** A comunicação é feita via TCP sockets.
- A autenticação é baseada em arquivo JSON, não em banco de dados.
- Sessões expiram após 1 hora de inatividade.
- O servidor não possui autenticação SSH ou túneis remotos.

## Estrutura de Arquivos

```
.
├── Main.py              # Aplicação principal
├── config.py            # Configurações
├── auth.py              # Autenticação
├── network_server.py    # Servidor TCP
├── room_manager.py      # Gerenciador de salas
├── classes.py           # Classes do jogo
├── database.py          # Banco de dados SQLite
├── palavras.txt         # Lista de palavras
├── docker-compose.yml   # Configuração Docker
├── Dockerfile           # Imagem Docker
├── README.md            # Documentação
└── tests/               # Testes unitários
```

## Contribuição

Sinta-se à vontade para contribuir com melhorias no projeto!

## Licença

Este projeto é de código aberto.

---

<p align="center">

  Feito com ❤️ por Lukas Maia
</p>

<!-- neve-work:readme:begin -->
## Alterações desta atualização

- `network_server.py` — Criado; +442/−0 linhas. Símbolos novos/alterados: `NetworkServer`.

### Resumos dos patches (informativos)
- `network_server.py`: A intenção é implementar um servidor de rede TCP para multiplayer em tempo real. O efeito é a adição de funcionalidades de comunicação entre jogadores via sockets TCP.

<!-- neve-work:readme:end -->