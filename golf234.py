import pygame
import math
import sys
import os

pygame.init()

WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Mini Golf - 5 Levels")

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BROWN = (139, 69, 19)
TREE_GREEN = (34, 100, 34)

clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 28)


# ----------------- کلاس توپ -----------------
class Ball:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 14
        self.vx = 0
        self.vy = 0

    def update(self):
        self.x += self.vx
        self.y += self.vy

        friction = 0.95
        self.vx *= friction
        self.vy *= friction

        if abs(self.vx) < 0.05:
            self.vx = 0
        if abs(self.vy) < 0.05:
            self.vy = 0

        # برخورد با دیوارها
        if self.x - self.radius < 0:
            self.x = self.radius
            self.vx = -self.vx * 0.3
        if self.x + self.radius > WIDTH:
            self.x = WIDTH - self.radius
            self.vx = -self.vx * 0.3
        if self.y - self.radius < 0:
            self.y = self.radius
            self.vy = -self.vy * 0.3
        if self.y + self.radius > HEIGHT:
            self.y = HEIGHT - self.radius
            self.vy = -self.vy * 0.3

    def draw(self, surface):
        pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (220, 220, 220), (int(self.x-5), int(self.y-5)), self.radius//2)


# ----------------- کلاس حفره -----------------
class Hole:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 18

    def draw(self, surface):
        pygame.draw.circle(surface, BLACK, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (30, 30, 30), (int(self.x), int(self.y)), self.radius - 7)

    def check_in_hole(self, ball):
        dx = self.x - ball.x
        dy = self.y - ball.y
        distance = math.hypot(dx, dy)
        speed = math.hypot(ball.vx, ball.vy)
        return distance < self.radius and speed < 7


# ----------------- کلاس درخت -----------------
class Tree:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 28

    def draw(self, surface):
        pygame.draw.rect(surface, BROWN, (self.x - 6, self.y + 15, 12, 40))
        pygame.draw.circle(surface, TREE_GREEN, (self.x, self.y), self.radius)
        pygame.draw.circle(surface, (20, 80, 20), (self.x - 15, self.y + 5), 20)
        pygame.draw.circle(surface, (20, 90, 20), (self.x + 15, self.y + 5), 20)
        pygame.draw.circle(surface, TREE_GREEN, (self.x, self.y - 15), 18)

    def collide(self, ball):
        dx = ball.x - self.x
        dy = ball.y - self.y
        distance = math.sqrt(dx*dx + dy*dy)
        min_dist = self.radius + ball.radius
        if distance < min_dist:
            overlap = min_dist - distance
            if distance != 0:
                ball.x += (dx / distance) * overlap
                ball.y += (dy / distance) * overlap
            else:
                ball.x += min_dist
                ball.y += 0

            normal_x = dx / distance if distance != 0 else 1
            normal_y = dy / distance if distance != 0 else 0

            dot = ball.vx * normal_x + ball.vy * normal_y

            ball.vx = ball.vx - 2 * dot * normal_x
            ball.vy = ball.vy - 2 * dot * normal_y

            ball.vx *= 0.3
            ball.vy *= 0.3


# ----------------- کلاس آب -----------------
class Water:
    def __init__(self, ellipses, image):
        self.ellipses = ellipses
        self.image = image

    def draw(self, surface):
        for e in self.ellipses:
            img_scaled = pygame.transform.smoothscale(self.image, (e[2], e[3]))
            surface.blit(img_scaled, (e[0], e[1]))

    def check_ball_in_water(self, ball):
        for e in self.ellipses:
            ellipse_rect = pygame.Rect(e)
            cx = ellipse_rect.x + ellipse_rect.width / 2
            cy = ellipse_rect.y + ellipse_rect.height / 2
            rx = ellipse_rect.width / 2
            ry = ellipse_rect.height / 2
            dx = ball.x - cx
            dy = ball.y - cy
            if (dx*dx) / (rx*rx) + (dy*dy) / (ry*ry) <= 1:
                return True
        return False


# ----------------- کلاس شن -----------------
class SandTrap:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, surface):
        pygame.draw.rect(surface, (237, 201, 175), self.rect)
        for i in range(0, self.rect.width, 8):
            pygame.draw.line(surface, (210, 180, 140),
                             (self.rect.x+i, self.rect.y),
                             (self.rect.x+i, self.rect.y+self.rect.height), 1)

    def slow_ball(self, ball):
        if self.rect.collidepoint(ball.x, ball.y):
            ball.vx *= 0.5
            ball.vy *= 0.5


# ----------------- کلاس لول -----------------
class Level:
    def __init__(self, start_pos, hole_pos, trees, water_ellipses, sand_areas, bg_color, water_img_path):
        self.start_pos = start_pos
        self.hole_pos = hole_pos
        self.trees = trees

        # بارگذاری یا ساختن عکس آب
        if os.path.exists(water_img_path):
            water_image = pygame.image.load(water_img_path).convert_alpha()
        else:
            water_image = pygame.Surface((100, 60), pygame.SRCALPHA)
            water_image.fill((0, 0, 255, 120))  # آبی نیمه‌شفاف
        self.water = Water(water_ellipses, water_image)

        self.sand_areas = sand_areas

        # بک‌گراند رنگی
        self.background = pygame.Surface((WIDTH, HEIGHT))
        self.background.fill(bg_color)


# ----------------- تابع اصلی بازی -----------------
def main():
    levels = [
        Level((100, HEIGHT//2), (WIDTH - 120, HEIGHT//2),
              [Tree(350, 280), Tree(600, 350)],
              [(450, 300, 150, 90)],
              [SandTrap(200, 450, 180, 50)],
              (144, 238, 144), "water.jpg"),  # سبز روشن

        Level((80, 100), (WIDTH - 100, HEIGHT - 100),
              [Tree(250, 150), Tree(700, 450), Tree(550, 200)],
              [(400, 400, 220, 90)],
              [SandTrap(600, 100, 120, 40)],
              (173, 216, 230), "water.jpg"),  # آبی روشن

        Level((50, 50), (WIDTH - 90, HEIGHT - 90),
              [Tree(300, 200), Tree(650, 350), Tree(450, 150)],
              [(400, 250, 180, 100), (700, 450, 140, 70)],
              [SandTrap(550, 500, 200, 40)],
              (255, 255, 150), "water.jpg"),  # زرد

        Level((120, 400), (WIDTH - 150, 120),
              [Tree(500, 200), Tree(400, 400), Tree(650, 450)],
              [(300, 350, 200, 120)],
              [SandTrap(100, 200, 150, 40)],
              (255, 182, 193), "water.jpg"),  # صورتی

        Level((80, 80), (WIDTH - 130, HEIGHT - 150),
              [Tree(600, 350), Tree(400, 250)],
              [(450, 300, 180, 100), (700, 400, 130, 80)],
              [SandTrap(250, 400, 180, 50)],
              (211, 211, 100), "water.jpg"),  # خاکستری
    ]

    current_level_index = 0
    level = levels[current_level_index]

    ball = Ball(*level.start_pos)
    hole = Hole(*level.hole_pos)

    stroke_count = 0
    shooting = False
    start_pos = (0, 0)
    won = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if not won:
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if ball.vx == 0 and ball.vy == 0:
                        shooting = True
                        start_pos = pygame.mouse.get_pos()

                if event.type == pygame.MOUSEBUTTONUP:
                    if shooting:
                        end_pos = pygame.mouse.get_pos()
                        dx = start_pos[0] - end_pos[0]
                        dy = start_pos[1] - end_pos[1]

                        distance = math.sqrt(dx*dx + dy*dy)
                        power = min(distance / 6, 25)
                        angle = math.atan2(dy, dx)
                        ball.vx = math.cos(angle) * power
                        ball.vy = math.sin(angle) * power
                        stroke_count += 1
                        shooting = False

            else:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    current_level_index += 1
                    if current_level_index >= len(levels):
                        current_level_index = 0
                    level = levels[current_level_index]
                    ball = Ball(*level.start_pos)
                    hole = Hole(*level.hole_pos)
                    stroke_count = 0
                    won = False

        if not won:
            ball.update()

            for tree in level.trees:
                tree.collide(ball)

            if level.water.check_ball_in_water(ball):
                ball.x, ball.y = level.start_pos
                ball.vx = 0
                ball.vy = 0
                # برای جریمه میشه stroke_count += 1 هم گذاشت

            for sand in level.sand_areas:
                sand.slow_ball(ball)

            if hole.check_in_hole(ball):
                won = True
                ball.vx = 0
                ball.vy = 0

        # رسم
        screen.blit(level.background, (0, 0))
        level.water.draw(screen)

        for sand in level.sand_areas:
            sand.draw(screen)

        for tree in level.trees:
            tree.draw(screen)

        hole.draw(screen)
        ball.draw(screen)

        if shooting:
            mouse_pos = pygame.mouse.get_pos()
            pygame.draw.line(screen, RED, (int(ball.x), int(ball.y)), mouse_pos, 3)

        stroke_text = font.render(f"Strokes: {stroke_count}", True, BLACK)
        screen.blit(stroke_text, (15, 15))

        level_text = font.render(f"Level: {current_level_index + 1} / {len(levels)}", True, BLACK)
        screen.blit(level_text, (WIDTH - level_text.get_width() - 15, 15))

        if won:
            win_text = font.render(f"Level Complete in {stroke_count} strokes! Press ENTER", True, RED)
            screen.blit(win_text, (WIDTH // 2 - win_text.get_width() // 2, HEIGHT // 2))

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
