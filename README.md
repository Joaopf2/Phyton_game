# 1-Bit Platformer (`Phyton_game`)

Jogo de plataforma 2D de precisão em estilo **1-bit monocromático** (`640×480`, tiles `16×16`) feito em Python com **Pygame Zero** (`pgzrun`) e assets **Kenney 1-Bit Platformer Pack (CC0 1.0)**.

## Objetivo

Conduzir o herói desde a base inferior esquerda `(2, 24)` pela rota ascendente em "Z", superando plataformas, escadas, espinhos e inimigos até alcançar e abrir o **baú** no topo esquerdo `(8, 9)`.

## Controles

| Ação | Teclas |
| :--- | :--- |
| Mover para Esquerda / Direita | `←` / `→` ou `A` / `D` |
| Pular (altura variável) | `Espaço`, `↑`, `W`, `Z`, `K` |
| Subir / Descer Escadas | `↑` / `↓` ou `W` / `S` |
| Descer Plataforma Semissólida (*One-Way*) | `↓ + Espaço` ou `S + Espaço` |
| Interagir com o Baú (além da abertura por contato) | `E` ou `Enter` |
| Pausar / Continuar | `Esc` ou `P` |
| Reinício Rápido | `R` |
| Alternar Áudio (Mudo) | `M` |
| Modo Debug (Hitboxes e Telemetria) | `F1` |

## Como Executar

1. Instale as dependências (recomendado usar ambiente virtual):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Execute com o script seguro:

```bash
./run_safe.sh
```

## Testes Automatizados

A suíte em [tests/test_game.py](tests/test_game.py) valida o mapa CSV, transparência dos sprites, áudios `.wav`, física de precisão, todos os 7 saltos críticos, escadas, IA/combate dos inimigos, espinhos e o percurso completo do spawn até a abertura do baú:

```bash
python3 -m unittest discover -s tests -v
```
