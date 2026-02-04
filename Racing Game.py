import pygame
import random
import sys
import math
from enum import Enum

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
SCREEN_WIDTH, SCREEN_HEIGHT = 800, 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (50, 50, 50)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
BLUE = (0, 200, 255)
GREEN = (0, 255, 100)
ORANGE = (255, 165, 0)

# Game states
class GameState(Enum):
    MENU = 0
    PLAYING = 1
    GAME_OVER = 2

class Car:
    def __init__(self, x, y, width, height, color):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        self.speed = 0
        self.max_speed = 12
        self.acceleration = 0.2
        self.deceleration = 0.15
        self.steering = 5
        self.drift_factor = 0.1
        self.target_x = x
        
    def update(self, keys, road_boundaries):
        # Acceleration and deceleration
        if keys[pygame.K_UP]:
            self.speed = min(self.speed + self.acceleration, self.max_speed)
        elif keys[pygame.K_DOWN]:
            self.speed = max(self.speed - self.acceleration * 2, -self.max_speed/2)
        else:
            if self.speed > 0:
                self.speed = max(self.speed - self.deceleration, 0)
            else:
                self.speed = min(self.speed + self.deceleration, 0)
        
        # Steering with momentum
        if keys[pygame.K_LEFT]:
            self.target_x = max(road_boundaries[0], self.target_x - self.steering)
        if keys[pygame.K_RIGHT]:
            self.target_x = min(road_boundaries[1] - self.rect.width, self.target_x + self.steering)
            
        # Smooth movement toward target with drift effect
        self.rect.x += (self.target_x - self.rect.x) * (0.1 + abs(self.speed)/self.max_speed * self.drift_factor)
        
    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)

class EnemyCar(Car):
    def __init__(self, x, y, width, height, color, speed):
        super().__init__(x, y, width, height, color)
        self.speed = speed
        self.switch_timer = 0
        self.switch_interval = random.randint(60, 180)
        self.target_lane = x
        
    def update(self, lanes):
        # Lane switching behavior
        self.switch_timer += 1
        if self.switch_timer >= self.switch_interval:
            self.switch_timer = 0
            self.switch_interval = random.randint(60, 180)
            if random.random() < 0.3:  # 30% chance to switch lanes
                possible_lanes = [lane for lane in lanes if lane != self.target_lane]
                if possible_lanes:
                    self.target_lane = random.choice(possible_lanes)
        
        # Smooth lane transition
        self.rect.x += (self.target_lane - self.rect.x) * 0.05
        self.rect.y += self.speed

class Boost:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 40, 40)
        self.color = BLUE
        self.active_time = 0
        self.collected = False
        
    def update(self, speed):
        if not self.collected:
            self.rect.y += speed
            
    def draw(self, surface):
        if not self.collected:
            pygame.draw.ellipse(surface, self.color, self.rect)
            pygame.draw.ellipse(surface, WHITE, self.rect, 2)

class Obstacle:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = ORANGE
        
    def update(self, speed):
        self.rect.y += speed
        
    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)

class Particle:
    def __init__(self, x, y, color, velocity, lifetime):
        self.x = x
        self.y = y
        self.color = color
        self.velocity = velocity
        self.lifetime = lifetime
        self.size = random.randint(2, 5)
        
    def update(self):
        self.x += self.velocity[0]
        self.y += self.velocity[1]
        self.lifetime -= 1
        self.size = max(0, self.size - 0.1)
        return self.lifetime <= 0
        
    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), int(self.size))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("🏎️ Turbo Lane: Highway Racer")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 32)
        self.font_small = pygame.font.SysFont("Arial", 24)
        
        # Game state
        self.state = GameState.MENU
        self.score = 0
        self.high_score = 0
        self.time_elapsed = 0
        self.boost_active = False
        self.boost_end_time = 0
        self.boost_duration = 5000  # 5 seconds in milliseconds
        
        # Road settings
        self.road_left = SCREEN_WIDTH // 3
        self.road_right = 2 * SCREEN_WIDTH // 3
        self.road_width = self.road_right - self.road_left
        self.lanes = [
            self.road_left + self.road_width // 4 - 25,
            self.road_left + self.road_width // 2 - 25,
            self.road_left + 3 * self.road_width // 4 - 25
        ]
        self.road_scroll = 0
        
        # Player car
        self.player = Car(SCREEN_WIDTH // 2 - 25, SCREEN_HEIGHT - 120, 50, 90, RED)
        
        # Game objects
        self.enemies = []
        self.boosts = []
        self.obstacles = []
        self.particles = []
        
        # Timers
        self.enemy_spawn_timer = 0
        self.enemy_spawn_delay = 60  # frames
        self.boost_spawn_timer = 0
        self.boost_spawn_delay = 300  # frames
        self.obstacle_spawn_timer = 0
        self.obstacle_spawn_delay = 450  # frames
        
        # Sounds
        self.engine_sound = None
        self.crash_sound = None
        self.boost_sound = None
        self.load_sounds()
        
    def load_sounds(self):
        try:
            self.engine_sound = pygame.mixer.Sound("engine.wav")
            self.crash_sound = pygame.mixer.Sound("crash.wav")
            self.boost_sound = pygame.mixer.Sound("boost.wav")
            self.engine_sound.set_volume(0.3)
            self.engine_sound.play(-1)  # Loop
        except:
            pass  # Continue without sounds if files not found
        
    def reset_game(self):
        self.score = 0
        self.time_elapsed = 0
        self.boost_active = False
        self.player.rect.x = SCREEN_WIDTH // 2 - 25
        self.player.rect.y = SCREEN_HEIGHT - 120
        self.player.speed = 0
        self.player.target_x = self.player.rect.x
        self.enemies = []
        self.boosts = []
        self.obstacles = []
        self.particles = []
        self.state = GameState.PLAYING
        
    def spawn_enemy(self):
        lane = random.choice(self.lanes)
        speed = random.uniform(3, 7) + self.player.speed * 0.5
        enemy = EnemyCar(lane, -100, 50, 90, YELLOW, speed)
        enemy.target_lane = lane
        self.enemies.append(enemy)
        
    def spawn_boost(self):
        lane = random.choice(self.lanes)
        self.boosts.append(Boost(lane + 5, -50))
        
    def spawn_obstacle(self):
        lane = random.choice(self.lanes)
        width = random.randint(40, 80)
        height = random.randint(20, 50)
        self.obstacles.append(Obstacle(lane + (50 - width) // 2, -height, width, height))
        
    def add_particles(self, x, y, color, count=10):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(0.5, 2)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.particles.append(Particle(x, y, color, (vx, vy), random.randint(20, 40)))
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.MENU and event.key == pygame.K_RETURN:
                    self.reset_game()
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        self.reset_game()
                    elif event.key == pygame.K_ESCAPE:
                        return False
                        
        return True
        
    def update(self):
        if self.state != GameState.PLAYING:
            return
            
        # Update timers
        self.time_elapsed += self.clock.get_time()
        
        # Update player
        keys = pygame.key.get_pressed()
        self.player.update(keys, (self.road_left, self.road_right))
        
        # Update road scroll based on player speed
        self.road_scroll += self.player.speed
        if self.road_scroll >= 80:
            self.road_scroll = 0
            self.score += int(self.player.speed)
            
        # Spawn enemies
        self.enemy_spawn_timer += 1
        if self.enemy_spawn_timer >= self.enemy_spawn_delay:
            self.enemy_spawn_timer = 0
            self.spawn_enemy()
            # Decrease spawn delay as score increases (game gets harder)
            self.enemy_spawn_delay = max(20, 60 - self.score // 500)
            
        # Spawn boosts
        self.boost_spawn_timer += 1
        if self.boost_spawn_timer >= self.boost_spawn_delay and random.random() < 0.3:
            self.boost_spawn_timer = 0
            self.spawn_boost()
            
        # Spawn obstacles
        self.obstacle_spawn_timer += 1
        if self.obstacle_spawn_timer >= self.obstacle_spawn_delay and random.random() < 0.2:
            self.obstacle_spawn_timer = 0
            self.spawn_obstacle()
            
        # Update enemies
        for enemy in self.enemies[:]:
            enemy.update(self.lanes)
            if enemy.rect.top > SCREEN_HEIGHT:
                self.enemies.remove(enemy)
                self.score += 10
            elif enemy.rect.colliderect(self.player.rect):
                if self.crash_sound:
                    self.crash_sound.play()
                self.state = GameState.GAME_OVER
                self.high_score = max(self.high_score, self.score)
                
        # Update boosts
        for boost in self.boosts[:]:
            boost.update(self.player.speed)
            if boost.rect.top > SCREEN_HEIGHT:
                self.boosts.remove(boost)
            elif boost.rect.colliderect(self.player.rect) and not boost.collected:
                boost.collected = True
                self.boost_active = True
                self.boost_end_time = pygame.time.get_ticks() + self.boost_duration
                self.player.max_speed *= 1.5
                if self.boost_sound:
                    self.boost_sound.play()
                self.boosts.remove(boost)
                self.add_particles(boost.rect.centerx, boost.rect.centery, BLUE, 20)
                
        # Check boost expiration
        if self.boost_active and pygame.time.get_ticks() > self.boost_end_time:
            self.boost_active = False
            self.player.max_speed /= 1.5
            
        # Update obstacles
        for obstacle in self.obstacles[:]:
            obstacle.update(self.player.speed)
            if obstacle.rect.top > SCREEN_HEIGHT:
                self.obstacles.remove(obstacle)
            elif obstacle.rect.colliderect(self.player.rect):
                # Slow down when hitting obstacle
                self.player.speed *= 0.7
                self.obstacles.remove(obstacle)
                self.add_particles(obstacle.rect.centerx, obstacle.rect.centery, ORANGE, 15)
                
        # Update particles
        for particle in self.particles[:]:
            if particle.update():
                self.particles.remove(particle)
                
        # Add engine particles
        if self.player.speed > 0 and random.random() < 0.3:
            self.add_particles(
                self.player.rect.centerx + random.randint(-10, 10),
                self.player.rect.bottom,
                YELLOW,
                random.randint(1, 3)
            )
            
    def draw(self):
        # Draw background
        self.screen.fill(GRAY)
        
        # Draw road
        pygame.draw.rect(self.screen, (20, 20, 20), (self.road_left, 0, self.road_width, SCREEN_HEIGHT))
        
        # Draw road markings
        for i in range(15):
            marking_y = i * 80 - self.road_scroll
            pygame.draw.rect(self.screen, WHITE, (SCREEN_WIDTH // 2 - 5, marking_y, 10, 40))
            
        # Draw objects
        for obstacle in self.obstacles:
            obstacle.draw(self.screen)
            
        for boost in self.boosts:
            boost.draw(self.screen)
            
        for enemy in self.enemies:
            enemy.draw(self.screen)
            
        self.player.draw(self.screen)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(self.screen)
            
        # Draw HUD
        score_text = self.font_small.render(f"Score: {self.score}", True, WHITE)
        speed_text = self.font_small.render(f"Speed: {int(self.player.speed * 20)} km/h", True, WHITE)
        time_text = self.font_small.render(f"Time: {self.time_elapsed // 1000}s", True, WHITE)
        
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(speed_text, (10, 40))
        self.screen.blit(time_text, (10, 70))
        
        if self.boost_active:
            remaining = max(0, (self.boost_end_time - pygame.time.get_ticks()) / 1000)
            boost_text = self.font_small.render(f"BOOST: {remaining:.1f}s", True, BLUE)
            self.screen.blit(boost_text, (SCREEN_WIDTH - 150, 10))
            
        # Draw game state specific screens
        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.GAME_OVER:
            self.draw_game_over()
            
        pygame.display.flip()
        
    def draw_menu(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        title = self.font_large.render("TURBO LANE: HIGHWAY RACER", True, RED)
        subtitle = self.font_medium.render("High-Speed Racing Adventure", True, WHITE)
        instruction1 = self.font_small.render("Use ARROW KEYS to control your car", True, WHITE)
        instruction2 = self.font_small.render("Collect BLUE boosts for extra speed", True, BLUE)
        instruction3 = self.font_small.render("Avoid ORANGE obstacles", True, ORANGE)
        start = self.font_medium.render("Press ENTER to Start", True, GREEN)
        
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 100))
        self.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 170))
        self.screen.blit(instruction1, (SCREEN_WIDTH // 2 - instruction1.get_width() // 2, 250))
        self.screen.blit(instruction2, (SCREEN_WIDTH // 2 - instruction2.get_width() // 2, 300))
        self.screen.blit(instruction3, (SCREEN_WIDTH // 2 - instruction3.get_width() // 2, 350))
        self.screen.blit(start, (SCREEN_WIDTH // 2 - start.get_width() // 2, 450))
        
    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        game_over = self.font_large.render("GAME OVER", True, RED)
        score_text = self.font_medium.render(f"Score: {self.score}", True, WHITE)
        high_score_text = self.font_medium.render(f"High Score: {self.high_score}", True, YELLOW)
        restart = self.font_small.render("Press R to Restart or ESC to Quit", True, WHITE)
        
        self.screen.blit(game_over, (SCREEN_WIDTH // 2 - game_over.get_width() // 2, 150))
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 250))
        self.screen.blit(high_score_text, (SCREEN_WIDTH // 2 - high_score_text.get_width() // 2, 300))
        self.screen.blit(restart, (SCREEN_WIDTH // 2 - restart.get_width() // 2, 400))
        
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