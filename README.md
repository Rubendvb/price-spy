# 🔍 PriceSpy — Rastreador de Ofertas

O **PriceSpy** é um rastreador de preços multi-loja focado em comparar produtos e encontrar as melhores ofertas em tempo real. Ele busca informações diretamente nas principais plataformas de e-commerce e reúne os resultados em uma interface rápida, limpa e responsiva (com um belo visual em *Dark Mode*).

## 🌟 Principais Funcionalidades

- **Busca Integrada Multi-Loja:** Rastreie preços no **Mercado Livre**, **Amazon** e **Magazine Luiza** tudo ao mesmo tempo.
- **Busca em Tempo Real (Scraping Inteligente):** 
  - Extração de dados direta do Mercado Livre com contorno criativo das *tags* de acessibilidade (`aria-label`) para detectar preços com precisão.
  - Integração por baixo dos panos com o Bing Shopping para conseguir extrair dados da Amazon e do Magazine Luiza sem usar APIs complexas.
- **Múltiplos Filtros e Ordenação:** Organize os resultados pelo **Menor Preço**, **Maior Desconto** ou por relevância. Há também filtros integrados para selecionar faixas de preços específicas.
- **Interface Premium e Moderna:** O Frontend todo feito em Vanilla HTML/CSS/JS usa animações suaves, paleta *Dark*, tags visuais de descontos (ex: *"Melhor Oferta"*).
- **Paralelismo Inteligente:** As buscas nas lojas são paralelizadas no backend via Python multithreading, resultando em menor tempo de espera para o usuário.

## 🛠️ Tecnologias Utilizadas

- **Frontend:** HTML5, CSS3 Nativo (variáveis CSS, animações), Vanilla JavaScript (`rastreador-precos.html`).
- **Backend Proxy:** Python 3 puro. O script `proxy_server.py` utiliza módulos nativos como `urllib`, `re` (Expressões Regulares) e `threading` (Paralelismo) para criar uma API local ultraleve e servir a aplicação sem qualquer necessidade de pacotes externos pesados de frameworks como Django ou Flask.

## 🚀 Como Instalar e Rodar

Uma forma muito simples de gerenciar o projeto no Linux ou macOS é por meio do `Makefile` incluído na pasta.

### Pré-requisitos
- Ter o **Python 3** instalado.

### 1. Instalar o ambiente (Apenas a primeira vez)
Execute no terminal da pasta do projeto:
```bash
make install
```
*(Isso vai criar o ambiente virtual `venv` seguro para a aplicação e instalar as rotinas-base).*

### 2. Iniciar
```bash
make start
```
Uma mensagem abrirá confirmando que o PriceSpy está online (log salvo em `/tmp/pricespy.log`) e magicamente o seu navegador irá abrir em:
`http://localhost:8080/rastreador-precos.html`

### 3. Encerrar
Ao terminar suas buscas, desligue o servidor com:
```bash
make stop
```

---

### Outros utilitários do Makefile
* **`make open`**: Abre direto a rota no navegador de novo, contanto que o backend já esteja executando.
* **`make log`**: Imprime uma "tela ao vivo" dos acessos e monitoramento de erros de scraping (utiliza o comando `tail -f`).

## ⚖️ Avisos Legais e Uso

Esse script usa _web scraping_ focado apenas para a raspagem rápida do front-end público dos sites via Python-requests puros. **A utilização constante e desenfreada ou em massa poderá causar bloqueios do seu IP pelas plataformas listadas**. Desenvolvido com fins de automação pessoal e estudo.
