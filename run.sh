#!/bin/bash

# Cores para o terminal
GREEN='\033[0;32m'
NC='\033[0m'

# Obtém o diretório onde o script está localizado
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo -e "${GREEN}Iniciando Servidor RSS - Jornal A Verdade...${NC}"

# Verifica se as dependências estão instaladas
if ! python3 -c "import flask, bs4, requests" &> /dev/null; then
    echo "Instalando dependências..."
    pip3 install -r requirements.txt --break-system-packages 2>/dev/null || pip3 install -r requirements.txt
fi

# Executa o servidor usando o caminho absoluto do diretório do script
python3 "$SCRIPT_DIR/rss_server.py"
