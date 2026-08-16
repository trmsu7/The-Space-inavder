import pygame
import random
import math
import array
import sys
import os

# Window Setup & Constants
WIDTH, HEIGHT = 800, 600
FPS = 60
HIGH_SCORE_FILE = "highscore.txt"

# Game States
STATE_START = 0
STATE_PLAYING = 1
STATE_GAMEOVER = 2

# Colors (RGB)
BG_COLOR = (12, 12, 22)
PLAYER_COLOR = (0, 230, 255)
ENEMY_COLOR = (255, 50, 80)
GEM_COLOR = (255, 215, 0)
WHITE = (255, 255, 255)
HUD_GRAY = (140, 150, 170)
GOLD = (255, 215, 0)

# High Score Persistence
def load_high_score():
    if os.path.exists(HIGH_SCORE_FILE):
        try:
            with open(HIGH_SCORE_FILE, "r") as f:
                return int(f.read().strip())
        except Exception:
            return 0
    return 0

def save_high_score(score):
    try:
        with open(HIGH_SCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass

# Zero-Dependency Sound Generator using pure Python buffers
def generate_synth_sound(freq_func, duration=0.1, volume=0.3, sample_rate=44100):
    num_samples = int(sample_rate * duration)
    buf = array.array('h')
    for i in range(num_samples):
        t = i / sample_rate
        freq = freq_func(t)
        value = int(32767 * volume * math.sin(2 * math.pi * freq * t))
        buf.append(max(-32768, min(32767, value)))
    return pygame.mixer.Sound(buffer=buf)

class SoundManager:
    def __init__(self):
        self.enabled = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            # Procedural Audio Presets
            self.collect_sound = generate_synth_sound(lambda t: 500 + t * 4000, duration=0.08, volume=0.25)
            self.hit_sound = generate_synth_sound(lambda t: max(50, 320 - t * 900), duration=0.25, volume=0.4)
            self.start_sound = generate_synth_sound(lambda t: 350 + t * 2500, duration=0.15, volume=0.3)
            self.gameover_sound = generate_synth_sound(lambda t: max(60, 500 - t * 800), duration=0.4, volume=0.35)
            self.enabled = True
        except Exception:
            self.enabled = False

    def play(self, sound_type):
        if not self.enabled:
            return
        try:
            if sound_type == "collect":
                self.collect_sound.play()
            elif sound_type == "hit":
                self.hit_sound.play()
            elif sound_type == "start":
                self.start_sound.play()
            elif sound_type == "gameover":
                self.gameover_sound.play()
        except Exception:
            pass

class Particle:
    def __init__(self, x, y, color, size_range=(3, 7), speed_range=(-4, 4), lifetime=30):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.uniform(*size_range)
        self.vx = random.uniform(*speed_range)
        self.vy = random.uniform(*speed_range)
        self.lifetime = lifetime
        self.max_lifetime = lifetime

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.size = max(0, self.size - 0.15)
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime > 0 and self.size > 0:
            alpha = int((self.lifetime / self.max_lifetime) * 255)
            s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
            surface.blit(s, (self.x - self.size, self.y - self.size))

class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.width = 30
        self.height = 30
        self.vx = 0.0
        self.vy = 0.0
        self.accel = 1.2
        self.friction = 0.85
        self.max_speed = 7.0
        self.trail = []

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    def move(self, keys):
        ax, ay = 0.0, 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            ax -= self.accel
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            ax += self.accel
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            ay -= self.accel
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            ay += self.accel

        self.vx = (self.vx + ax) * self.friction
        self.vy = (self.vy + ay) * self.friction

        speed = math.hypot(self.vx, self.vy)
        if speed > self.max_speed:
            self.vx = (self.vx / speed) * self.max_speed
            self.vy = (self.vy / speed) * self.max_speed

        self.x += self.vx
        self.y += self.vy

        self.x = max(0, min(WIDTH - self.width, self.x))
        self.y = max(0, min(HEIGHT - self.height, self.y))

        if abs(self.vx) > 0.5 or abs(self.vy) > 0.5:
            self.trail.append((self.x + self.width / 2, self.y + self.height / 2))
            if len(self.trail) > 8:
                self.trail.pop(0)

    def draw(self, surface):
        for i, (tx, ty) in enumerate(self.trail):
            radius = (i + 1) * 1.5
            alpha = int((i / len(self.trail)) * 120)
            trail_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (*PLAYER_COLOR, alpha), (radius, radius), radius)
            surface.blit(trail_surf, (tx - radius, ty - radius))

        glow_surf = pygame.Surface((self.width + 12, self.height + 12), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, (*PLAYER_COLOR, 40), (0, 0, self.width + 12, self.height + 12), border_radius=8)
        surface.blit(glow_surf, (self.x - 6, self.y - 6))

        pygame.draw.rect(surface, PLAYER_COLOR, self.rect, border_radius=6)

class Enemy:
    def __init__(self, speed_multiplier=1.0):
        self.size = random.randint(24, 38)
        self.x = float(random.randint(0, WIDTH - self.size))
        self.y = float(-self.size)
        base_speed = random.uniform(3.0, 5.5)
        self.speed = base_speed * speed_multiplier

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.size, self.size)

    def update(self):
        self.y += self.speed

    def draw(self, surface):
        glow_surf = pygame.Surface((self.size + 10, self.size + 10), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, (*ENEMY_COLOR, 50), (0, 0, self.size + 10, self.size + 10), border_radius=6)
        surface.blit(glow_surf, (self.x - 5, self.y - 5))

        pygame.draw.rect(surface, ENEMY_COLOR, self.rect, border_radius=4)

class Gem:
    def __init__(self):
        self.size = 18
        self.x = random.randint(40, WIDTH - 40 - self.size)
        self.y = random.randint(40, HEIGHT - 40 - self.size)
        self.pulse = 0.0

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.size, self.size)

    def update(self):
        self.pulse += 0.08

    def draw(self, surface):
        pulse_offset = math.sin(self.pulse) * 3
        current_size = self.size + pulse_offset
        center_x = self.x + self.size / 2
        center_y = self.y + self.size / 2

        aura_size = current_size + 10
        aura_surf = pygame.Surface((aura_size * 2, aura_size * 2), pygame.SRCALPHA)
        pygame.draw.circle(aura_surf, (*GEM_COLOR, 60), (aura_size, aura_size), aura_size / 2)
        surface.blit(aura_surf, (center_x - aura_size, center_y - aura_size))

        points = [
            (center_x, center_y - current_size / 2),
            (center_x + current_size / 2, center_y),
            (center_x, center_y + current_size / 2),
            (center_x - current_size / 2, center_y)
        ]
        pygame.draw.polygon(surface, GEM_COLOR, points)

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Neon Evader")
        self.clock = pygame.time.Clock()

        # Fonts
        self.font = pygame.font.SysFont("Trebuchet MS", 22, bold=True)
        self.large_font = pygame.font.SysFont("Trebuchet MS", 52, bold=True)
        self.title_font = pygame.font.SysFont("Trebuchet MS", 64, bold=True)

        self.audio = SoundManager()
        self.high_score = load_high_score()
        self.state = STATE_START
        self.pulse_timer = 0
        self.particles = []
        self.shake_intensity = 0
        self.reset_game()

    def reset_game(self):
        self.player = Player(WIDTH // 2 - 15, HEIGHT - 100)
        self.enemies = []
        self.gem = Gem()
        self.score = 0
        self.time_played = 0
        self.spawn_timer = 0
        self.new_high_score = False
        self.particles.clear()
        self.shake_intensity = 0

    def trigger_shake(self, intensity):
        self.shake_intensity = max(self.shake_intensity, intensity)

    def spawn_burst(self, x, y, color, count=15, speed_range=(-5, 5)):
        for _ in range(count):
            self.particles.append(Particle(x, y, color, speed_range=speed_range))

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if self.state in (STATE_START, STATE_GAMEOVER) and event.key == pygame.K_SPACE:
                    self.reset_game()
                    self.state = STATE_PLAYING
                    self.audio.play("start")
        return True

    def update(self):
        self.pulse_timer += 0.05

        if self.state == STATE_START:
            # Subtle background ambient particle drift on title screen
            if random.random() < 0.2:
                self.particles.append(Particle(random.randint(0, WIDTH), HEIGHT, PLAYER_COLOR, size_range=(2, 4), speed_range=(-1, 1), lifetime=60))

        elif self.state == STATE_PLAYING:
            self.time_played += 1 / FPS

            difficulty_tier = 1 + (self.time_played / 15.0)
            speed_multiplier = 1.0 + (self.time_played * 0.03)
            spawn_rate = max(16, int(45 - (difficulty_tier * 4)))

            keys = pygame.key.get_pressed()
            self.player.move(keys)
            self.gem.update()

            if abs(self.player.vx) > 0.5 or abs(self.player.vy) > 0.5:
                px = self.player.x + self.player.width / 2
                py = self.player.y + self.player.height / 2
                self.particles.append(Particle(px, py, PLAYER_COLOR, size_range=(2, 4), speed_range=(-1, 1), lifetime=15))

            self.spawn_timer += 1
            if self.spawn_timer >= spawn_rate:
                self.enemies.append(Enemy(speed_multiplier=speed_multiplier))
                self.spawn_timer = 0

            for enemy in self.enemies[:]:
                enemy.update()
                if enemy.rect.top > HEIGHT:
                    self.enemies.remove(enemy)
                    self.score += 1

                if self.player.rect.colliderect(enemy.rect):
                    self.state = STATE_GAMEOVER
                    self.audio.play("hit")
                    self.audio.play("gameover")
                    self.trigger_shake(20)
                    self.spawn_burst(self.player.rect.centerx, self.player.rect.centery, ENEMY_COLOR, count=35, speed_range=(-8, 8))
                    self.spawn_burst(self.player.rect.centerx, self.player.rect.centery, PLAYER_COLOR, count=25, speed_range=(-6, 6))

                    if self.score > self.high_score:
                        self.high_score = self.score
                        self.new_high_score = True
                        save_high_score(self.high_score)

            if self.player.rect.colliderect(self.gem.rect):
                self.score += 10
                self.audio.play("collect")
                self.trigger_shake(4)
                self.spawn_burst(self.gem.rect.centerx, self.gem.rect.centery, GEM_COLOR, count=20, speed_range=(-6, 6))
                self.gem = Gem()

        # Update particle positions across all states
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.lifetime > 0]

        if self.shake_intensity > 0:
            self.shake_intensity -= 1

    def draw_start_screen(self, canvas):
        title = self.title_font.render("NEON EVADER", True, PLAYER_COLOR)
        t_rect = title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120))
        canvas.blit(title, t_rect)

        instructions = [
            "Use WASD or ARROW KEYS to move",
            "Dodge incoming RED hazards",
            "Collect GOLD gems for extra points"
        ]
        for i, text in enumerate(instructions):
            instr_surf = self.font.render(text, True, WHITE)
            instr_rect = instr_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20 + (i * 32)))
            canvas.blit(instr_surf, instr_rect)

        hs_surf = self.font.render(f"HIGH SCORE: {self.high_score}", True, GOLD)
        hs_rect = hs_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 100))
        canvas.blit(hs_surf, hs_rect)

        pulse_alpha = int(170 + math.sin(self.pulse_timer * 4) * 85)
        start_surf = self.font.render("Press SPACE to Start", True, PLAYER_COLOR)
        start_surf.set_alpha(pulse_alpha)
        start_rect = start_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 160))
        canvas.blit(start_surf, start_rect)

    def draw_gameover_screen(self, canvas):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 8, 16, 215))
        canvas.blit(overlay, (0, 0))

        go_text = self.large_font.render("GAME OVER", True, ENEMY_COLOR)
        go_rect = go_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 80))
        canvas.blit(go_text, go_rect)

        score_info = self.font.render(f"Final Score: {self.score}", True, WHITE)
        score_rect = score_info.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 15))
        canvas.blit(score_info, score_rect)

        hs_color = GOLD if self.new_high_score else HUD_GRAY
        hs_label = "NEW HIGH SCORE!" if self.new_high_score else f"High Score: {self.high_score}"
        hs_surf = self.font.render(hs_label, True, hs_color)
        hs_rect = hs_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 25))
        canvas.blit(hs_surf, hs_rect)

        pulse_alpha = int(170 + math.sin(self.pulse_timer * 4) * 85)
        restart_text = self.font.render("Press SPACE to Play Again", True, WHITE)
        restart_text.set_alpha(pulse_alpha)
        restart_rect = restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 95))
        canvas.blit(restart_text, restart_rect)

    def draw(self):
        canvas = pygame.Surface((WIDTH, HEIGHT))
        canvas.fill(BG_COLOR)

        for p in self.particles:
            p.draw(canvas)

        if self.state == STATE_START:
            self.draw_start_screen(canvas)
        else:
            self.gem.draw(canvas)
            for enemy in self.enemies:
                enemy.draw(canvas)

            if self.state == STATE_PLAYING:
                self.player.draw(canvas)

            # HUD
            score_surf = self.font.render(f"SCORE  {self.score}", True, WHITE)
            diff_level = 1.0 + (self.time_played / 15.0)
            diff_surf = self.font.render(f"SPEED  {diff_level:.1f}x", True, HUD_GRAY)
            hs_surf = self.font.render(f"BEST  {self.high_score}", True, GOLD)

            canvas.blit(score_surf, (25, 20))
            canvas.blit(diff_surf, (200, 20))
            canvas.blit(hs_surf, (WIDTH - 150, 20))

            if self.state == STATE_GAMEOVER:
                self.draw_gameover_screen(canvas)

        # Apply Screen Shake
        render_offset_x = 0
        render_offset_y = 0
        if self.shake_intensity > 0:
            render_offset_x = random.randint(-self.shake_intensity, self.shake_intensity)
            render_offset_y = random.randint(-self.shake_intensity, self.shake_intensity)

        self.screen.fill((0, 0, 0))
        self.screen.blit(canvas, (render_offset_x, render_offset_y))
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()