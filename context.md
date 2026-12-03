# Contexto e Especificação Técnica — Jogo de Plataforma 1-Bit em Python

Este documento consolida o **Game Design**, o **Inventário de Assets**, a **Anatomia do Mapa e Animações de Cenário**, a **Física de Movimento Fluido e Preciso**, o **Comportamento dos Inimigos**, a **Condição de Vitória (Baú)**, a **Arquitetura Implementada** e o **Histórico de Mudanças** do jogo de plataforma 2D localizado em `/home/joao/Phyton_game`.

---

## 1. Visão Geral do Projeto

- **Gênero:** Plataforma 2D de precisão (single-screen / tela fixa).
- **Objetivo Principal:** Controlar o personagem principal (herói) a partir da base inferior esquerda, superar obstáculos, fosso de lava, plataformas, esteira rolante, escadas, espinhos e inimigos até alcançar o topo esquerdo da fase e **abrir o baú** para concluir o jogo.
- **Estilo Visual:** Arte 1-bit monocromática (sprites brancos `#FFFFFF` sobre fundo preto `#000000`) baseada no pacote **Kenney 1-Bit Platformer Pack (CC0 1.0)**.
- **Resolução e Grade:**
  - Resolução lógica/tela: `640 × 480 px`
  - Tamanho do tile: `16 × 16 px`
  - Dimensão do mapa: `40 colunas × 30 linhas` (`40 × 16 = 640`, `30 × 16 = 480`)
  - Taxa de quadros alvo: `60 FPS` (com simulação baseada em `dt` — *delta time* — e integração midpoint no eixo Y para consistência independente de taxa de atualização).
- **Stack Técnica:**
  - **Linguagem:** Python 3 (`3.12`)
  - **Engine:** `Pygame Zero` (`pgzrun`) sobre `pygame` (`2.5.2`), conforme `intro.py`, `requirements.txt` e `run_safe.sh`.
  - **Execução:** `./run_safe.sh` (encerra instâncias anteriores, localiza `.venv/bin/pgzrun` ou `pgzrun` global e executa `intro.py`).
  - **Testes:** `python3 -m unittest discover -s tests -v` (`20/20` testes automatizados em `tests/test_game.py`).
  - **Editor de Mapa:** Tiled (`mapa.tmx` / `sem título.tmx`), exportado em CSV 0-indexed para `telaprincipal.csv`.

---

## 2. Estrutura de Pastas e Inventário de Assets

```text
/home/joao/Phyton_game/
├── intro.py                          # Ponto de entrada fino Pygame Zero (`pgzrun intro.py`)
├── run_safe.sh                       # Script seguro (detecta `.venv/bin/pgzrun` ou `pgzrun` global)
├── requirements.txt                  # Dependências (`pgzero`, `pygame`)
├── .gitignore                        # Exclusões de cache/venv
├── README.md                         # Guia de controles, execução e testes
├── context.md                        # Especificação técnica e registro de mudanças
├── telaprincipal.csv                 # Mapa da fase (40×30, IDs 0..399, -1 = vazio)
├── mapa.tmx                          # Arquivo fonte do Tiled (idêntico ao telaprincipal.csv, 1-indexed)
├── sem título.tmx                    # Cópia de trabalho do Tiled
├── game/                             # Arquitetura modular do jogo (11 módulos Python)
│   ├── __init__.py
│   ├── settings.py                   # Constantes de tela, física, IA, controles e Tile IDs
│   ├── physics.py                    # Classe `FRect` em float para colisões AABB precisas
│   ├── assets.py                     # Loader com cache, colorkey, flip horizontal e wrap animado
│   ├── level.py                      # CSV, extração de spawns, colisões e tiles animados do cenário
│   ├── player.py                     # Física de precisão, escadas, respawn seguro e animações do herói
│   ├── enemies.py                    # `Enemy1`, `Enemy2`, separação entre patrulheiros e ambientais
│   ├── chest.py                      # Baú objetivo `(8, 9)` com brilho, abertura e celebração
│   ├── particles.py                  # Partículas 1-bit, hitstop, screen shake e flash de dano
│   ├── sound.py                      # Reprodutor seguro de áudio (com mute e fallback sem dispositivo)
│   ├── session.py                    # Controlador de estados globais, cronômetro e recorde (`best_time`)
│   └── ui.py                         # Camadas de renderização, HUD 1-bit, telas e modo Debug (`F1`)
├── images/
│   ├── hero/                         # 7 sprites do personagem principal (16×16, transparentes)
│   ├── enemy/                        # 12 sprites de `enemy1` e `enemy2` (16×16, todos transparentes)
│   ├── trunk/                        # 2 sprites do baú objetivo (16×16, transparentes)
│   ├── ui/                           # 3 ícones de coração (`heart_full`, `heart_half`, `heart_empty`)
│   ├── ambient/                      # 5 sprites ambientais (`spider`, `web`, `bird_0/1`, `crab`)
│   ├── tiles_anim/                   # 24 sprites transparentes para animações do cenário
│   └── tiles/                        # 400 tiles estáticos individuais (`tile_0000.png` .. `tile_0399.png`)
├── sounds/                           # 8 efeitos sonoros retrô 1-bit (`.wav`) gerados via síntese
├── tests/
│   └── test_game.py                  # Suíte automatizada com 20 testes (física, combate, lava, playthrough)
└── kenney_1-bit-platformer-pack/     # Pacote original completo (Default, Transparent e Tilemaps)
```

### 2.1 Sprites de Entidades (`16 × 16 px`)

Todos os sprites de movimento são voltados para a **direita** por padrão. Para movimentação à esquerda, aplicar espelhamento horizontal (`pygame.transform.flip(surface, True, False)`).

| Entidade | Arquivo | Transparência | Uso / Estado |
| :--- | :--- | :---: | :--- |
| **Herói** | `images/hero/hero.png` | Sim | Pose frontal padrão (menu / idle longo / comemoração) |
| **Herói** | `images/hero/hero_stop.png` | Sim | Idle padrão virado lateralmente |
| **Herói** | `images/hero/hero_walk_0.png` | Sim | Caminhada — frame 1 |
| **Herói** | `images/hero/hero_walk_1.png` | Sim | Caminhada — frame 2 |
| **Herói** | `images/hero/hero_walk_2.png` | Sim | Caminhada — frame 3 |
| **Herói** | `images/hero/hero_jump.png` | Sim | Pulo / no ar (subida e queda) |
| **Herói** | `images/hero/hero_land.png` | Sim | Aterrissagem (squash breve) / agachamento |
| **Inimigo 1** | `images/enemy/enemy1_stop_0.png` | Sim | Parado / pausa entre patrulhas |
| **Inimigo 1** | `images/enemy/enemy1_walk_0.png` | Sim | Patrulha — frame 1 |
| **Inimigo 1** | `images/enemy/enemy1_walk_1.png` | Sim | Patrulha — frame 2 |
| **Inimigo 1** | `images/enemy/enemy1_jump_1.png` | Sim | Preparação de salto (agachado / telegrafia) e pouso |
| **Inimigo 1** | `images/enemy/enemy1_jump_0.png` | Sim | No ar durante salto |
| **Inimigo 2** | `images/enemy/enemy2_stop_0.png` | Sim *(corrigido)* | Parado / alerta — frame 1 |
| **Inimigo 2** | `images/enemy/enemy2_stop_1.png` | Sim *(corrigido)* | Parado / alerta — frame 2 |
| **Inimigo 2** | `images/enemy/enemy2_walk_0.png` | Sim *(corrigido)* | Patrulha — frame 1 |
| **Inimigo 2** | `images/enemy/enemy2_walk_1.png` | Sim *(corrigido)* | Patrulha — frame 2 |
| **Inimigo 2** | `images/enemy/enemy2_protected.png` | Sim *(corrigido)* | Recolhido no casco (defesa / invulnerável) |
| **Inimigo 2** | `images/enemy/enemy2_down.png` | Sim *(corrigido)* | Atordoado / vulnerável após primeiro impacto |
| **Inimigo 2** | `images/enemy/enemy2_dead.png` | Sim *(corrigido)* | Derrotado (virado de cabeça para baixo) |
| **Baú** | `images/trunk/trunk.png` | Sim | Baú fechado (estado inicial) |
| **Baú** | `images/trunk/trunk_animation_1.png` | Sim | Baú aberto (vitória) |

### 2.2 Status das Correções de Assets (Implementadas)

1. **Transparência do `enemy2` (Resolvido):** Os 7 arquivos `images/enemy/enemy2_*.png` foram substituídos pelas versões com canal alpha de `kenney_1-bit-platformer-pack/Tiles/Transparent/` (`tile_0360..0366.png`), e o `AssetManager` ainda aplica *fallback* de `colorkey((0, 0, 0))` caso algum sprite de entidade não possua alpha.
2. **Ordem de Renderização e Cache do Mapa (Resolvido):** Os tiles estáticos do cenário são pré-renderizados em uma superfície em cache `640×480` (excluindo coordenadas de tiles animados para evitar sobreposição fantasma), respeitando rigorosamente a ordem: **(1) Fundo preto → (2) Tiles estáticos + Tiles animados transparentes → (2.5) Entidades ambientais → (3) Baú → (4) Inimigos → (5) Herói → (6) Partículas + Flash de dano → (7) HUD → (8) Debug (`F1`) → (9) Overlays de Tela**.
3. **Espelhamento Horizontal e Wrap Animado (Resolvido):** Implementado em `game/assets.py` via `AssetManager` com cache de superfícies espelhadas (`pygame.transform.flip`) e *wrap* horizontal (`get_anim_tile(..., shift_x=...)`) para superfícies fluidas em pixel art.
4. **Ícones de HUD, Ambientais e Tiles Animados (Implementados):**
   - `images/ui/`: `heart_full.png` (`tile_0040`), `heart_half.png` (`tile_0041`), `heart_empty.png` (`tile_0042`).
   - `images/ambient/`: `web.png` (`tile_0325`), `spider.png` (`tile_0345`), `bird_0.png` (`tile_0383`), `bird_1.png` (`tile_0384`), `crab.png` (`tile_0385`).
   - `images/tiles_anim/`: 24 sprites transparentes extraídos/gerados a partir de `Transparent.zip` para plantas, grama, ventiladores 2×2, lava ondulada, esteira rolante e plantinhas do cano.

---

## 3. Game Design e Anatomia do Mapa (`telaprincipal.csv`)

O mapa `telaprincipal.csv` (`40 × 30` tiles) é idêntico ao `mapa.tmx` (com offset `-1`, pois o Tiled usa `firstgid="1"` e `0` para vazio, enquanto o CSV usa `-1` para vazio).

### 3.1 Fluxo da Fase (Rota Ascendente em "Z")

O level design já construído nas pastas propõe uma progressão clara e inteligente em formato de **"Z" / Zig-Zag**:

1. **Área Inicial (Canto Inferior Esquerdo):**
   - Bloco metálico gradeado em `x = 0..5, y = 25..29`.
   - **Spawn do Herói** em `(2, 24)` (tile marcador `300`).
   - Placa de seta apontando para a direita em `(4, 23..24)` guiando o jogador.
2. **Fosso de Lava Inicial e Bloco Central de Tijolos:**
   - **Fosso de Lava letal** (`tile 83`, animado e **sem colisão sólida**) em `x = 6..11, y = 26` — cair na lava mata/causa dano e devolve imediatamente o herói ao último bloco físico tocado.
   - Salto direto da base inicial `(0..5, 25)` sobre os 6 tiles de lava (`Δx = 96 px`, `Δy = +32 px`) até o grande bloco central de tijolos em `x = 12..24, y = 23..29`.
   - **2 × Inimigo 1 (`enemy1`)** patrulham essa plataforma, spawnando em `(13, 22)` e `(23, 22)` (tile marcador `323`), com separação automática entre si para evitar sobreposição.
   - Escada curta isolada em `(14, 21..22)` e placa de alerta `!` em `(22, 21..22)` avisando sobre o perigo à direita.
3. **Fosso de Espinhos e Margem Direita:**
   - Fosso de **espinhos letais** (`tile 183`) em `x = 25..32, y = 26`.
   - Pequena plataforma suspensa por corrente (`tile 63`) em `x = 28..30, y = 24` serve como ponte sobre os espinhos.
   - Terreno gramado à direita em `x = 33..39, y = 24..29`, com vegetação decorativa em `y = 23` e tubulação no extremo direito (`x = 38..39, y = 19..23`).
4. **Escalada pelo Lado Direito / Centro:**
   - Sobe para a plataforma listrada inferior em `x = 28..32, y = 19` (a partir do bloco central `(24, 23)`, da plataforma suspensa `(28..30, 24)` ou do terreno direito `(33, 24)`).
   - Pula para a esquerda até a plataforma listrada intermediária em `x = 21..25, y = 17` (com placa de alerta `!` em `(21, 15..16)`).
   - Opcionalmente/como desafio lateral, acessa a **gôndola suspensa direita** em `x = 27..33, y = 15`, guardada pelo **Inimigo 2 (`enemy2`)** em `(32, 14)` (tile marcador `360`).
5. **Travessia Superior e Objetivo Final (Baú):**
   - De `(21..25, y = 17)`, salta para a esquerda até a **esteira / plataforma estreita** em `x = 15..16, y = 15` (`tiles 124, 126`).
   - Da esteira, salta para a **escada** em `x = 14, y = 11..12` (`tiles 61, 81`) — ou diretamente para a plataforma suspensa do topo em `x = 6..15, y = 10`.
   - Caminha até o **Baú (`trunk`)** localizado em `(8, 9)` (tile marcador `389`) e o abre para vencer o jogo!
6. **Áreas Secundárias e Elementos Ambientais do Mapa:**
   - Gôndola suspensa superior em `x = 7..13, y = 7` (acima da plataforma do baú).
   - Plataforma lateral esquerda em `x = 0..1, y = 17` com barris (`349`) e criatura alada (`383` em `(1, 16)`).
   - Aranha pendurada por teia no canto superior esquerdo (`345` em `(2, 5)`).
   - Caranguejo/aranha dentro da tubulação no canto inferior direito (`385` em `(39, 22)`).

### 3.2 Tabela Completa de Classificação dos 79 Tile IDs de `telaprincipal.csv`

Todos os 79 IDs únicos presentes em `telaprincipal.csv` devem ser classificados conforme abaixo no carregador de fases (`level.py`):

| Categoria | Comportamento de Colisão | Tile IDs Exatos |
| :--- | :--- | :--- |
| **Sólidos (4 lados)** | Bloqueia movimento horizontal e vertical por todos os lados | `69, 103, 118, 131, 138, 216, 227, 228, 229, 247, 249, 267, 268, 269, 275, 276, 277, 291, 295, 297, 327, 328, 347, 348, 351, 352, 353, 371, 372, 373, 378, 391, 392, 393` |
| **Plataformas One-Way (Semissólidas)** | Colide **apenas por cima** quando o personagem está caindo (`vy >= 0` e `prev_bottom <= tile.top`); permite atravessar pulando por baixo e descer com `Baixo + Pulo` | `44, 45, 46` (gôndolas), `63` (suspensa sobre espinhos), `64, 65, 66` (plataforma do baú), `180, 181` (lateral esquerda), `250, 251, 252` (vigas listradas) |
| **Esteira Rolante (One-Way + Física)** | Comporta-se como **One-Way** com empuxo horizontal ativo para frente (`CONVEYOR_SPEED = +45.0 px/s`) e animação contínua em 4 frames (`12 FPS`) | `124, 126` (em `(15, 15)` e `(16, 15)`) |
| **Escadas (Escaláveis)** | Sem bloqueio sólido; permite agarrar com `Cima/Baixo` e escalar livremente; o topo (`61`) permite apoiar os pés e escadas isoladas (`81` sem plataforma acima) travam suavemente no degrau superior | `61` (topo), `81` (corpo) |
| **Perigos (Hazards)** | Sem colisão sólida; causa dano e devolve o herói ao último bloco físico tocado.<br>• **Lava (`83`):** hitbox de superfície `16 × 13 px` (`y + 3 px`), nunca permite afundar mesmo em *i-frames*<br>• **Espinhos (`183`):** hitbox reduzida em `3 px` laterais e `4 px` no topo | `83` (lava em `x = 6..11, y = 26`)<br>`183` (espinhos em `x = 25..32, y = 26`) |
| **Spawns Obrigatórios** | **Extrair coordenadas ao carregar o mapa e substituir por `-1` no grid** (não desenhar como tile estático) | `300` → Herói `(2, 24)`<br>`323` → Enemy1 `(13, 22)`, `(23, 22)`<br>`360` → Enemy2 `(32, 14)`<br>`389` → Baú `(8, 9)` |
| **Entidades Ambientais** | Extraídas do grid como decorações animadas vivas (`AmbientSpider`, `AmbientBird`, `AmbientCrab`) | `345` → Aranha na teia `(2, 5)`<br>`383` → Criatura voadora `(1, 16)`<br>`385` → Criatura no cano `(39, 22)` |
| **Decoração Pura** | **Sem colisão** (apenas visual). Atenção especial ao `136`, que é preenchimento preto dentro do triângulo de correntes das gôndolas. Inclui tiles animados de vegetação (`17`, `36`, `37`, `38`). | `3, 5, 17, 19, 23, 24, 25, 26, 36, 37, 38, 39, 43, 136, 185, 186, 205, 206, 325, 349` |

> **Atenção:** O tile `136` aparece dentro dos triângulos das correntes acima das gôndolas (`x = 8..12, y = 5..6` e `x = 28..32, y = 13..14`). Ele **nunca** deve ser tratado como sólido, ou bloqueará o herói e o `enemy2` sobre as gôndolas.

### 3.3 Tiles Animados do Cenário (35 Tiles em 6 Categorias)

Gerenciados por `AnimatedTile` em `game/level.py` (excluídos do cache estático do mapa e renderizados com sprites transparentes de `images/tiles_anim/`):

| Elemento | Tiles no CSV | Posições no Mapa | Frames / Sprites | Cadência / Regra |
| :--- | :---: | :--- | :--- | :--- |
| **Plantas (2 folhas)** | `36`, `37` | `(33, 23)`, `(35, 23)`, `(37, 23)` | `plant_0` ↔ `plant_1` (`tile_0036` / `tile_0037`) | `2.2 FPS`, fase defasada por coluna (`tx * 0.35`) |
| **Tufos de Grama** | `38` | `(34, 23)`, `(36, 23)` | `grass_0` ↔ `grass_1` (`tile_0038` / `tile_0018`) | `2.4 FPS`, fase defasada por coluna (`tx * 0.45`) |
| **Ventiladores 2×2** | `327, 328, 347, 348` | 5 turbinas: `(0..1, 1..2)` e `(36..39, 0..3)` | `fan_{tl,tr,bl,br}_0` ↔ `_1` (`327..348` ↔ `287..308`) | `10.0 FPS`; 4 quadrantes sincronizados por âncora, turbinas vizinhas alternadas |
| **Lava Ondulada** | `83` | `(6..11, 26)` (6 tiles) | 8 frames: `wave_0`/`wave_1` (`tile_0083`/`tile_0085`) com `shift_x` `0..14 px` | `10.0 FPS`, rolagem horizontal contínua sem emendas |
| **Esteira Rolante** | `124`, `126` | `(15, 15)`, `(16, 15)` | `conveyor_l_0..3`, `conveyor_r_0..3` | `12.0 FPS`, dentes superiores/barras avançam `+X`, retorno inferior `-X` |
| **Plantinhas no Cano** | `17` | `(21, 3)`, `(24, 3)` | `pipe_plant_0` ↔ `pipe_plant_1` | `3.2 FPS`, pétalas girando/balançando com fase defasada |

---

## 4. Física e Movimentação do Personagem Principal

O objetivo central da física é oferecer **controles responsivos, fluidos e precisos** (inspirados em plataformas modernos como *Celeste* e *Super Meat Boy*, adaptados à escala `16×16 px`).

### 4.1 Princípios de Simulação

- **Posição em ponto flutuante (`float`) e integração midpoint no eixo Y:** Armazenar `x, y, vx, vy` como `float` (via `FRect`) e aplicar deslocamento vertical midpoint `dy = 0.5 * (prev_vy + vy) * dt`, garantindo altura de salto exata (`~85 px`) independente de FPS e eliminando perda de altura por integração Euler simples.
- **Delta Time (`dt`) seguro:** Sempre limitar `dt = min(dt, 0.05)` (máx. 50 ms) para evitar *tunneling* (atravessar paredes) em eventuais travamentos de frame.
- **Limites da Tela:** Impedir que o herói saia pelas laterais (`0 <= hitbox.left` e `hitbox.right <= 640`). Se cair abaixo de `HEIGHT` (`y > 480`), tratar como queda fatal/dano.

### 4.2 Constantes Físicas Calibradas para `telaprincipal.csv`

Valores em pixels e segundos (`TILE_SIZE = 16 px`):

| Parâmetro | Valor Recomendado | Efeito Prático |
| :--- | :---: | :--- |
| `MAX_RUN_SPEED` | `140.0 px/s` | ~8,75 tiles/s — ágil sem perder precisão em plataformas estreitas de 2 tiles |
| `GROUND_ACCEL` | `1100.0 px/s²` | Atinge velocidade máxima em `~0,127 s` (partida fluida e imediata) |
| `GROUND_DECEL` | `1400.0 px/s²` | Para completamente em `~0,10 s` (parada firme, sem "efeito sabão") |
| `TURN_ACCEL` | `1800.0 px/s²` | Inversão rápida de direção no chão |
| `AIR_ACCEL` | `800.0 px/s²` | Excelente controle aéreo sem parecer robótico |
| `AIR_DECEL` | `350.0 px/s²` | Mantém inércia suave no ar ao soltar a direção |
| `JUMP_VELOCITY` | `-390.0 px/s` | Altura máxima de salto: **`84,5 px` (~5,28 tiles)** |
| `GRAVITY_UP` | `900.0 px/s²` | Subida elástica e legível (`t_up = 0,433 s`) |
| `GRAVITY_DOWN` | `1250.0 px/s²` | Queda mais rápida/firme que a subida (melhor *game feel*) |
| `APEX_THRESHOLD` | `45.0 px/s` | Faixa de `|vy|` perto do topo do pulo |
| `APEX_GRAVITY_MULT` | `0.65` | Reduz gravidade brevemente no ápice (*hang-time*), facilitando ajustes de pouso |
| `JUMP_CUT_MULT` | `0.45` | Ao soltar a tecla de pulo subindo (`vy < 0`), multiplica `vy *= 0.45` (pulo curto) |
| `MAX_FALL_SPEED` | `420.0 px/s` | Velocidade terminal (evita queda descontrolada e tunneling) |
| `CLIMB_SPEED` | `80.0 px/s` | Velocidade suave de subida/descida em escadas (5 tiles/s) |
| `COYOTE_TIME` | `0.10 s` | Permite pular até 100 ms após sair da borda de uma plataforma |
| `JUMP_BUFFER_TIME` | `0.12 s` | Registra aperto de pulo até 120 ms antes de tocar o chão |
| `CORNER_CORRECTION` | `4 px` | Empurra lateralmente se apenas a quina da cabeça raspar num bloco ao pular |
| `CONVEYOR_SPEED` | `45.0 px/s` | Empuxo horizontal para frente (`+X`) enquanto os pés estiverem sobre a esteira (`124`/`126`) |
| `STOMP_BOUNCE_LOW` | `-260.0 px/s` | Quique automático ao pisar em inimigo sem segurar pulo |
| `STOMP_BOUNCE_HIGH` | `-370.0 px/s` | Quique alto ao pisar em inimigo segurando a tecla de pulo |

### 4.3 Validação Matemática e Empírica dos Saltos no Mapa Atual

Com `JUMP_VELOCITY = -390`, `GRAVITY_UP = 900`, `GRAVITY_DOWN = 1250`, `MAX_RUN_SPEED = 140` e integração midpoint (`h_max ≈ 85 px ≈ 5,31 tiles`), todos os 7 saltos abaixo são validados em `tests/test_game.py`:

| Trecho Crítico do Mapa | Desnível (`Δy`) | Vão Horizontal (`Δx`) | Alcance Máximo (`Δx`) | Status |
| :--- | :---: | :---: | :---: | :---: |
| Base inicial `(4..5, 25)` sobre a lava `(6..11, 26)` → Tijolos `(12, 23)` | `+32 px` (2 tiles) | `96 px` (6 tiles) | `114+ px` | OK (validado +18 px) |
| Tijolos `(24, 23)` → Suspensa `(28, 24)` | `-16 px` (-1 tile) | `48 px` | `116,8 px` | OK (validado) |
| Tijolos `(24, 23)` → Viga direita `(28, 19)` | `+64 px` (4 tiles) | `48 px` | `86,0 px` | OK (validado) |
| Grama `(33, 24)` → Viga direita `(32, 19)` | `+80 px` (5 tiles) | `16 px` | `72,5 px` | OK (validado) |
| Suspensa `(28, 24)` → Viga direita `(28, 19)` | `+80 px` (5 tiles) | `0 px` | `72,5 px` | OK (validado) |
| Viga `(21..25, 17)` → Esteira `(15..16, 15)` | `+32 px` (2 tiles) | `64 px` | `101,2 px` | OK (validado) |
| Esteira `(15, 15)` → Escada `(14, 12)` / Baú `(15, 10)` | `+32 a 80 px` | `0–16 px` | `72,5+ px` | OK (validado c/ esteira) |

### 4.4 Mecânicas de Precisão e Colisão

1. **Hitbox Perdoadora (*Forgiving Hitbox*):**
   - Sprite visual: `16 × 16 px`.
   - Hitbox física do herói: **`10 × 14 px`**, alinhada na **base central** do sprite (`offset_x = 3 px`, `offset_y = 2 px`). Isso evita colisões frustrantes causadas pelas orelhas/braços do personagem.
2. **Resolução de Colisão Separada por Eixo (AABB):**
   - **Passo 1 (Eixo X):** Aplica `x += vx * dt`, verifica colisão com tiles sólidos; se colidir, encosta na face lateral do tile e zera `vx`.
   - **Passo 2 (Eixo Y):** Guarda `prev_bottom = hitbox.bottom`, aplica `y += vy * dt`:
     - Se `vy > 0` (caindo): testa **sólidos** e **plataformas one-way** (estas apenas se `prev_bottom <= tile.top + 2` e o jogador não estiver em modo *drop-through*). Ao tocar, encosta no topo, zera `vy` e ativa `on_ground = True`.
     - Se `vy < 0` (subindo): testa apenas **sólidos**. Antes de zerar `vy`, aplica **Corner Correction** (se o canto esquerdo ou direito ultrapassar o bloco em até `4 px` e o espaço adjacente estiver livre, desloca `x` suavemente para fora da quina).
3. **Drop-Through em Plataformas One-Way:**
   - Pressionar `Baixo + Pulo` enquanto `on_ground` em uma plataforma one-way desativa colisão com one-ways por `0,15 s` (ou até sair da linha do tile) e aplica pequeno `vy = 40 px/s` para descer suavemente.
4. **Escalada em Escadas (`61`, `81`):**
   - Se a hitbox do herói sobrepor uma escada e o jogador apertar `Cima` (ou `Baixo` quando sobre o topo `61`), entra no estado `CLIMB`:
     - Desliga gravidade (`vy = 0`).
     - Puxa suavemente `hero.centerx` para o centro da coluna da escada (`lerp`).
     - `Cima`/`Baixo` move em `±CLIMB_SPEED`; `Esquerda`/`Direita` permite deslocamento lateral lento ou soltar a escada.
     - Apertar `Pulo` sai imediatamente da escada com impulso de salto normal.
     - Ao atingir acima do topo da escada (`61`), o personagem aterrissa suavemente sobre a plataforma adjacente.

### 4.5 Máquina de Estados e Animações do Herói

| Estado | Condição de Entrada | Sprite(s) | Cadência / Regra |
| :--- | :--- | :--- | :--- |
| `IDLE` | `on_ground` e `\|vx\| < 8 px/s` | `hero_stop` (após 3 s parado pode alternar para `hero` frontal) | Estático (ou leve respiração) |
| `WALK` | `on_ground` e `\|vx\| >= 8 px/s` | `hero_walk_0` → `hero_walk_1` → `hero_walk_2` → `hero_walk_1` | `10–12 FPS` (espelhado se `facing == -1`) |
| `JUMP` | `!on_ground` e `vy < 0` | `hero_jump` | Mantém `facing` da última direção |
| `FALL` | `!on_ground` e `vy >= 0` | `hero_jump` (ou `hero_walk_2` como pose de queda) | Mantém `facing` |
| `LAND` | Transição `!on_ground` → `on_ground` com `prev_vy > 180 px/s` | `hero_land` | Duração fixa de `0,08–0,10 s` (não trava o movimento!) |
| `CLIMB` | Agarrado em tile de escada (`61`/`81`) | Alternar `hero_walk_0` / `hero_walk_2` (ou `hero` espelhando) quando `\|vy\| > 0` | `8 FPS` enquanto se move; congela frame se parado na escada |
| `HURT` | Ao sofrer dano | `hero_land` / `hero_jump` + piscar (alpha/visibilidade) | Knockback por `0,20 s`; invulnerabilidade por `1,20 s` |
| `VICTORY` | Ao abrir o baú | `hero_jump` / `hero` (pulinho comemorativo) | Trava inputs de movimento |

---

## 5. Física, IA, Combate e Animações dos Inimigos

Os inimigos compartilham a mesma gravidade base (`GRAVITY = 1000 px/s²`) e resolução de colisão AABB com sólidos e plataformas one-way.

### 5.1 Sensor de Borda (*Ledge Detection*)
Para evitar que inimigos patrulheiros caiam sozinhos nos espinhos ou fora das plataformas suspensas:
- A cada passo, verificar se existe um tile sólido ou one-way logo abaixo do ponto frontal (`front_x = hitbox.right + 2` se indo à direita, `hitbox.left - 2` se à esquerda; `probe_y = hitbox.bottom + 2`).
- Se não houver piso adiante (ou houver parede sólida / tile de espinho `183`), o inimigo **inverte sua direção** (`dir *= -1`).

### 5.2 Inimigo 1 — Patrulheiro Saltitante (`enemy1`)

- **Spawns no mapa:** `(13, 22)` e `(23, 22)` — plataforma central de tijolos (`x = 12..24, y = 23`).
- **Hitbox:** `12 × 12 px` (ancorada na base central do sprite `16×16`).
- **Parâmetros Físicos:**
  - Velocidade de patrulha: `48 px/s`.
  - Pulo periódico: a cada `2,2–3,2 s` (com pequeno atraso aleatório entre os dois inimigos para não sincronizarem de forma artificial), ou quando o herói estiver a `< 72 px` no mesmo nível.
  - Telegrafia antes do pulo: pausa por `0,25 s` exibindo `enemy1_jump_1` (agachado), dando leitura visual clara ao jogador!
  - Impulso do pulo: `vy = -220 px/s` (altura ~`24 px`, 1,5 tile), mantendo leve velocidade horizontal (`35 px/s`) sem ultrapassar as bordas da plataforma.
- **Estados e Animações:**
  - `STOP`: `enemy1_stop_0` (pausa de `0,4 s` ao inverter direção na borda).
  - `WALK`: `enemy1_walk_0` ↔ `enemy1_walk_1` (`6 FPS`).
  - `WINDUP` / `LAND`: `enemy1_jump_1` (`0,25 s` antes de pular e `0,10 s` ao pousar).
  - `JUMP`: `enemy1_jump_0` (no ar).
- **Separação entre Patrulheiros (`resolve_enemy_collisions`):** Quando dois `Enemy1` se encontram na plataforma central, são separados lateralmente e invertem direção com breve pausa (`STOP`), evitando sobreposição visual.
- **Combate / Interação:**
  - **Stomp (pulo por cima):** Se o herói estiver caindo (`hero.vy > 0`) e `hero.prev_bottom <= enemy.hitbox.top + 6`, o `enemy1` é **derrotado** (efeito de partículas + som + quique do herói com `STOMP_BOUNCE_LOW/HIGH`).
  - **Contato lateral/inferior:** Causa 1 ponto de dano + knockback no herói.

### 5.3 Inimigo 2 — Besouro Blindado (`enemy2`)

- **Spawn no mapa:** `(32, 14)` — gôndola suspensa direita (`x = 27..33, y = 15`).
- **Hitbox:** `12 × 12 px` (base central).
- **Parâmetros Físicos e Ciclo de Comportamento:**
  - Velocidade de patrulha: `36 px/s` (mais lento e pesado que o `enemy1`).
  - Patrulha estritamente dentro dos limites da gôndola (`x = 27..33`), invertendo direção nas bordas.
  - Ciclo tático: alterna entre `WALK` (`2,5 s`), `STOP` (`0,8 s` alerta com `enemy2_stop_0/1`) e opcionalmente `PROTECTED` (`1,5 s` recolhido no casco se o herói estiver muito próximo por cima ou após receber o 1º golpe).
- **Combate em 2 Etapas (aproveitando todos os sprites da pasta):**
  1. **Vulnerável (`WALK` / `STOP`):** Ao levar um **stomp**, entra no estado `DOWN` (`enemy2_down`) por `2,5 s` (parado e atordoado; pisca nos últimos `0,6 s` antes de levantar). O herói quica para cima.
  2. **Atordoado (`DOWN`):** Um segundo **stomp** enquanto estiver `DOWN` o derrota (`DEAD` → `enemy2_dead`, faz um pequeno salto para cima `vy = -140 px/s`, desativa colisão e cai fora da tela).
  3. **Protegido (`PROTECTED` — `enemy2_protected`):** Casco fechado! Pisar sobre ele **não o mata** — apenas rebate o herói para cima com segurança (som metálico / faísca), sem dar dano ao herói, enquanto contato lateral continua causando dano.
- **Estados e Animações:**
  - `STOP`: `enemy2_stop_0` ↔ `enemy2_stop_1` (`4 FPS`).
  - `WALK`: `enemy2_walk_0` ↔ `enemy2_walk_1` (`5 FPS`).
  - `PROTECTED`: `enemy2_protected`.
  - `DOWN`: `enemy2_down`.
  - `DEAD`: `enemy2_dead`.

### 5.4 Entidades Ambientais Opcionais do Mapa

Presentes no `telaprincipal.csv`, podem ser implementadas como toque extra de vida ao cenário:
- **Aranha na Teia (`345` em `(2, 5)`):** Move-se suavemente em senoide vertical (`±12 px`) mantendo a teia esticada até o teto (puramente decorativa ou perigo se o jogador explorar o canto superior esquerdo).
- **Criatura Alada (`383` em `(1, 16)`):** Pode ficar pousada como decoração ou patrulhar em arco suave (`±24 px`) usando `tile_0383` e `tile_0384` de `Tiles/Transparent/`.
- **Caranguejo no Cano (`385` em `(39, 22)`):** Decoração estática / easter egg dentro da tubulação direita.

---

## 6. Objetivo Final: Mecânica do Baú (`trunk`) e Vitória

- **Localização no mapa:** `(8, 9)` (em pixels: `x = 128, y = 144`), sobre a plataforma `x = 6..15, y = 10`.
- **Hitbox de interação:** `16 × 16 px` (ou zona expandida `24 × 20 px` para facilitar ativação).
- **Estados:**
  - `CLOSED`: exibe `images/trunk/trunk.png`. Pode ter um leve brilho/partícula periódica subindo para chamar a atenção visual do jogador desde o início da fase.
  - `OPEN`: exibe `images/trunk/trunk_animation_1.png`.
- **Gatilho de Abertura (escolher 1 modo ou suportar ambos):**
  - **Recomendado (mais fluido):** Abre **automaticamente ao encostar** no baú (ou ao pressionar `E` / `Cima` quando próximo, exibindo um pequeno indicador `[E]` flutuante). Suportar abertura ao encostar garante conclusão intuitiva sem que o jogador fique parado sem saber qual tecla apertar.
- **Sequência de Vitória (`VICTORY`):**
  1. Muda sprite do baú para `trunk_animation_1.png`.
  2. Pausa o cronômetro da fase e congela/desativa inimigos.
  3. Herói realiza um pequeno pulo comemorativo (`hero_jump.png`).
  4. Dispara explosão de 20–30 partículas brancas (faíscas/estrelas) saindo do baú + efeito sonoro de vitória.
  5. Após `1,0 s` de celebração, exibe o overlay de **VITÓRIA** com:
     - Mensagem de conclusão (`"TESOURO ENCONTRADO! VOCÊ VENCEU!"`)
     - Tempo total (`MM:SS.cc`)
     - Inimigos derrotados e corações restantes
     - Atalhos: `[ENTER / R] Jogar Novamente` e `[ESC] Menu Principal`.

---

## 7. Sistemas Complementares (Polimento, UX e Game Feel)

### 7.1 Controles e Mapeamento de Teclado

| Ação | Teclas Principais | Teclas Alternativas |
| :--- | :--- | :--- |
| Mover para Esquerda | `←` (Seta Esquerda) | `A` |
| Mover para Direita | `→` (Seta Direita) | `D` |
| Pular | `Espaço` | `↑`, `W`, `Z`, `K` |
| Subir / Descer Escada | `↑` / `↓` | `W` / `S` |
| Descer Plataforma One-Way | `↓ + Espaço` | `S + Espaço` |
| Interagir com Baú (se manual) | `E` | `Enter` |
| Pausar / Voltar | `Esc` | `P` |
| Reinício Rápido da Fase | `R` | — |
| Mudo (Áudio) | `M` | — |
| Modo Debug (Hitboxes/FPS) | `F1` | — |

### 7.2 Vida, Dano, Invulnerabilidade e Respawn

- **Vida Máxima:** `3` corações (desenhados com `tile_0040.png` / `tile_0042.png` ou símbolos monocromáticos).
- **Ao tocar em inimigo:**
  - Perde `1` coração.
  - Recebe **knockback** afastando-se do inimigo (`vx = ±130 px/s`, `vy = -180 px/s`).
  - **Hitstop** de `0,05 s` + **Screen Shake** de `3 px` por `0,15 s`.
  - **Invulnerabilidade (i-frames)** de `1,20 s` com sprite piscando a cada `0,08 s`.
- **Ao tocar na lava (`tile 83`), nos espinhos (`tile 183`) ou cair abaixo da tela:**
  - Perde `1` coração + flash branco 1-bit + *hitstop* + *screen shake*.
  - Se ainda tiver vidas (`hp > 0`): reposiciona imediatamente o herói em segurança no **último bloco com física tocado** (`last_safe_pos`, centralizado sobre o tile caso tenha tocado apenas na borda) com `1,0 s` de invulnerabilidade.
  - Mesmo se cair na lava/espinhos durante *i-frames*, o herói nunca afunda — é devolvido imediatamente ao `last_safe_pos`.
- **Game Over (`hp == 0`):**
  - Transição imediata para tela `GAME_OVER` (inclusive sem ser bloqueada por *hitstop*) com opção instantânea de reiniciar (`R` ou `Enter`).

### 7.3 Fluxo de Telas (Estados Globais do Jogo)

```text
[MENU] ──(Enter/Espaço)──► [PLAYING] ◄──(P/Esc)──► [PAUSED]
                               │
                  ┌────────────┴────────────┐
                  ▼ (hp == 0)               ▼ (baú aberto)
             [GAME_OVER]                [VICTORY]
                  │                         │
                  └────(R / Enter)──────────┘
                            │
                            ▼
                        [PLAYING] (reset limpo da fase)
```

- **`MENU`:** Fundo com o próprio mapa vivo (ventiladores, vegetação, lava e criaturas ambientais animados) levemente escurecido, sprites ampliados do herói e do baú, controles resumidos, melhor tempo da sessão (`best_time`, quando já vencido) e prompt piscante `> PRESSIONE ENTER OU ESPACO <`.
- **`PLAYING`:** Jogo ativo + HUD discreto.
- **`PAUSED`:** Overlay semitransparente escuro com `CONTINUAR`, `REINICIAR (R)`, `ALTERNAR AUDIO (M)` e `VOLTAR AO MENU (Q)`.
- **`GAME_OVER` / `VICTORY`:** Estatísticas da tentativa, destaque `* NOVO RECORDE *` quando supera o `best_time` e reinício imediato (sem latência).

### 7.4 HUD Minimalista 1-Bit

Para não obstruir a área jogável nem os 4 ventiladores do canto superior direito (`x = 36..39, y = 0..3`):
- Posicionado discretamente sobre a linha sólida do teto (`y = 0..16 px`):
  - **Canto superior esquerdo (`x = 8, y = 0`):** Corações de vida (`3 × 16px`, usando `images/ui/heart_full.png` e `heart_empty.png`).
  - **Centro superior (`x = 320`):** Cronômetro (`00:00.0`).
  - **Topo direito sobre teto sólido (`x = 466..574`, antes dos ventiladores):** Inimigos derrotados (`K:x/3`) e indicador de som (`M:ON` / `M:OFF`).

### 7.5 Juice (Feedback Visual e Sonoro 1-Bit)

- **Sistema de Partículas (`particles.py`):** Pequenos quadrados brancos (`2×2` ou `3×3 px`) com vida útil curta (`0,15–0,45 s`) e gravidade leve:
  - *Corrida:* 1 partícula atrás dos pés a cada `0,15 s`.
  - *Pulo / Aterrissagem:* 4–6 partículas saindo lateralmente da base dos pés.
  - *Stomp / Inimigo derrotado:* 8–10 partículas em explosão radial.
  - *Abertura do Baú:* 25–30 partículas em fonte subindo e brilhando.
- **Micro Screen Shake:** Desloca a câmera/blit em `(-3..+3 px)` durante `0,12–0,18 s` em impactos (dano, espinhos, stomp).
- **Hitstop:** Congela o `update` das entidades por `0,04–0,06 s` ao esmagar um inimigo ou sofrer dano, dando sensação tátil de impacto.
- **Áudio Retrô (pasta `sounds/` para Pygame Zero):**
  - Sons curtos estilo chiptune/1-bit (`.wav`, geráveis com script Python usando ondas quadradas/ruído ou ferramentas como *sfxr/jsfxr*):
    - `jump.wav`, `land.wav`, `stomp.wav`, `shield_bounce.wav`, `hurt.wav`, `chest_open.wav`, `victory.wav`, `gameover.wav`.
  - Todo acesso a som deve ser protegido (ex: só tocar se o arquivo existir e `muted == False`), garantindo que o jogo nunca trave por falta de áudio ou dispositivo de som.

### 7.6 Modo Debug (`F1`)

Fundamental para calibrar física e colisões durante o desenvolvimento:
- Retângulos coloridos das hitboxes:
  - **Verde:** Herói
  - **Vermelho:** Inimigos
  - **Azul:** Tiles sólidos
  - **Amarelo:** Plataformas one-way e esteira
  - **Ciano:** Escadas
  - **Magenta:** Espinhos (hazards) e Baú
- Texto compacto de telemetria: `FPS`, `(x, y)`, `(vx, vy)`, `state`, `on_ground`, `coyote`, `jump_buffer`.

---

## 8. Arquitetura de Código Implementada

O projeto foi estruturado de forma modular, testável e **100% compatível com `./run_safe.sh` (`pgzrun intro.py`)**, com `intro.py` como ponto de entrada fino:

```text
/home/joao/Phyton_game/
├── intro.py                 # Ponto de entrada Pygame Zero (WIDTH, HEIGHT, update(dt), draw(), edge triggers)
├── context.md               # Este documento de especificação e changelog
├── telaprincipal.csv        # Dados do nível
├── run_safe.sh              # Executor seguro (auto-detecta .venv/bin/pgzrun ou pgzrun global)
├── requirements.txt         # Dependências Python (`pgzero`, `pygame`)
├── README.md                # Documentação de uso, controles e testes
├── sounds/                  # 8 efeitos sonoros 1-bit (.wav)
├── tests/
│   └── test_game.py         # Suíte automatizada com 20 testes unitários e playthrough ponta a ponta
└── game/
    ├── __init__.py
    ├── settings.py          # Constantes de tela, física, esteira, lava, inimigos e conjuntos de Tile IDs
    ├── physics.py           # Retângulo AABB `FRect` em float (desacoplado do display pygame)
    ├── assets.py            # Loader com cache de pygame.Surface, transparência, flip horizontal e wrap animado
    ├── level.py             # CSV, spawns, consultas de colisão, cache estático e 35 tiles animados do cenário
    ├── player.py            # Física midpoint, Coyote/Buffer/Corner Correction, escadas, respawn seguro e animações
    ├── enemies.py           # Enemy1 (saltitante), Enemy2 (blindado), separação entre patrulheiros e ambientais
    ├── chest.py             # Entidade do baú (fechado/aberto, brilho periódico, zona de gatilho, partículas)
    ├── particles.py         # Partículas 1-bit + screen shake + hitstop + flash de dano
    ├── sound.py             # Gerenciador seguro de áudio retrô com mute e proteção contra falhas de dispositivo
    ├── session.py           # Máquina de estados globais, cronômetro, best_time e orquestração da partida
    └── ui.py                # Renderização em camadas, HUD 1-bit, telas de Menu/Pausa/Game Over/Vitória e Debug (F1)
```

### Boas Práticas Específicas para `Pygame Zero`
- Declarar `def update(dt):` (com o parâmetro `dt`!) — o Pygame Zero passa automaticamente o tempo decorrido em segundos entre frames.
- Para detectar "tecla pressionada neste frame" (*edge trigger*, essencial para *Jump Buffering* e *Variable Jump Height*): usar `on_key_down(key)` e `on_key_up(key)` em `intro.py`, repassando eventos para o `Player` e para o controlador de telas, enquanto o movimento contínuo lê `keyboard.left` / `keyboard.right` / `keyboard.a` / `keyboard.d`.
- Usar `pygame.Rect` ou um `FRect` próprio em `float` para todas as colisões AABB.

---

## 9. Plano de Implementação Sugerido (Milestones)

1. **Fase 1 — Base, Assets e Mapa:**
   - Criar `game/settings.py`, `game/assets.py` (com correção de transparência do `enemy2` e cache de flip) e `game/level.py` (separando sólidos, one-ways, escadas, espinhos e removendo tiles de spawn do grid).
2. **Fase 2 — Física de Movimento Fluido do Herói:**
   - Implementar `game/player.py` com aceleração/desaceleração, colisão por eixo, *Coyote Time*, *Jump Buffer*, *Variable Jump Height*, *Apex Gravity*, *Corner Correction*, *Drop-Through* e escalada em escadas.
   - Validar todos os 7 saltos críticos da fase com o modo Debug (`F1`) ligado.
3. **Fase 3 — Animações do Herói e Partículas:**
   - Integrar todos os 7 sprites de `images/hero/` com máquina de estados, espelhamento horizontal e partículas de corrida/pulo/pouso.
4. **Fase 4 — Inimigos e Combate:**
   - Implementar `Enemy1` (patrulha + salto telegrafado + stomp) e `Enemy2` (patrulha + casco protegido + atordoamento + derrota em 2 golpes), além do sistema de dano/vidas/invulnerabilidade e espinhos.
5. **Fase 5 — Baú, Fluxo de Telas e Polimento:**
   - Implementar o Baú em `(8, 9)` com abertura (`trunk_animation_1.png`), telas `MENU`, `PAUSED`, `GAME_OVER`, `VICTORY`, HUD 1-bit, *screen shake*, *hitstop* e efeitos sonoros retrô.

---

## 10. Checklist de Validação (Critérios de Aceitação — 100% Concluídos)

- [x] O mapa `telaprincipal.csv` carrega sem tiles de spawn estáticos duplicados (`300`, `323`, `360`, `389`) nem ambientais duplicados (`345`, `383`, `385`).
- [x] Todos os sprites (`hero`, `enemy1`, `enemy2`, `trunk`, `ui`, `ambient`, `tiles_anim`) renderizam **sem fundo preto cobrindo o cenário** e na ordem correta de camadas.
- [x] O herói consegue completar todo o percurso do spawn `(2, 24)` — saltando sobre a lava `(6..11, 26)` e atravessando a esteira rolante `(15..16, 15)` — até o baú `(8, 9)` de forma fluida, sem travar em quinas (validado pelo teste ponta a ponta em `tests/test_game.py`).
- [x] Pulo curto vs pulo longo (*Variable Jump Height*), *Coyote Time*, *Jump Buffering*, *Corner Correction* e integração midpoint funcionam de forma perceptível e consistente.
- [x] Plataformas one-way permitem atravessar por baixo e descer com `Baixo + Pulo`; esteira (`124`/`126`) empurra para frente (`+45 px/s`); escadas permitem subir/descer suavemente e travam no topo de escadas isoladas.
- [x] Inimigos respeitam as bordas de suas plataformas (*ledge detection*), não se sobrepõem (`resolve_enemy_collisions`), executam todas as suas animações e respondem corretamente a *stomp*, casco protegido e dano.
- [x] Lava (`83`, sem colisão sólida) e espinhos (`183`) causam dano justo, devolvem o herói ao último bloco físico tocado e nunca travam o jogador em loop de morte ou afundamento.
- [x] Todas as animações de cenário (plantas, grama, 5 ventiladores 2×2, lava ondulada, esteira rolante e plantinhas no cano) funcionam em tempo real com sprites transparentes.
- [x] Ao alcançar e abrir o baú em `(8, 9)`, o sprite troca para `trunk_animation_1.png`, dispara a celebração, registra o melhor tempo (`best_time`) e exibe a tela de Vitória com opção funcional de reiniciar a partida.
- [x] Suíte automatizada `tests/test_game.py` validada com **`20/20` testes passando** (`python3 -m unittest discover -s tests -v`) e boot verificado em `pygame 2.5.2` / `pgzrun`.

---

## 11. Histórico de Mudanças (Changelog)

### Fase Base — Implementação Completa do Projeto
- Criada arquitetura modular em `game/` (`settings.py`, `physics.py`, `assets.py`, `level.py`, `player.py`, `enemies.py`, `chest.py`, `particles.py`, `sound.py`, `session.py`, `ui.py`) e refatorado `intro.py` como ponto de entrada fino compatível com `pgzrun`.
- Substituídos os 7 sprites opacos de `images/enemy/enemy2_*.png` pelas versões transparentes do pacote Kenney (`tile_0360..0366.png`) e copiados ícones de coração (`images/ui/`) e entidades ambientais (`images/ambient/`).
- Gerados 8 efeitos sonoros chiptune 1-bit em `sounds/` (`jump`, `land`, `stomp`, `shield_bounce`, `hurt`, `chest_open`, `victory`, `gameover`).
- Implementada integração **midpoint** no eixo Y para altura exata de salto (~85 px) independente de taxa de quadros.

### Refinamentos de Jogabilidade, UI e Infraestrutura
- Corrigido o topo de escadas isoladas (`(14, 21..22)`) para manter o herói apoiado no último degrau ao segurar `Cima`, mantendo saída fluida para a plataforma do baú na escada `(14, 11..12)`.
- Adicionada separação automática entre inimigos patrulheiros (`resolve_enemy_collisions`) para evitar sobreposição dos dois `Enemy1`.
- Adicionados flash branco 1-bit de impacto ao sofrer dano (`flash_timer`), sistema de melhor tempo da sessão (`best_time` / `* NOVO RECORDE *`) e prompt piscante retrô no Menu.
- Atualizado `run_safe.sh` para localizar automaticamente `.venv/bin/pgzrun` ou `pgzrun` global, adicionados `requirements.txt`, `.gitignore`, `README.md` e suíte `tests/test_game.py`.

### Animações de Cenário (Transparentes) e Ajuste do HUD
- Extraídos e gerados 24 sprites transparentes em `images/tiles_anim/` a partir de `Transparent.zip`, integrados via `AnimatedTile` (`game/level.py`) e `AssetManager.get_anim_tile()` (`game/assets.py`):
  - **Vegetação (`36`, `37`, `38`):** plantas de 2 folhas (`plant_0/1`) e tufos de grama (`grass_0/1` com `tile_0018`) balançando com defasagem de fase.
  - **Ventiladores 2×2 (`327, 328, 347, 348`):** rotação sincronizada por quadrante (`fan_*_0/1` com `287, 288, 307, 308`) a `10 FPS` nas 5 turbinas do mapa.
  - **Superfície de Lava (`83`):** 8 frames de rolagem horizontal contínua (`wave_0/1` com `tile_0083`/`tile_0085` e *wrap* `shift_x`) a `10 FPS`.
  - **Esteira Rolante (`124`, `126`):** 4 frames (`conveyor_l_0..3`, `conveyor_r_0..3`) a `12 FPS` com dentes superiores e barras avançando para frente (`+X`).
  - **Plantinhas sobre o Cano (`17` em `(21, 3)` e `(24, 3)`):** 2 frames (`pipe_plant_0/1`) a `3.2 FPS`.
- Reposicionado o bloco direito do HUD (`x = 466..574`) sobre o teto sólido para deixar os 4 ventiladores do topo direito 100% visíveis.

### Física da Esteira e Conversão do `tile_0083` em Lava Letal
- Ativada a física de empuxo horizontal da esteira (`CONVEYOR_SPEED = 45.0 px/s`) em `game/settings.py` e ampliada `Level.get_conveyor_push()` para detectar toda a base dos pés sobre `124`/`126`.
- Removido `tile_0083` (`x = 6..11, y = 26`) de `SOLID_TILES` e convertido em **lava letal** (`LAVA_TILES` / `HAZARD_TILES`, sem colisão sólida): ao cair na lava, o herói sofre dano e retorna imediatamente ao último bloco físico tocado (`last_safe_pos`, centralizado com segurança mesmo se tocou apenas na borda e protegido contra afundamento durante *i-frames*).
- Atualizados e validados todos os `20/20` testes em `tests/test_game.py`, incluindo o percurso completo saltando sobre o fosso de lava até o baú.
