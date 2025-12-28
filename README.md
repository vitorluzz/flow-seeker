# 🌐 FlowSeeker - Chatbot Inteligente com LangGraph

Um chatbot em Python que usa **LangGraph** para decidir automaticamente se precisa buscar informações na internet ou se pode responder com conhecimento próprio.

## ✨ Características

- 🤖 **100% Gratuito**: Usa apenas ferramentas e modelos gratuitos
- 🏠 **100% Local**: LLM roda localmente via Ollama
- 🔍 **Busca Inteligente**: DuckDuckGo Search (sem API key)
- 📊 **Grafo de Estados**: Estrutura clara com LangGraph
- 💬 **Memória de Conversa**: Mantém contexto entre perguntas

## 🏗️ Arquitetura do Grafo

```
[START] 
    │
    ▼
[analyze_question] ─────────────────────┐
    │                                   │
    ▼                                   │
[should_search?]                        │
    │                                   │
    ├─── needs_search=True ────────────▶ [search_web]
    │                                        │
    │ needs_search=False                     │
    │                                        │
    ▼                                        │
[generate_response] ◀────────────────────────┘
    │
    ▼
  [END]
```

### Nós do Grafo:

1. **analyze_question**: Analisa a pergunta e decide se precisa de busca
2. **should_search**: Roteamento condicional baseado na análise
3. **search_web**: Executa busca no DuckDuckGo (se necessário)
4. **generate_response**: Gera a resposta final usando o LLM

## 📋 Pré-requisitos

**Opção 1 - Docker (Recomendado):**
- Docker e Docker Compose instalados

**Opção 2 - Local:**
- Python 3.10+
- Ollama instalado e rodando

## 🚀 Instalação

### Método Rápido (Script Automático)

```bash
# Clone o repositório
git clone https://github.com/vitorluzz/flow-seeker.git
cd flow-seeker

# Execute o script de inicialização
./start.sh
```

O script detecta automaticamente se você tem Docker ou não e configura tudo!

### Opções do Script

```bash
./start.sh          # Auto-detecta (Docker se disponível, senão local)
./start.sh docker   # Força execução via Docker
./start.sh local    # Força execução local
./start.sh stop     # Para os containers Docker
./start.sh help     # Mostra ajuda
```

### Método Docker (Manual)

```bash
# Clone o repositório
git clone https://github.com/vitorluzz/flow-seeker.git
cd flow-seeker

# Inicia Ollama
docker compose up -d ollama

# Aguarde ~30 segundos e baixe o modelo
docker exec flowseeker-ollama ollama pull llama3.2:3b

# Execute o chatbot
docker compose run --rm chatbot
```

### Método Local (Manual)

### 1. Instalar Ollama

**Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**macOS:**
```bash
brew install ollama
```

**Windows:**
Baixe o instalador em: https://ollama.com/download

### 2. Baixar um modelo LLM

Após instalar o Ollama, baixe um modelo (recomendado: llama3.2:3b):

```bash
# Iniciar o servidor Ollama (se não estiver rodando)
ollama serve

# Em outro terminal, baixar o modelo
ollama pull llama3.2:3b
```

Outros modelos compatíveis:
- `ollama pull mistral` (boa qualidade)
- `ollama pull llama2` (clássico)
- `ollama pull phi3` (muito leve)

### 3. Instalar dependências Python

```bash
# Clone o repositório (se ainda não fez)
git clone https://github.com/vitorluzz/flow-seeker.git
cd flow-seeker

# Criar ambiente virtual (recomendado)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# ou: venv\Scripts\activate  # Windows

# Instalar dependências
pip install -r requirements.txt
```

## 🎮 Uso

### Executar o chatbot:

```bash
python chatbot.py
```

O programa irá:
1. Executar 3 perguntas de teste automaticamente
2. Entrar no modo interativo para você fazer suas próprias perguntas

### Comandos no modo interativo:

- Digite sua pergunta e pressione Enter
- `limpar` - Limpa o histórico da conversa
- `sair` - Encerra o programa

## 📝 Exemplos de Perguntas

### Perguntas que BUSCAM na internet:
- "Quais são as últimas notícias sobre inteligência artificial?"
- "Qual é a cotação do dólar hoje?"
- "O que aconteceu no mundo esta semana?"
- "Quais são os lançamentos de filmes em 2024?"

### Perguntas que NÃO precisam buscar:
- "Explique o que é programação orientada a objetos"
- "Como faço um loop for em Python?"
- "O que é uma lista encadeada?"
- "Qual a diferença entre == e === em JavaScript?"

## 🔧 Configuração

### Trocar o modelo LLM

No arquivo `chatbot.py`, altere a função `get_llm()`:

```python
def get_llm(model: str = "mistral"):  # Troque aqui
    return ChatOllama(
        model=model,
        temperature=0.7,
    )
```

### Ajustar número de resultados de busca

Na função `search_web()`, altere o parâmetro `max_results`:

```python
results = ddgs.text(
    keywords=state["current_question"],
    max_results=10  # Aumente ou diminua conforme necessário
)
```

## 🧠 Como Funciona

1. **Análise da Pergunta**: O LLM analisa se a pergunta requer informações atualizadas
2. **Roteamento**: Baseado na análise, decide o caminho no grafo
3. **Busca (opcional)**: Se necessário, busca no DuckDuckGo
4. **Geração**: Combina contexto + resultados (se houver) para gerar resposta

## 📚 Conceitos de LangGraph

### StateGraph
```python
workflow = StateGraph(ChatState)  # Define o tipo de estado
```

### Nós (Nodes)
```python
workflow.add_node("nome_do_no", funcao_do_no)
```

### Edges (Conexões)
```python
workflow.add_edge("origem", "destino")  # Conexão direta
workflow.add_conditional_edges(...)      # Roteamento condicional
```

### Compilação
```python
graph = workflow.compile()
result = graph.invoke(initial_state)
```

## 🐛 Solução de Problemas

### "Ollama not running"
```bash
# Local
ollama serve

# Docker
docker compose up -d ollama
```

### "Model not found"
```bash
# Local
ollama pull llama3.2:3b

# Docker
docker exec flowseeker-ollama ollama pull llama3.2:3b
```

### Erro de conexão DuckDuckGo
- Verifique sua conexão com a internet
- Tente novamente (pode ser rate limiting temporário)

### Problemas com Docker
```bash
# Reiniciar tudo
docker compose down
docker compose up -d ollama
# Aguarde 30s
docker compose run --rm chatbot
```

## 🐳 Arquitetura Docker

```
┌─────────────────────────────────────────────────┐
│                Docker Network                    │
│  ┌─────────────────┐    ┌─────────────────┐     │
│  │   flowseeker-   │    │   flowseeker-   │     │
│  │     ollama      │◄───│     chatbot     │     │
│  │   (LLM Server)  │    │   (Python App)  │     │
│  │   Port: 11434   │    │                 │     │
│  └─────────────────┘    └─────────────────┘     │
│          │                                       │
│          ▼                                       │
│  ┌─────────────────┐                            │
│  │  ollama_data    │                            │
│  │   (Volume)      │                            │
│  │ Persiste models │                            │
│  └─────────────────┘                            │
└─────────────────────────────────────────────────┘
```

## 📄 Licença

MIT License - Veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🤝 Contribuições

Contribuições são bem-vindas! Sinta-se à vontade para abrir issues ou pull requests
An intelligent chatbot built with LangGraph that autonomously decides when to search for information on the internet to answer questions.
