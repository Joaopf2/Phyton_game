#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Iniciando 1-Bit Platformer de Forma Segura ==="

# Para APENAS o processo específico do jogo
echo "Parando versões anteriores do intro.py..."
pkill -f "pgzrun intro.py" 2>/dev/null && echo "Processo anterior parado." || echo "Nenhum processo anterior encontrado."

sleep 0.3

# Localiza pgzrun no ambiente virtual local (.venv) ou no sistema
PGZRUN_BIN=""
if [ -x "$SCRIPT_DIR/.venv/bin/pgzrun" ]; then
    PGZRUN_BIN="$SCRIPT_DIR/.venv/bin/pgzrun"
elif command -v pgzrun >/dev/null 2>&1; then
    PGZRUN_BIN="$(command -v pgzrun)"
fi

if [ -z "$PGZRUN_BIN" ]; then
    echo "ERRO: 'pgzrun' (Pygame Zero) não foi encontrado no sistema nem em .venv/."
    echo ""
    echo "Para instalar as dependências em um ambiente virtual local, execute:"
    echo "  sudo apt install python3-venv python3-pip   # se necessário no Ubuntu/Mint"
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo "  pip install -r requirements.txt"
    echo ""
    echo "Depois execute novamente: ./run_safe.sh"
    exit 1
fi

echo "Iniciando novo jogo com: $PGZRUN_BIN intro.py"
echo "----------------------------------------"

"$PGZRUN_BIN" intro.py

echo "----------------------------------------"
echo "Jogo finalizado."
