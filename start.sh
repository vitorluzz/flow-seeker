#!/bin/bash
# =============================================================================
# start.sh - Script de Inicialização do FlowSeeker
# =============================================================================
# Este script configura e inicia todo o ambiente necessário para o chatbot
# Suporta execução local (com Ollama instalado) ou via Docker
# =============================================================================

set -e  # Para na primeira falha

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # Sem cor

# Configurações
MODEL_NAME="llama3.2:3b"
OLLAMA_URL="http://localhost:11434"

# -----------------------------------------------------------------------------
# Funções Auxiliares
# -----------------------------------------------------------------------------

print_banner() {
    echo -e "${CYAN}"
    echo "╔═══════════════════════════════════════════════════════════╗"
    echo "║           🌐 FlowSeeker - Chatbot Inteligente 🌐          ║"
    echo "║                                                           ║"
    echo "║   Usando LangGraph + Ollama + DuckDuckGo Search           ║"
    echo "║   100% Gratuito e Local                                   ║"
    echo "╚═══════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# -----------------------------------------------------------------------------
# Verificações
# -----------------------------------------------------------------------------

check_docker() {
    if command -v docker &> /dev/null; then
        return 0
    else
        return 1
    fi
}

check_docker_compose() {
    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        return 0
    else
        return 1
    fi
}

check_ollama() {
    if command -v ollama &> /dev/null; then
        return 0
    else
        return 1
    fi
}

check_python() {
    if command -v python3 &> /dev/null || command -v python &> /dev/null; then
        return 0
    else
        return 1
    fi
}

check_ollama_running() {
    if curl -s "$OLLAMA_URL/api/tags" &> /dev/null; then
        return 0
    else
        return 1
    fi
}

check_model_exists() {
    if curl -s "$OLLAMA_URL/api/tags" | grep -q "$MODEL_NAME"; then
        return 0
    else
        return 1
    fi
}

# -----------------------------------------------------------------------------
# Instalação
# -----------------------------------------------------------------------------

install_ollama() {
    log_info "Instalando Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
    log_success "Ollama instalado com sucesso!"
}

start_ollama() {
    log_info "Iniciando servidor Ollama..."
    
    # Verifica se já está rodando
    if check_ollama_running; then
        log_success "Ollama já está rodando!"
        return 0
    fi
    
    # Inicia em background
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    
    # Aguarda inicialização
    log_info "Aguardando Ollama inicializar..."
    for i in {1..30}; do
        if check_ollama_running; then
            log_success "Ollama iniciado com sucesso!"
            return 0
        fi
        sleep 1
    done
    
    log_error "Falha ao iniciar Ollama. Verifique /tmp/ollama.log"
    return 1
}

pull_model() {
    log_info "Verificando modelo $MODEL_NAME..."
    
    if check_model_exists; then
        log_success "Modelo $MODEL_NAME já está disponível!"
        return 0
    fi
    
    log_info "Baixando modelo $MODEL_NAME (isso pode demorar alguns minutos)..."
    ollama pull "$MODEL_NAME"
    log_success "Modelo $MODEL_NAME baixado com sucesso!"
}

setup_python_env() {
    log_info "Configurando ambiente Python..."
    
    # Diretório do script
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    cd "$SCRIPT_DIR"
    
    # Cria venv se não existir
    if [ ! -d ".venv" ]; then
        log_info "Criando ambiente virtual..."
        python3 -m venv .venv
    fi
    
    # Ativa venv
    source .venv/bin/activate
    
    # Instala dependências
    log_info "Instalando dependências Python..."
    pip install -q -r requirements.txt
    
    log_success "Ambiente Python configurado!"
}

# -----------------------------------------------------------------------------
# Modos de Execução
# -----------------------------------------------------------------------------

run_local() {
    print_banner
    log_info "Modo: Execução Local"
    echo ""
    
    # Verifica Python
    if ! check_python; then
        log_error "Python não encontrado! Instale Python 3.10+ primeiro."
        exit 1
    fi
    
    # Verifica/Instala Ollama
    if ! check_ollama; then
        log_warning "Ollama não encontrado."
        read -p "Deseja instalar o Ollama? (s/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Ss]$ ]]; then
            install_ollama
        else
            log_error "Ollama é necessário para executar o chatbot."
            exit 1
        fi
    fi
    
    # Inicia Ollama
    start_ollama
    
    # Baixa modelo
    pull_model
    
    # Configura Python
    setup_python_env
    
    echo ""
    log_success "Tudo pronto! Iniciando chatbot..."
    echo ""
    
    # Executa chatbot
    python chatbot.py
}

run_docker() {
    print_banner
    log_info "Modo: Docker Compose"
    echo ""
    
    # Verifica Docker
    if ! check_docker; then
        log_error "Docker não encontrado! Instale o Docker primeiro."
        log_info "Visite: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    # Verifica Docker Compose
    if ! check_docker_compose; then
        log_error "Docker Compose não encontrado!"
        exit 1
    fi
    
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    cd "$SCRIPT_DIR"
    
    # Build e start
    log_info "Construindo e iniciando containers..."
    
    # Usa docker compose (novo) ou docker-compose (antigo)
    if docker compose version &> /dev/null; then
        COMPOSE_CMD="docker compose"
    else
        COMPOSE_CMD="docker-compose"
    fi
    
    # Inicia Ollama primeiro
    log_info "Iniciando Ollama..."
    $COMPOSE_CMD up -d ollama
    
    # Aguarda Ollama ficar healthy
    log_info "Aguardando Ollama inicializar (pode demorar na primeira vez)..."
    for i in {1..60}; do
        if docker exec flowseeker-ollama curl -s http://localhost:11434/api/tags &> /dev/null; then
            log_success "Ollama está pronto!"
            break
        fi
        echo -n "."
        sleep 2
    done
    echo ""
    
    # Baixa o modelo dentro do container
    log_info "Verificando modelo $MODEL_NAME..."
    if ! docker exec flowseeker-ollama ollama list | grep -q "$MODEL_NAME"; then
        log_info "Baixando modelo $MODEL_NAME (isso pode demorar)..."
        docker exec flowseeker-ollama ollama pull "$MODEL_NAME"
    fi
    log_success "Modelo pronto!"
    
    echo ""
    log_success "Iniciando chatbot..."
    echo ""
    
    # Executa chatbot interativamente
    $COMPOSE_CMD run --rm chatbot
}

stop_docker() {
    log_info "Parando containers..."
    
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    cd "$SCRIPT_DIR"
    
    if docker compose version &> /dev/null; then
        docker compose down
    else
        docker-compose down
    fi
    
    log_success "Containers parados!"
}

show_help() {
    print_banner
    echo "Uso: $0 [OPÇÃO]"
    echo ""
    echo "Opções:"
    echo "  local     Executa localmente (instala Ollama se necessário)"
    echo "  docker    Executa via Docker Compose"
    echo "  stop      Para os containers Docker"
    echo "  help      Mostra esta ajuda"
    echo ""
    echo "Sem argumentos: tenta Docker, se não disponível usa local"
    echo ""
    echo "Exemplos:"
    echo "  $0              # Auto-detecta o melhor modo"
    echo "  $0 local        # Força execução local"
    echo "  $0 docker       # Força execução via Docker"
    echo "  $0 stop         # Para containers Docker"
}

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

main() {
    case "${1:-auto}" in
        local)
            run_local
            ;;
        docker)
            run_docker
            ;;
        stop)
            stop_docker
            ;;
        help|--help|-h)
            show_help
            ;;
        auto|"")
            # Auto-detecta: prefere Docker se disponível
            if check_docker && check_docker_compose; then
                log_info "Docker detectado - usando modo Docker"
                run_docker
            else
                log_info "Docker não disponível - usando modo local"
                run_local
            fi
            ;;
        *)
            log_error "Opção desconhecida: $1"
            show_help
            exit 1
            ;;
    esac
}

# Executa
main "$@"
