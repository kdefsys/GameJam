import pygame
import sys

# Configuración general
ANCHO, ALTO = 960, 540
FPS = 60

def main():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Tres personas hacen un tigre")
    reloj = pygame.time.Clock()
    fuente = pygame.font.SysFont("arial", 28)

    estado = "MENU"  # MENU, JUGANDO, VICTORIA, DERROTA

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if evento.type == pygame.KEYDOWN:
                if estado == "MENU" and evento.key == pygame.K_SPACE:
                    estado = "JUGANDO"

        pantalla.fill((25, 28, 36))

        if estado == "MENU":
            texto = fuente.render("Presiona ESPACIO para iniciar", True, (240, 240, 240))
            pantalla.blit(texto, (ANCHO // 2 - texto.get_width() // 2, ALTO // 2))
        elif estado == "JUGANDO":
            texto = fuente.render("Juego en curso...", True, (120, 220, 150))
            pantalla.blit(texto, (ANCHO // 2 - texto.get_width() // 2, ALTO // 2))

        pygame.display.flip()
        reloj.tick(FPS)

if __name__ == "__main__":
    main()
