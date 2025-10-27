#!/bin/bash
echo "=== Iniciando Jogo de Forma Segura ==="

# Para APENAS o processo específico do seu jogo
echo "Parando versões anteriores do intro.py..."
pkill -f "pgzrun intro.py" 2>/dev/null && echo "Processo anterior parado." || echo "Nenhum processo anterior encontrado."

# Pequena pausa para garantir que o processo anterior foi fechado
sleep 0.5

echo "Iniciando novo jogo..."
echo "----------------------------------------"

# Roda seu jogo
pgzrun intro.py

echo "----------------------------------------"
echo "Jogo finalizado."
