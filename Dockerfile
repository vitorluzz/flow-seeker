# =============================================================================
# Dockerfile - FlowSeeker Chatbot
# =============================================================================
# Imagem Python com o chatbot LangGraph
# O Ollama deve rodar em um container separado ou no host
# =============================================================================

FROM python:3.12-slim

# Metadados
LABEL maintainer="vitorluzz"
LABEL description="FlowSeeker - Chatbot Inteligente com LangGraph"
LABEL version="1.0"

# Evita prompts interativos
ENV DEBIAN_FRONTEND=noninteractive

# Variáveis de ambiente Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# URL do Ollama (pode ser sobrescrita no docker-compose ou run)
ENV OLLAMA_HOST=http://ollama:11434

# Diretório de trabalho
WORKDIR /app

# Instala dependências do sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copia requirements e instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY chatbot.py .

# Comando padrão
CMD ["python", "chatbot.py"]
