"""
Chatbot com LangGraph - Busca Inteligente na Internet
======================================================

Este chatbot usa LangGraph para criar um fluxo de decisão que determina
se precisa buscar informações na internet ou se pode responder diretamente.

Componentes:
- LangGraph: Framework para criar grafos de estado
- Ollama: LLM local gratuito (llama2, mistral, etc)
- DuckDuckGo Search: Busca gratuita na internet

Estrutura do Grafo:
1. analyze_question -> Analisa a pergunta do usuário
2. should_search -> Decide se precisa buscar (roteamento condicional)
3. search_web -> Executa busca no DuckDuckGo (se necessário)
4. generate_response -> Gera a resposta final
"""

from typing import TypedDict, Annotated, List, Literal
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from duckduckgo_search import DDGS
import operator
import os


# =============================================================================
# DEFINIÇÃO DO ESTADO
# =============================================================================

class ChatState(TypedDict):
    """
    Estado do chatbot que é passado entre os nós do grafo.
    
    Atributos:
        messages: Histórico de mensagens da conversa
        current_question: Pergunta atual do usuário
        needs_search: Flag indicando se precisa buscar na internet
        search_results: Resultados da busca (se houver)
        final_response: Resposta final gerada
    """
    messages: Annotated[List, operator.add]  # Histórico acumulativo
    current_question: str
    needs_search: bool
    search_results: str
    final_response: str


# =============================================================================
# CONFIGURAÇÃO DO LLM (OLLAMA)
# =============================================================================

def get_llm(model: str = "llama3.2:3b"):
    """
    Retorna uma instância do LLM Ollama.
    
    Modelos recomendados (gratuitos e locais):
    - llama3.2:3b (mais leve, recomendado)
    - llama2 (bom equilíbrio)
    - mistral (excelente qualidade)
    - phi3 (muito leve)
    
    Certifique-se de que o Ollama está rodando e o modelo está instalado:
    $ ollama pull llama3.2:3b
    
    A variável de ambiente OLLAMA_HOST pode ser usada para apontar
    para um servidor Ollama remoto (ex: http://ollama:11434 no Docker)
    """
    # Obtém URL do Ollama da variável de ambiente ou usa padrão
    ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    
    return ChatOllama(
        model=model,
        temperature=0.7,
        base_url=ollama_host,
    )


# =============================================================================
# NÓ 1: ANALISAR PERGUNTA
# =============================================================================

def analyze_question(state: ChatState) -> ChatState:
    """
    Primeiro nó do grafo: Analisa a pergunta do usuário para determinar
    se ela requer informações atualizadas da internet.
    
    Critérios para busca:
    - Perguntas sobre eventos recentes/atuais
    - Informações que mudam com frequência (preços, clima, notícias)
    - Dados específicos que o LLM pode não ter
    - Perguntas sobre pessoas, lugares ou eventos específicos
    
    Não precisa de busca:
    - Perguntas conceituais/teóricas
    - Conhecimento geral estável
    - Matemática, lógica, programação básica
    - Conversas casuais
    """
    llm = get_llm()
    
    # Prompt para análise - pede ao LLM para decidir se precisa buscar
    analysis_prompt = f"""Você é um assistente que analisa perguntas.

Analise a seguinte pergunta e decida se você PRECISA buscar informações na internet para responder corretamente.

RESPONDA APENAS "BUSCAR" ou "RESPONDER":
- "BUSCAR" se a pergunta requer informações atualizadas, dados específicos recentes, notícias, eventos atuais, preços, clima, etc.
- "RESPONDER" se você pode responder com conhecimento geral, conceitos, explicações teóricas, matemática, programação básica, etc.

Pergunta: {state['current_question']}

Sua decisão (apenas uma palavra):"""

    messages = [HumanMessage(content=analysis_prompt)]
    response = llm.invoke(messages)
    
    # Interpreta a resposta do LLM
    decision = response.content.strip().upper()
    needs_search = "BUSCAR" in decision
    
    print(f"📊 Análise: {'Precisa buscar na internet' if needs_search else 'Pode responder diretamente'}")
    
    return {
        "messages": [],
        "current_question": state["current_question"],
        "needs_search": needs_search,
        "search_results": "",
        "final_response": ""
    }


# =============================================================================
# NÓ 2: ROTEAMENTO CONDICIONAL
# =============================================================================

def should_search(state: ChatState) -> Literal["search_web", "generate_response"]:
    """
    Função de roteamento condicional.
    
    Decide qual caminho seguir no grafo baseado na análise anterior:
    - Se needs_search == True -> vai para o nó de busca
    - Se needs_search == False -> vai direto para gerar resposta
    
    Este é um "edge condicional" no LangGraph.
    """
    if state["needs_search"]:
        return "search_web"
    else:
        return "generate_response"


# =============================================================================
# NÓ 3: BUSCA NA INTERNET (DUCKDUCKGO)
# =============================================================================

def search_web(state: ChatState) -> ChatState:
    """
    Nó de busca: Usa DuckDuckGo para buscar informações na internet.
    
    DuckDuckGo Search é totalmente gratuito e não requer API key.
    Retorna os primeiros resultados relevantes para a pergunta.
    """
    print(f"🔍 Buscando na internet: {state['current_question']}")
    
    try:
        # Inicializa o cliente DuckDuckGo
        ddgs = DDGS()
        
        # Realiza a busca (máximo 5 resultados)
        results = ddgs.text(
            keywords=state["current_question"],
            max_results=5
        )
        
        # Formata os resultados
        if results:
            formatted_results = []
            for i, result in enumerate(results, 1):
                title = result.get("title", "Sem título")
                body = result.get("body", "Sem descrição")
                href = result.get("href", "")
                formatted_results.append(f"{i}. {title}\n   {body}\n   Link: {href}")
            
            search_text = "\n\n".join(formatted_results)
            print(f"✅ Encontrados {len(results)} resultados")
        else:
            search_text = "Nenhum resultado encontrado."
            print("⚠️ Nenhum resultado encontrado")
            
    except Exception as e:
        search_text = f"Erro na busca: {str(e)}"
        print(f"❌ Erro na busca: {e}")
    
    return {
        "messages": [],
        "current_question": state["current_question"],
        "needs_search": state["needs_search"],
        "search_results": search_text,
        "final_response": ""
    }


# =============================================================================
# NÓ 4: GERAR RESPOSTA FINAL
# =============================================================================

def generate_response(state: ChatState) -> ChatState:
    """
    Nó final: Gera a resposta para o usuário.
    
    Se houve busca na internet, usa os resultados para enriquecer a resposta.
    Caso contrário, responde com conhecimento próprio.
    
    Também mantém o contexto das mensagens anteriores para conversas contínuas.
    """
    llm = get_llm()
    
    # Monta o contexto da conversa
    conversation_context = ""
    if state.get("messages"):
        for msg in state["messages"]:
            if isinstance(msg, HumanMessage):
                conversation_context += f"Usuário: {msg.content}\n"
            elif isinstance(msg, AIMessage):
                conversation_context += f"Assistente: {msg.content}\n"
    
    # Cria o prompt baseado no contexto
    if state["search_results"]:
        # Tem resultados de busca - usa eles na resposta
        prompt = f"""Você é um assistente útil e amigável. Use as informações da busca para responder.

Contexto da conversa:
{conversation_context}

Pergunta atual: {state['current_question']}

Resultados da busca na internet:
{state['search_results']}

Com base nos resultados acima, responda a pergunta de forma clara e útil. 
Cite as fontes quando relevante. Responda em português."""
    else:
        # Sem busca - responde com conhecimento próprio
        prompt = f"""Você é um assistente útil e amigável.

Contexto da conversa:
{conversation_context}

Pergunta: {state['current_question']}

Responda de forma clara e útil em português."""

    messages = [HumanMessage(content=prompt)]
    response = llm.invoke(messages)
    
    final_response = response.content
    
    # Atualiza o histórico de mensagens
    new_messages = [
        HumanMessage(content=state["current_question"]),
        AIMessage(content=final_response)
    ]
    
    return {
        "messages": new_messages,
        "current_question": state["current_question"],
        "needs_search": state["needs_search"],
        "search_results": state["search_results"],
        "final_response": final_response
    }


# =============================================================================
# CONSTRUÇÃO DO GRAFO
# =============================================================================

def create_chatbot_graph():
    """
    Cria e compila o grafo do chatbot usando LangGraph.
    
    Estrutura do grafo:
    
    [START] 
        │
        ▼
    [analyze_question] ──────────────────────┐
        │                                    │
        ▼                                    │
    [should_search?] ─── needs_search=True ──┼──▶ [search_web]
        │                                    │         │
        │ needs_search=False                 │         │
        │                                    │         │
        ▼                                    │         │
    [generate_response] ◀────────────────────┴─────────┘
        │
        ▼
      [END]
    """
    # Cria o grafo de estados
    workflow = StateGraph(ChatState)
    
    # Adiciona os nós ao grafo
    workflow.add_node("analyze_question", analyze_question)
    workflow.add_node("search_web", search_web)
    workflow.add_node("generate_response", generate_response)
    
    # Define o ponto de entrada
    workflow.set_entry_point("analyze_question")
    
    # Adiciona edge condicional (roteamento)
    workflow.add_conditional_edges(
        "analyze_question",  # Nó de origem
        should_search,       # Função de roteamento
        {
            "search_web": "search_web",           # Se retornar "search_web"
            "generate_response": "generate_response"  # Se retornar "generate_response"
        }
    )
    
    # Conecta search_web ao generate_response
    workflow.add_edge("search_web", "generate_response")
    
    # Define o ponto de saída
    workflow.add_edge("generate_response", END)
    
    # Compila o grafo
    return workflow.compile()


# =============================================================================
# CLASSE DO CHATBOT
# =============================================================================

class FlowSeekerChatbot:
    """
    Classe principal do chatbot que encapsula o grafo LangGraph.
    
    Mantém o histórico de mensagens para contexto entre turnos da conversa.
    """
    
    def __init__(self):
        """Inicializa o chatbot e compila o grafo."""
        print("🤖 Inicializando FlowSeeker Chatbot...")
        self.graph = create_chatbot_graph()
        self.message_history = []
        print("✅ Chatbot pronto!")
    
    def chat(self, question: str) -> str:
        """
        Processa uma pergunta do usuário e retorna a resposta.
        
        Args:
            question: Pergunta do usuário
            
        Returns:
            Resposta gerada pelo chatbot
        """
        print(f"\n{'='*60}")
        print(f"💬 Pergunta: {question}")
        print(f"{'='*60}")
        
        # Prepara o estado inicial
        initial_state = {
            "messages": self.message_history.copy(),
            "current_question": question,
            "needs_search": False,
            "search_results": "",
            "final_response": ""
        }
        
        # Executa o grafo
        final_state = self.graph.invoke(initial_state)
        
        # Atualiza o histórico
        self.message_history.extend(final_state["messages"])
        
        response = final_state["final_response"]
        print(f"\n🤖 Resposta: {response}")
        
        return response
    
    def clear_history(self):
        """Limpa o histórico de mensagens."""
        self.message_history = []
        print("🗑️ Histórico limpo!")


# =============================================================================
# FUNÇÃO PRINCIPAL
# =============================================================================

def main():
    """
    Função principal que demonstra o uso do chatbot.
    
    Inclui exemplos de diferentes tipos de perguntas:
    1. Pergunta que requer busca (informações atuais)
    2. Pergunta conceitual (não requer busca)
    3. Pergunta de contexto (continuação da conversa)
    """
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║           🌐 FlowSeeker - Chatbot Inteligente 🌐          ║
    ║                                                           ║
    ║   Usando LangGraph + Ollama + DuckDuckGo Search           ║
    ║   100% Gratuito e Local                                   ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Cria o chatbot
    chatbot = FlowSeekerChatbot()
    
    # Exemplos de teste
    test_questions = [
        # Pergunta 1: Deve buscar na internet (informação atual)
        "Quais são as últimas notícias sobre inteligência artificial?",
        
        # Pergunta 2: Não deve buscar (conceitual)
        "Explique o que é programação orientada a objetos",
        
        # Pergunta 3: Contexto/continuação
        "Pode dar um exemplo em Python?"
    ]
    
    print("\n📋 Executando perguntas de teste...\n")
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n{'#'*60}")
        print(f"# TESTE {i}")
        print(f"{'#'*60}")
        
        response = chatbot.chat(question)
        
        input("\n⏎ Pressione Enter para continuar...")
    
    print("\n" + "="*60)
    print("✅ Testes concluídos!")
    print("="*60)
    
    # Modo interativo
    print("\n💡 Agora você pode fazer suas próprias perguntas!")
    print("   Digite 'sair' para encerrar ou 'limpar' para limpar o histórico.\n")
    
    while True:
        try:
            user_input = input("\n👤 Você: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() == "sair":
                print("\n👋 Até logo!")
                break
            
            if user_input.lower() == "limpar":
                chatbot.clear_history()
                continue
            
            chatbot.chat(user_input)
            
        except KeyboardInterrupt:
            print("\n\n👋 Até logo!")
            break


if __name__ == "__main__":
    main()
