#!/bin/bash

GREEN='\033[0;32m'
NC='\033[0m'

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo -e "${GREEN}Iniciando Servidor RSS - Jornal A Verdade...${NC}"

if ! python3 -c "import flask, bs4, requests" &> /dev/null; then
    echo "Instalando dependências..."
    pip3 install -r requirements.txt --break-system-packages 2>/dev/null || pip3 install -r requirements.txt
fi

python3 "$SCRIPT_DIR/rss_server.py"
