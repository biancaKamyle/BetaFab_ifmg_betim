# Instruções de Execução

Este projeto "OEE Dashboard" consiste em um backend FastAPI, um frontend estático e uma simulação de dados ESP32.


## Passo 1: Configurar o Ambiente

Crie um ambiente virtual
```bash
# criando
python -m venv .venv

Ative o ambiente virtual e instale as dependências:

```bash
# Ativar venv Linux
source .venv/bin/activate
# Windows
.venv/Scritps/activate


# Instalar dependências (se necessário)
pip install -r requirements.txt
```

## Passo 2: Executar o Backend (e Frontend)

O backend também serve os arquivos do frontend. Execute o servidor:

```bash
uvicorn app.main:app --reload --port 9000
```

Acesse a aplicação em seu navegador:
[http://localhost:9000](http://localhost:9000)

## Passo 3: Executar a Simulação (Opcional)

Para simular o envio de dados do ESP32, abra um **novo terminal**, ative o venv e execute:

```bash
source venv/bin/activate
python simulation_sender.py
```

Isso enviará dados via WebSocket para o servidor, que serão exibidos no dashboard em tempo real. Ordem recomendada: Inicie o servidor primeiro, abra o navegador, faça login (se necessário) e depois inicie a simulação.
