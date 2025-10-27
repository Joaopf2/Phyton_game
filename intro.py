import pgzrun
import csv
import os

# Configurações
WIDTH = 640
HEIGHT = 480
TILE_SIZE = 16


hero = Actor('hero/hero', (WIDTH // 3, HEIGHT // 2))










# Carrega o cenário do arquivo CSV
def load_scenario(filename):
    scenario = []
    with open(filename, 'r') as file:
        reader = csv.reader(file)
        for row in reader:
            int_row = [int(cell) if cell != '' else -1 for cell in row]
            scenario.append(int_row)
    return scenario

map_data = load_scenario('telaprincipal.csv')

# Carrega automaticamente todas as imagens da pasta images/tiles/
def load_tile_images():
    tile_images = {}
    tiles_folder = 'images/tiles'
    
    # Verifica se a pasta existe
    if not os.path.exists(tiles_folder):
        print(f"AVISO: Pasta '{tiles_folder}' não encontrada!")
        return tile_images
    
    # Verifica quais imagens existem na pasta images/tiles/
    for file in os.listdir(tiles_folder):
        if file.startswith('tile_') and file.endswith('.png'):
            # Extrai o ID do nome do arquivo
            try:
                tile_id = int(file[5:9])  # Pega os 4 dígitos após "tile_"
                image_name = os.path.join('tiles', file[:-4])  # Caminho relativo: 'tiles/tile_XXXX'
                tile_images[tile_id] = image_name
                print(f"Carregado: {file} -> ID {tile_id}")
            except ValueError:
                print(f"Arquivo com nome inválido: {file}")
    
    print(f"Total de tiles carregados: {len(tile_images)}")
    return tile_images

tile_images = load_tile_images()

def draw():
    screen.clear()
    screen.fill((0, 0, 0))
    hero.draw()

    for y, row in enumerate(map_data):
        for x, tile_id in enumerate(row):
            if tile_id != -1:
                image_name = tile_images.get(tile_id)
                if image_name:
                    try:
                        screen.blit(image_name, (x * TILE_SIZE, y * TILE_SIZE))
                    except:
                        # Placeholder se houver erro no carregamento
                        rect = Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                        screen.draw.filled_rect(rect, (100, 100, 100))
                        screen.draw.text("ERR", (x * TILE_SIZE + 5, y * TILE_SIZE + 5), color=(255, 0, 0))
                else:
                    # Tile sem imagem - desenha placeholder
                    rect = Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    screen.draw.filled_rect(rect, (50, 50, 50))
                    screen.draw.text(str(tile_id), (x * TILE_SIZE + 5, y * TILE_SIZE + 5), color=(255, 255, 0))

def update():
    pass

def on_mouse_down(pos):
    x, y = pos
    tile_x = x // TILE_SIZE
    tile_y = y // TILE_SIZE
    
    if 0 <= tile_y < len(map_data) and 0 <= tile_x < len(map_data[tile_y]):
        tile_id = map_data[tile_y][tile_x]
        has_image = tile_id in tile_images
        image_name = tile_images.get(tile_id, "Nenhuma")
        print(f"Tile ({tile_x}, {tile_y}): ID = {tile_id}, Imagem = {image_name}")

pgzrun.go()