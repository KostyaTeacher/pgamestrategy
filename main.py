import pygame
import math
import random
import sys
from enum import Enum

# Ініціалізація Pygame
pygame.init()
pygame.mixer.init()

try:
    pygame.mixer.music.load('music/background.mp3')
    pygame.mixer.music.set_volume(0.3)  # 30% гучність
    pygame.mixer.music.play(-1)  # -1 означає безкінечне повторення

    # Завантаження звукових ефектів
    shoot_sound = pygame.mixer.Sound('sounds/shoot.mp3')
    explosion_sound = pygame.mixer.Sound('sounds/explosion.mp3')
    build_sound = pygame.mixer.Sound('sounds/build.mp3')
    damage_sound = pygame.mixer.Sound('sounds/damage.mp3')

    # Налаштування гучності звукових ефектів
    shoot_sound.set_volume(0.7)
    explosion_sound.set_volume(0.7)
    build_sound.set_volume(0.6)
    damage_sound.set_volume(1)

except Exception as e:
    print(f"Не вдалося завантажити аудіо: {e}")
    # Створюємо заглушки, щоб уникнути помилок
    class DummySound:
        def play(self): pass
    shoot_sound = explosion_sound = build_sound = damage_sound = DummySound()


# Константи
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900
FPS = 60

# Кольори
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_BLUE = (173, 216, 230)
ORANGE = (255, 165, 0)


# Стани гри
class GameState(Enum):
    MENU = 1
    BUILDING = 2
    DEFENSE = 3
    GAME_OVER = 4


# Типи блоків
class BlockType(Enum):
    WALL = 1
    TURRET = 2
    GENERATOR = 3
    REPAIR = 4


# Клас кнопки
class Button:
    def __init__(self, x, y, width, height, text, color, text_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.text_color = text_color
        self.font = pygame.font.Font(None, 36)

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, BLACK, self.rect, 2)
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)


# Клас блока оборони
class DefenseBlock:
    def __init__(self, x, y, block_type):
        self.x = x
        self.y = y
        self.type = block_type
        self.health = 100
        self.max_health = 100
        self.last_shot = 0
        self.range = 100 if block_type == BlockType.TURRET else 0
        self.damage = 25 if block_type == BlockType.TURRET else 0
        # Головний генератор дає 25, інші 10
        self.is_main_generator = False
        self.income = 10 if block_type == BlockType.GENERATOR else 0
        self.upgraded = False  # Чи був покращений генератор

    def draw(self, screen):
        colors = {
            BlockType.WALL: GRAY,
            BlockType.TURRET: RED,
            BlockType.GENERATOR: YELLOW,
            BlockType.REPAIR: GREEN
        }

        pygame.draw.rect(screen, colors[self.type],
                         (self.x * 40, self.y * 40, 40, 40))
        pygame.draw.rect(screen, BLACK,
                         (self.x * 40, self.y * 40, 40, 40), 2)

        # Показуємо здоров'я
        if self.health < self.max_health:
            health_bar_width = 36 * (self.health / self.max_health)
            pygame.draw.rect(screen, RED,
                             (self.x * 40 + 2, self.y * 40 - 8, 36, 4))
            pygame.draw.rect(screen, GREEN,
                             (self.x * 40 + 2, self.y * 40 - 8, health_bar_width, 4))

    def can_shoot(self):
        return (self.type == BlockType.TURRET and
                pygame.time.get_ticks() - self.last_shot > 1000)

    def shoot(self):
        self.last_shot = pygame.time.get_ticks()
        shoot_sound.play()


# Клас вірусу
class Virus:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.target_x = SCREEN_WIDTH // 2
        self.target_y = SCREEN_HEIGHT // 2
        self.speed = 1
        self.health = 50
        self.max_health = 50
        self.damage = 10

    def update(self):
        # Рух до центру
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance = math.sqrt(dx * dx + dy * dy)

        if distance > 0:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed

    def draw(self, screen):
        pygame.draw.circle(screen, PURPLE, (int(self.x), int(self.y)), 15)
        pygame.draw.circle(screen, BLACK, (int(self.x), int(self.y)), 15, 2)

        # Показуємо здоров'я
        if self.health < self.max_health:
            health_bar_width = 30 * (self.health / self.max_health)
            pygame.draw.rect(screen, RED,
                             (self.x - 15, self.y - 25, 30, 4))
            pygame.draw.rect(screen, GREEN,
                             (self.x - 15, self.y - 25, health_bar_width, 4))


# Клас снаряда
class Bullet:
    def __init__(self, x, y, target_x, target_y):
        self.x = x
        self.y = y
        dx = target_x - x
        dy = target_y - y
        distance = math.sqrt(dx * dx + dy * dy)
        self.vel_x = (dx / distance) * 5
        self.vel_y = (dy / distance) * 5
        self.damage = 25
        self.exploded = False

    def update(self):
        self.x += self.vel_x
        self.y += self.vel_y

    def draw(self, screen):
        if not self.exploded:
            pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y)), 3)
        if self.exploded:
            # Маленька анімація вибуху
            pygame.draw.circle(screen, (255, 165, 0, 128), (int(self.x), int(self.y)), 8)
            pygame.draw.circle(screen, (255, 69, 0, 128), (int(self.x), int(self.y)), 5)
            explosion_sound.play()
            self.exploded = False  # Щоб звук не програвався кожен кадр


# Основний клас гри
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("PYGAME TOWER DEFENCE BY KOSTYA")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.last_damage_sound = 0  # Для запобігання спаму звуком пошкодження
        self.last_income_time = 0    # Час останньої генерації ресурсів
        
        # Налаштування логування
        print("=" * 50)
        print("ПОЧАТОК ГРИ")
        print("=" * 50)
        
        # Ініціалізація стану гри
        self.state = GameState.MENU
        self.selected_block = BlockType.WALL
        self.resources = 100
        self.day_count = 1
        self.core_health = 100

        # Ігрові об'єкти
        self.defense_blocks = []
        self.viruses = []
        self.bullets = []

        # Кнопки меню
        self.menu_buttons = [
            Button(SCREEN_WIDTH // 2 - 100, 300, 200, 50, "Почати гру", GREEN, BLACK),
            Button(SCREEN_WIDTH // 2 - 100, 370, 200, 50, "Вихід", RED, WHITE)
        ]

        # Кнопки будівництва
        self.build_buttons = [
            Button(20, SCREEN_HEIGHT - 120, 200, 30, "Стіна (10)", GRAY, BLACK),
            Button(250, SCREEN_HEIGHT - 120, 200, 30, "Турель (25)", RED, WHITE),
            Button(480, SCREEN_HEIGHT - 120, 200, 30, "Генератор (30)", YELLOW, BLACK),
            Button(730, SCREEN_HEIGHT - 120, 200, 30, "Ремонт (20)", GREEN, BLACK),
            Button(SCREEN_WIDTH - 150, SCREEN_HEIGHT - 50, 130, 40, "Почати ніч", BLUE, WHITE),
            # Кнопки апгрейдів
            Button(20, SCREEN_HEIGHT - 180, 300, 30, "+ Сила пострілу (50)", ORANGE, BLACK),
            Button(350, SCREEN_HEIGHT - 180, 300, 30, "+ Дальність (50)", PURPLE, WHITE),
            Button(700, SCREEN_HEIGHT - 180, 300, 30, "+ Дохід (50)", LIGHT_BLUE, BLACK)
        ]
        
        # Модифікатори апгрейдів
        self.damage_multiplier = 1.0
        self.range_multiplier = 1.0
        self.income_multiplier = 1.0

        # Ціни блоків
        self.block_costs = {
            BlockType.WALL: 10,
            BlockType.TURRET: 25,
            BlockType.GENERATOR: 30,
            BlockType.REPAIR: 20
        }

        # Додаємо основний блок (ядро системи)
        core_x, core_y = SCREEN_WIDTH // 80, SCREEN_HEIGHT // 80
        self.core_block = DefenseBlock(core_x, core_y, BlockType.GENERATOR)
        self.core_block.health = 200
        self.core_block.max_health = 200

    def handle_menu_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            for i, button in enumerate(self.menu_buttons):
                if button.is_clicked(event.pos):
                    if i == 0:  # Почати гру
                        self.state = GameState.BUILDING
                    elif i == 1:  # Вихід
                        return False
        return True

    def handle_building_events(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # Ліва кнопка миші
            button_clicked = False
            for i, button in enumerate(self.build_buttons):
                if button.is_clicked(event.pos):
                    button_clicked = True
                    if i == 0:  # Стіна
                        self.selected_block = BlockType.WALL
                    elif i == 1:  # Турель
                        self.selected_block = BlockType.TURRET
                    elif i == 2:  # Генератор
                        self.selected_block = BlockType.GENERATOR
                    elif i == 3:  # Ремонт
                        self.selected_block = BlockType.REPAIR
                    elif i == 4:  # Почати ніч
                        self.state = GameState.DEFENSE
                        self.spawn_viruses()
                    # Обробка кнопок апгрейдів
                    elif i == 5 and self.resources >= 50:  # + Сила пострілу
                        self.resources -= 50
                        self.damage_multiplier += 0.5
                        for block in self.defense_blocks:
                            if block.type == BlockType.TURRET:
                                block.damage = int(25 * self.damage_multiplier)
                        print(f"[ОНОВЛЕННЯ] Пошкодження турелі: {int(25 * self.damage_multiplier)}")
                    elif i == 6 and self.resources >= 50:  # + Дальність
                        self.resources -= 50
                        self.range_multiplier += 0.5
                        for block in self.defense_blocks:
                            if block.type == BlockType.TURRET:
                                block.range = int(100 * self.range_multiplier)
                        print(f"[ОНОВЛЕННЯ] Дальність турелі: {int(100 * self.range_multiplier)}")
                    elif i == 7 and self.resources >= 50:  # + Дохід
                        self.resources -= 50
                        upgraded_count = 0
                        # Покращуємо всі генератори
                        for block in self.defense_blocks:
                            if block.type == BlockType.GENERATOR and not block.upgraded:
                                block.upgraded = True
                                block.income = 10  # Тепер дає 10 за кожен апдейт
                                upgraded_count += 1
                        if upgraded_count > 0:
                            print(f"[ОНОВЛЕННЯ] Покращено {upgraded_count} генератор(ів). Тепер дають по 10 за апдейт")
            
            # Будівництво блоків
            if not button_clicked and event.pos[1] < SCREEN_HEIGHT - 150:  # Не в області UI
                grid_x = event.pos[0] // 40
                grid_y = event.pos[1] // 40

                # Перевіряємо, чи є ресурси і місце вільне
                if (self.resources >= self.block_costs[self.selected_block] and
                        not self.is_position_occupied(grid_x, grid_y)):
                    new_block = DefenseBlock(grid_x, grid_y, self.selected_block)
                    self.defense_blocks.append(new_block)
                    self.resources -= self.block_costs[self.selected_block]
                    build_sound.play()  # Відтворення звуку будівництва

        return True

    def handle_defense_events(self, event):
        # Під час оборони можна тільки спостерігати
        pass

    def is_position_occupied(self, x, y):
        # Перевіряємо ядро
        if x == self.core_block.x and y == self.core_block.y:
            return True

        # Перевіряємо інші блоки
        for block in self.defense_blocks:
            if block.x == x and block.y == y:
                return True
        return False

    def spawn_viruses(self):
        # Спавнимо вірусів на краях екрану
        virus_count = 5 + self.day_count * 2

        for _ in range(virus_count):
            edge = random.randint(0, 3)
            if edge == 0:  # Зверху
                x, y = random.randint(0, SCREEN_WIDTH), 0
            elif edge == 1:  # Справа
                x, y = SCREEN_WIDTH, random.randint(0, SCREEN_HEIGHT)
            elif edge == 2:  # Знизу
                x, y = random.randint(0, SCREEN_WIDTH), SCREEN_HEIGHT
            else:  # Зліва
                x, y = 0, random.randint(0, SCREEN_HEIGHT)

            self.viruses.append(Virus(x, y))

    def update_defense(self):
        # Оновлення вірусів
        for virus in self.viruses[:]:
            virus.update()

            # Перевіряємо колізії з ядром
            core_dist = math.sqrt((virus.x - self.core_block.x * 40 - 20) ** 2 +
                                  (virus.y - self.core_block.y * 40 - 20) ** 2)
            if core_dist < 30:
                self.core_health -= virus.damage
                self.viruses.remove(virus)
                if self.core_health <= 0:
                    self.state = GameState.GAME_OVER
                continue

            # Перевіряємо колізії з блоками
            for block in self.defense_blocks[:]:
                block_dist = math.sqrt((virus.x - block.x * 40 - 20) ** 2 +
                                       (virus.y - block.y * 40 - 20) ** 2)
                if block_dist < 30:
                    block.health -= virus.damage
                    self.viruses.remove(virus)
                    if block.health <= 0:
                        self.defense_blocks.remove(block)
                    break

        current_time = pygame.time.get_ticks()
        for virus in self.viruses:
            for block in self.defense_blocks:
                if (block.x * 40 <= virus.x <= (block.x + 1) * 40 and
                    block.y * 40 <= virus.y <= (block.y + 1) * 40):
                    block.health -= 0.5  # Пошкодження блоку
                    virus.health -= 0.2  # Віддача ворогу

                    # Відтворення звуку пошкодження не частіше ніж раз на 500 мс
                    if current_time - self.last_damage_sound > 500:
                        damage_sound.play()
                        self.last_damage_sound = current_time

                    if block.health <= 0:
                        explosion_sound.play()
                        self.defense_blocks.remove(block)
                    break

        # Стрільба турелей
        for block in self.defense_blocks:
            if block.can_shoot():
                # Знаходимо найближчий вірус
                closest_virus = None
                closest_dist = float('inf')

                for virus in self.viruses:
                    dist = math.sqrt((virus.x - block.x * 40 - 20) ** 2 +
                                     (virus.y - block.y * 40 - 20) ** 2)
                    if dist < block.range and dist < closest_dist:
                        closest_virus = virus
                        closest_dist = dist

                if closest_virus:
                    bullet = Bullet(block.x * 40 + 20, block.y * 40 + 20,
                                    closest_virus.x, closest_virus.y)
                    self.bullets.append(bullet)
                    block.shoot()

        # Оновлення снарядів
        for bullet in self.bullets[:]:
            bullet.update()

            # Видаляємо кулі, які вилетіли за межі екрану
            if (bullet.x < 0 or bullet.x > SCREEN_WIDTH or
                bullet.y < 0 or bullet.y > SCREEN_HEIGHT):
                self.bullets.remove(bullet)
                continue

            for virus in self.viruses[:]:
                if (math.sqrt((bullet.x - virus.x)**2 + (bullet.y - virus.y)**2) < 20):
                    virus.health -= bullet.damage
                    bullet.exploded = True
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    if virus.health <= 0:
                        explosion_sound.play()
                        self.viruses.remove(virus)
                    break

            # Видаляємо снаряди, що вилетіли за межі
            if (bullet.x < 0 or bullet.x > SCREEN_WIDTH or
                    bullet.y < 0 or bullet.y > SCREEN_HEIGHT):
                self.bullets.remove(bullet)

        # Ремонтуємо блоки генераторами
        for block in self.defense_blocks:
            if block.type == BlockType.REPAIR:
                # Ремонтуємо сусідні блоки
                for other_block in self.defense_blocks:
                    dist = abs(block.x - other_block.x) + abs(block.y - other_block.y)
                    if dist <= 2:
                        other_block.health = min(other_block.max_health,
                                                 other_block.health + 20)
            # Видаляємо автоматичне генерування ресурсів під час фази захисту
            # Ресурси тепер генеруються тільки після завершення ночі
            pass

        # Перевіряємо, чи всі віруси знищені
        if not self.viruses:
            self.state = GameState.BUILDING
            self.day_count += 1
            
            # Нараховуємо бонус за виживання
            survival_bonus = 20
            self.resources += survival_bonus
            
            # Рахуємо кількість генераторів
            generators = [b for b in self.defense_blocks if b.type == BlockType.GENERATOR and not b.upgraded]
            upgraded_generators = [b for b in self.defense_blocks if b.type == BlockType.GENERATOR and b.upgraded]
            
            # Логуємо статистику
            print("\n" + "="*50)
            print(f"ДЕНЬ {self.day_count-1} ЗАВЕРШЕНО")
            print("-"*50)
            print(f"Кількість звичайних генераторів: {len(generators)}")
            print(f"Кількість покращених генераторів: {len(upgraded_generators)}")
            
            # Розрахунок доходу
            base_income = 25 if generators else 0
            additional_income = (len(generators) - 1) * 10 if len(generators) > 1 else 0
            upgraded_income = len(upgraded_generators) * 10
            total_income = base_income + additional_income + upgraded_income + survival_bonus
            
            print(f"\nДОХІД ЗА НІЧ:")
            if generators:
                print(f"- Основний генератор: +25")
                if len(generators) > 1:
                    print(f"- {len(generators)-1} додаткових генератора: +{additional_income}")
            if upgraded_generators:
                print(f"- {len(upgraded_generators)} покращених генераторів: +{upgraded_income}")
            print(f"- Бонус за виживання: +{survival_bonus}")
            print(f"ВСЬОГО: +{total_income} ресурсів")
            
            # Виводимо статистику турелей
            turrets = [b for b in self.defense_blocks if b.type == BlockType.TURRET]
            if turrets:
                print(f"\nСТАТИСТИКА ТУРЕЛЕЙ ({len(turrets)} шт.):")
                print(f"- Пошкодження: {turrets[0].damage if turrets else 'Немає'}")
                print(f"- Дальність: {turrets[0].range if turrets else 'Немає'}")
            
            print("="*50 + "\n")
            
            # Нараховуємо ресурси з усіх генераторів
            if generators:
                self.resources += base_income + additional_income
            
            # Додаємо дохід від покращених генераторів (разово за ніч)
            if upgraded_generators:
                self.resources += len(upgraded_generators) * 10
            
            # Видаляємо дублюючий код, оскільки він вже є вище

    def draw_menu(self):
        self.screen.fill(DARK_GRAY)

        # Заголовок
        title = self.font.render("PYGAME TOWER DEFENCE", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 200))
        self.screen.blit(title, title_rect)

        subtitle = self.small_font.render("Tower Defense by Kostya", True, WHITE)
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH // 2, 240))
        self.screen.blit(subtitle, subtitle_rect)

        # Кнопки
        for button in self.menu_buttons:
            button.draw(self.screen)

    def draw_building(self):
        self.screen.fill(LIGHT_BLUE)

        # Малюємо сітку
        for x in range(0, SCREEN_WIDTH, 40):
            pygame.draw.line(self.screen, GRAY, (x, 0), (x, SCREEN_HEIGHT - 150))
        for y in range(0, SCREEN_HEIGHT - 150, 40):
            pygame.draw.line(self.screen, GRAY, (0, y), (SCREEN_WIDTH, y))

        # Малюємо ядро системи
        self.core_block.draw(self.screen)

        # Малюємо блоки
        for block in self.defense_blocks:
            block.draw(self.screen)

        # UI панель
        pygame.draw.rect(self.screen, DARK_GRAY,
                         (0, SCREEN_HEIGHT - 150, SCREEN_WIDTH, 150))

        # Інформація
        day_text = self.font.render(f"День: {self.day_count}", True, WHITE)
        self.screen.blit(day_text, (20, SCREEN_HEIGHT - 90))

        resources_text = self.font.render(f"Ресурси: {self.resources}", True, WHITE)
        self.screen.blit(resources_text, (20, SCREEN_HEIGHT - 60))

        core_health_text = self.font.render(f"Здоров'я ядра: {self.core_health}", True, WHITE)
        self.screen.blit(core_health_text, (20, SCREEN_HEIGHT - 30))

        # Малювання кнопок
        for i, button in enumerate(self.build_buttons):
            # Змінюємо колір кнопок апгрейдів, якщо недостатньо ресурсів
            if i >= 5 and self.resources < 50:
                button.draw(self.screen)  # Малюємо кнопку з попереднім кольором, але напівпрозору
                s = pygame.Surface((button.rect.width, button.rect.height), pygame.SRCALPHA)
                s.fill((0, 0, 0, 128))  # Напівпрозорий чорний колір
                self.screen.blit(s, (button.rect.x, button.rect.y))
            else:
                button.draw(self.screen)

        # Показуємо вибраний блок
        block_names = {
            BlockType.WALL: "Стіна",
            BlockType.TURRET: "Турель",
            BlockType.GENERATOR: "Генератор",
            BlockType.REPAIR: "Ремонт"
        }
        selected_text = self.small_font.render(f"Вибрано: {block_names[self.selected_block]}",
                                               True, WHITE)
        self.screen.blit(selected_text, (500, SCREEN_HEIGHT - 90))

    def draw_defense(self):
        self.screen.fill(BLACK)

        # Малюємо ядро системи
        self.core_block.draw(self.screen)

        # Малюємо блоки
        for block in self.defense_blocks:
            block.draw(self.screen)

        # Малюємо вірусів
        for virus in self.viruses:
            virus.draw(self.screen)

        # Малюємо снаряди
        for bullet in self.bullets:
            bullet.draw(self.screen)

        # UI інформація
        night_text = self.font.render(f"НІЧ - День {self.day_count}", True, WHITE)
        self.screen.blit(night_text, (20, 20))

        viruses_text = self.font.render(f"Вірусів залишилось: {len(self.viruses)}", True, WHITE)
        self.screen.blit(viruses_text, (20, 60))

        core_health_text = self.font.render(f"Здоров'я ядра: {self.core_health}", True, WHITE)
        self.screen.blit(core_health_text, (20, 100))

    def draw_game_over(self):
        self.screen.fill(RED)

        game_over_text = self.font.render("СИСТЕМА ЗЛАМАНА!", True, WHITE)
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(game_over_text, game_over_rect)

        days_text = self.font.render(f"Ви протрималися {self.day_count} днів", True, WHITE)
        days_rect = days_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(days_text, days_rect)

        restart_text = self.small_font.render("Натисніть ESC для виходу в меню", True, WHITE)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
        self.screen.blit(restart_text, restart_rect)

    def reset_game(self):
        """Скидає стан гри до початкового"""
        self.state = GameState.BUILDING
        self.defense_blocks = []
        self.viruses = []
        self.bullets = []
        self.resources = 100
        self.day_count = 1
        self.core_health = 100
        # Додаємо основний блок (ядро системи)
        core_x, core_y = SCREEN_WIDTH // 80, SCREEN_HEIGHT // 80
        self.core_block = DefenseBlock(core_x, core_y, BlockType.GENERATOR)
        self.core_block.health = 200
        self.core_block.max_health = 200
        # Перезапускаємо музику
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.play(-1)
        except:
            pass

    def run(self):
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.state == GameState.GAME_OVER:
                            self.reset_game()
                        else:
                            running = False

                # Обробка подій залежно від стану гри
                if self.state == GameState.MENU:
                    running = self.handle_menu_events(event)
                elif self.state == GameState.BUILDING:
                    self.handle_building_events(event)
                elif self.state == GameState.DEFENSE:
                    self.handle_defense_events(event)

            # Оновлення гри
            if self.state == GameState.DEFENSE:
                self.update_defense()

            # Відображення
            if self.state == GameState.MENU:
                self.draw_menu()
            elif self.state == GameState.BUILDING:
                self.draw_building()
            elif self.state == GameState.DEFENSE:
                self.draw_defense()
            elif self.state == GameState.GAME_OVER:
                self.draw_game_over()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


# Запуск гри
if __name__ == "__main__":
    game = Game()
    game.run()