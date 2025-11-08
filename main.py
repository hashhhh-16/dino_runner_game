import pygame
import sys
import math
from random import randint, choice

# ---------- Audio first (helps on mac) ----------
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

# ---------- Window ----------
WIDTH, HEIGHT = 1000, 500
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dino Adventure")
clock = pygame.time.Clock()

# ---------- Fonts / Colors ----------
title_font = pygame.font.SysFont(None, 80)
ui_font    = pygame.font.SysFont(None, 36)

WHITE      = (255, 255, 255)
PASTEL_SKY = (220, 240, 255)
BLACK      = (0, 0, 0)
GOLD_COL   = (255, 220, 120)

# ---------- Assets (must exist in assets/) ----------
idle        = pygame.image.load("assets/dino_idle.png").convert_alpha()
run1        = pygame.image.load("assets/dino_run1.png").convert_alpha()
run2        = pygame.image.load("assets/dino_run2.png").convert_alpha()
cactus_png  = pygame.image.load("assets/cactus.png").convert_alpha()
ground_img  = pygame.image.load("assets/ground.png").convert_alpha()
cloud_far   = pygame.image.load("assets/cloud_far.png").convert_alpha()
cloud_mid   = pygame.image.load("assets/cloud_mid.png").convert_alpha()
mount_far   = pygame.image.load("assets/mountain_far.png").convert_alpha()
mount_near  = pygame.image.load("assets/mountain_near.png").convert_alpha()
wing_img    = pygame.image.load("assets/wing.png").convert_alpha()
# medals
trophy_gold   = pygame.image.load("assets/trophy_gold.png").convert_alpha()
trophy_silver = pygame.image.load("assets/trophy_silver.png").convert_alpha()
trophy_bronze = pygame.image.load("assets/trophy_bronze.png").convert_alpha()
# shield aura frames (4)
aura_frames = [
    pygame.image.load("assets/shield_aura_0.png").convert_alpha(),
    pygame.image.load("assets/shield_aura_1.png").convert_alpha(),
    pygame.image.load("assets/shield_aura_2.png").convert_alpha(),
    pygame.image.load("assets/shield_aura_3.png").convert_alpha(),
]
RUN_FRAMES  = [run1, run2]

# ---------- Sounds ----------
jump_sfx = pygame.mixer.Sound("assets/jump.wav")
hit_sfx  = pygame.mixer.Sound("assets/hit.wav")

# ---------- Game state ----------
STATE_START, STATE_PLAYING, STATE_OVER = "START", "PLAYING", "OVER"
state = STATE_START

# ---------- World layout ----------
GROUND_Y     = HEIGHT - 60                # ground strip y
DINO_X       = 60
DINO_STAND_Y = GROUND_Y - 90              # adjust if your dino sprite differs

# ---------- Dino / physics ----------
dino_y   = DINO_STAND_Y
dino_vy  = 0
GRAVITY  = 1.0

# Power-ups: Double jump (wing)
has_double_jump = False
jumps_left = 1  # becomes 2 after wing pickup

# Power-ups: Shield (SB3: 1 hit + 3s speed boost)
has_shield       = False      # currently protected?
shield_hits      = 0          # number of hits shield can absorb (1)
shield_boost_t   = 0          # frames left of speed boost

# Parallax positions (SLOW cinematic)
cloud_far_x  = 0
cloud_mid_x  = 0
mount_far_x  = 0
mount_near_x = 0
MOUNT_FAR_V  = 0.15
MOUNT_NEAR_V = 0.40
CLOUD_FAR_V  = 0.8
CLOUD_MID_V  = 1.6

# Animation
frame_idx  = 0
frame_hold = 10
frame_tick = 0

# Score / medals
score = 0
high_score = 0
# D2 thresholds
THRESH_BRONZE = 10
THRESH_SILVER = 20
THRESH_GOLD   = 35

# Day/Night cycle (N2 F2)
# Full loop ~ 5400–7200 frames; we'll pick ~ 6000 frames (~100 seconds @60fps)
CYCLE_FRAMES = 6000
cycle_t = 0   # increments each frame

# ---------- Obstacles ----------
class Obstacle(pygame.sprite.Sprite):
    def __init__(self, kind: str, speed: float):
        super().__init__()
        self.kind = kind
        self.base_speed = speed

        if kind.startswith("cactus"):
            if kind == "cactus_small":
                self.image = pygame.transform.smoothscale(
                    cactus_png,
                    (int(cactus_png.get_width()*0.8), int(cactus_png.get_height()*0.8))
                )
                self.y = DINO_STAND_Y + 10
            elif kind == "cactus_tall":
                self.image = pygame.transform.smoothscale(
                    cactus_png,
                    (int(cactus_png.get_width()*1.2), int(cactus_png.get_height()*1.3))
                )
                self.y = DINO_STAND_Y - 5
            else:  # cactus_wide (two small stitched)
                small = pygame.transform.smoothscale(
                    cactus_png,
                    (int(cactus_png.get_width()*0.8), int(cactus_png.get_height()*0.8))
                )
                w = small.get_width()*2 + 10
                h = small.get_height()
                surf = pygame.Surface((w, h), pygame.SRCALPHA)
                surf.blit(small, (0, 0))
                surf.blit(small, (small.get_width()+10, 0))
                self.image = surf
                self.y = DINO_STAND_Y + 10

            self.rect = self.image.get_rect(midleft=(WIDTH + 20, self.y + self.image.get_height()//2))

        else:
            # simple pixel bird with two flapping frames
            self.bird_frames = [self._make_bird("up"), self._make_bird("down")]
            self.image = self.bird_frames[0]
            lane = choice([DINO_STAND_Y - 50, DINO_STAND_Y - 80, DINO_STAND_Y - 110])
            self.rect = self.image.get_rect(midleft=(WIDTH + 20, lane))

        self.speed = self.base_speed
        self.scored = False

    def _make_bird(self, wing="up"):
        w, h = 46, 24
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        col = (30, 30, 30, 255)
        pygame.draw.rect(surf, col, (18, 8, 14, 8))      # body
        pygame.draw.rect(surf, col, (30, 9, 6, 6))       # head
        pygame.draw.rect(surf, col, (36, 11, 4, 3))      # beak
        if wing == "up":
            pygame.draw.polygon(surf, col, [(12, 12), (4, 4), (2, 6), (10, 14)])
        else:
            pygame.draw.polygon(surf, col, [(12, 12), (4, 20), (2, 18), (10, 10)])
        return surf

    def update(self, speed_scale: float):
        self.speed = self.base_speed * speed_scale
        self.rect.x -= self.speed

        if self.kind == "bird":
            frame = (pygame.time.get_ticks() // 120) % 2
            self.image = self.bird_frames[frame]

        if self.rect.right < -10:
            self.kill()

    def draw(self, surf):
        surf.blit(self.image, self.rect.topleft)

    def hitbox(self):
        r = self.rect.copy()
        r.inflate_ip(-8, -6)
        return r

obstacles = pygame.sprite.Group()
spawn_timer = 0
SPAWN_EVERY_MIN = 65
SPAWN_EVERY_MAX = 120

def maybe_spawn_obstacle(base_speed, current_score):
    global spawn_timer
    spawn_timer -= 1
    if spawn_timer > 0:
        return
    kinds = ["cactus_small", "cactus_tall", "cactus_wide"]
    if current_score >= 3:
        kinds.append("bird")
    kind = choice(kinds)
    obstacles.add(Obstacle(kind, base_speed))
    spawn_timer = randint(SPAWN_EVERY_MIN, SPAWN_EVERY_MAX)

# ---------- Power-up: Wing (permanent double jump) ----------
class WingPU(pygame.sprite.Sprite):
    def __init__(self, speed: float):
        super().__init__()
        self.image = wing_img
        self.rect = self.image.get_rect(midleft=(WIDTH + 20, DINO_STAND_Y - randint(60, 120)))
        self.t = 0
        self.speed = speed

    def update(self, speed_scale: float):
        self.rect.x -= int(self.speed * speed_scale * 0.9)
        self.t += 1
        self.rect.y += int(0.4 * (1 if (self.t // 15) % 2 == 0 else -1))  # bob
        if self.rect.right < -10:
            self.kill()

    def draw(self, surf):
        surf.blit(self.image, self.rect.topleft)

powerups = pygame.sprite.Group()
pu_spawn_timer = 300  # first spawn later

def maybe_spawn_wing(base_speed):
    global pu_spawn_timer
    pu_spawn_timer -= 1
    if pu_spawn_timer <= 0 and not has_double_jump:
        powerups.add(WingPU(base_speed))
        pu_spawn_timer = randint(600, 900)

# ---------- Power-up: Shield pickup (procedural sprite) ----------
class ShieldPU(pygame.sprite.Sprite):
    def __init__(self, speed: float):
        super().__init__()
        # Procedural purple star pickup
        self.image = pygame.Surface((28, 28), pygame.SRCALPHA)
        col = (200, 160, 255, 255)
        outline = (130, 100, 170, 255)
        points = [(14,2),(18,10),(27,10),(20,16),(22,25),(14,20),(6,25),(8,16),(1,10),(10,10)]
        pygame.draw.polygon(self.image, col, points)
        pygame.draw.polygon(self.image, outline, points, 2)
        self.rect = self.image.get_rect(midleft=(WIDTH + 20, DINO_STAND_Y - randint(70, 120)))
        self.speed = speed
        self.t = 0

    def update(self, speed_scale: float):
        self.rect.x -= int(self.speed * speed_scale * 0.9)
        self.t += 1
        self.rect.y += int(0.4 * (1 if (self.t // 12) % 2 == 0 else -1))
        if self.rect.right < -10:
            self.kill()

    def draw(self, surf):
        surf.blit(self.image, self.rect.topleft)

shield_powerups = pygame.sprite.Group()
shield_spawn_timer = 500  # first shield appears a bit later

def maybe_spawn_shield(base_speed):
    global shield_spawn_timer
    shield_spawn_timer -= 1
    if shield_spawn_timer <= 0 and not has_shield:
        shield_powerups.add(ShieldPU(base_speed))
        shield_spawn_timer = randint(700, 1000)

# ---------- Spark particles for 2nd jump ----------
class Spark(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.life = 18
        self.image = pygame.Surface((4, 4), pygame.SRCALPHA)
        pygame.draw.rect(self.image, GOLD_COL, (0, 0, 4, 4))
        self.rect = self.image.get_rect(center=(x + randint(-6, 6), y + randint(-6, 6)))
        self.vx = randint(-2, 2)
        self.vy = randint(-3, -1)

    def update(self):
        self.life -= 1
        self.rect.x += self.vx
        self.rect.y += self.vy
        self.vy += 0.3
        if self.life <= 0:
            self.kill()

    def draw(self, surf):
        surf.blit(self.image, self.rect.topleft)

sparks = pygame.sprite.Group()

# ---------- Helpers ----------
def reset_game():
    global dino_y, dino_vy, score, frame_idx, frame_tick
    global cloud_far_x, cloud_mid_x, mount_far_x, mount_near_x
    global obstacles, spawn_timer, speed_scale
    global has_double_jump, jumps_left, powerups, pu_spawn_timer
    global has_shield, shield_hits, shield_boost_t, shield_powerups, shield_spawn_timer
    global cycle_t
    dino_y = DINO_STAND_Y
    dino_vy = 0
    frame_idx = 0
    frame_tick = 0
    score = 0
    # parallax reset
    cloud_far_x = cloud_mid_x = 0
    mount_far_x = mount_near_x = 0
    # systems reset
    obstacles.empty()
    powerups.empty()
    shield_powerups.empty()
    sparks.empty()
    spawn_timer = 30
    pu_spawn_timer = 300
    shield_spawn_timer = 500
    speed_scale = 1.0
    # power-ups reset
    has_double_jump = False
    jumps_left = 1
    has_shield = False
    shield_hits = 0
    shield_boost_t = 0
    # day cycle
    cycle_t = 0

def draw_tiled_ground():
    gw = ground_img.get_width()
    x = 0
    while x < WIDTH:
        screen.blit(ground_img, (x, GROUND_Y))
        x += gw

def draw_mountains():
    global mount_far_x, mount_near_x
    # far mountains slowest
    mount_far_x -= MOUNT_FAR_V
    if mount_far_x <= -mount_far.get_width():
        mount_far_x = 0
    screen.blit(mount_far, (mount_far_x, HEIGHT - 260))
    screen.blit(mount_far, (mount_far_x + mount_far.get_width(), HEIGHT - 260))

    # near mountains medium
    mount_near_x -= MOUNT_NEAR_V
    if mount_near_x <= -mount_near.get_width():
        mount_near_x = 0
    screen.blit(mount_near, (mount_near_x, HEIGHT - 200))
    screen.blit(mount_near, (mount_near_x + mount_near.get_width(), HEIGHT - 200))

def draw_clouds(parallax=True, drift_on_start=False):
    global cloud_far_x, cloud_mid_x
    far_w, mid_w = cloud_far.get_width(), cloud_mid.get_width()
    far_v = (CLOUD_FAR_V if (parallax or drift_on_start) else 0)
    mid_v = (CLOUD_MID_V if (parallax or drift_on_start) else 0)

    cloud_far_x -= far_v
    cloud_mid_x -= mid_v

    if cloud_far_x <= -far_w:
        cloud_far_x = 0
    if cloud_mid_x <= -mid_w:
        cloud_mid_x = 0

    screen.blit(cloud_far, (cloud_far_x, 60))
    screen.blit(cloud_far, (cloud_far_x + far_w, 60))
    screen.blit(cloud_mid, (cloud_mid_x, 140))
    screen.blit(cloud_mid, (cloud_mid_x + mid_w, 140))

def start_events():
    global state
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            reset_game()
            state = STATE_PLAYING

def draw_start_screen():
    # pastel sky base + day overlay color
    screen.fill(PASTEL_SKY)
    draw_mountains()
    draw_clouds(parallax=False, drift_on_start=True)

    # Title + tips
    title = title_font.render("Dino Adventure", True, BLACK)
    tip   = ui_font.render("Press SPACE to start", True, BLACK)
    hs    = ui_font.render(f"High Score: {high_score}", True, BLACK)
    screen.blit(title, ((WIDTH - title.get_width()) // 2, 120))
    screen.blit(tip,   ((WIDTH - tip.get_width())   // 2, 240))
    screen.blit(hs,    ((WIDTH - hs.get_width())    // 2, 260))

    # Dino idle animation (bounce + slight tilt)
    t = pygame.time.get_ticks()
    bounce = int(5 * math.sin(t * 0.004))
    angle  = math.sin(t * 0.002) * 3
    tilt = pygame.transform.rotate(idle, angle)
    screen.blit(tilt, (DINO_X, DINO_STAND_Y + bounce))

def game_events():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()

def do_jump(first_jump: bool):
    global dino_vy
    dino_vy = -18
    jump_sfx.play()
    if not first_jump:
        # spawn little sparks at feet
        for _ in range(8):
            sparks.add(Spark(DINO_X + 20, dino_y + 70))

def update_game():
    """Returns False on game-over transition."""
    global dino_y, dino_vy, score, frame_idx, frame_tick, high_score, state
    global speed_scale, jumps_left, has_double_jump
    global has_shield, shield_hits, shield_boost_t, cycle_t

    keys = pygame.key.get_pressed()

    # jump handling (supports double jump if unlocked)
    if keys[pygame.K_SPACE]:
        if dino_y == DINO_STAND_Y and jumps_left == (2 if has_double_jump else 1):
            do_jump(first_jump=True)
            jumps_left -= 1
        elif has_double_jump and jumps_left > 0 and dino_y < DINO_STAND_Y:
            do_jump(first_jump=False)
            jumps_left -= 1

    # gravity
    dino_vy += GRAVITY
    dino_y  += dino_vy
    if dino_y > DINO_STAND_Y:
        dino_y = DINO_STAND_Y
        dino_vy = 0
        jumps_left = 2 if has_double_jump else 1

    # base speed scaling (ramps with score)
    base_scale = min(1.0 + score * 0.08, 2.2)

    # shield speed boost timer
    if shield_boost_t > 0:
        shield_boost_t -= 1
        speed_scale = base_scale * 1.18  # slight speed buff
    else:
        speed_scale = base_scale

    # spawns & updates
    maybe_spawn_obstacle(base_speed=8.0, current_score=score)
    maybe_spawn_wing(base_speed=8.0)
    maybe_spawn_shield(base_speed=8.0)

    obstacles.update(speed_scale)
    powerups.update(speed_scale)
    shield_powerups.update(speed_scale)
    sparks.update()

    # run animation
    if dino_y == DINO_STAND_Y:
        frame_tick += 1
        if frame_tick >= frame_hold:
            frame_idx = (frame_idx + 1) % len(RUN_FRAMES)
            frame_tick = 0

    # scoring when obstacle passed dino_x
    for ob in list(obstacles):
        if not ob.scored and ob.rect.right < DINO_X:
            score += 1
            ob.scored = True

    # pickups
    dino_sprite = RUN_FRAMES[frame_idx] if dino_y == DINO_STAND_Y else idle
    dino_rect = dino_sprite.get_rect(topleft=(DINO_X, dino_y)).inflate(-10, -6)

    # wing → permanent double jump
    for pu in list(powerups):
        if dino_rect.colliderect(pu.rect):
            has_double_jump = True
            jumps_left = 2
            powerups.remove(pu)
            break

    # shield pickup → 1 hit + 3s speed boost
    for spu in list(shield_powerups):
        if dino_rect.colliderect(spu.rect):
            has_shield = True
            shield_hits = 1
            shield_boost_t = 3 * 60  # 3 seconds @60fps
            shield_powerups.remove(spu)
            break

    # collisions with obstacles
    for ob in obstacles:
        if dino_rect.colliderect(ob.hitbox()):
            if has_shield and shield_hits > 0:
                # consume shield (no game over)
                shield_hits = 0
                has_shield = False
                # small knockback visual: nudge dino up a bit
                dino_y = max(DINO_STAND_Y - 20, dino_y - 20)
                # optional sound: light hit — using same hit_sfx softly
                hit_sfx.play()
                # remove obstacle so it doesn't immediately re-hit
                ob.kill()
                continue
            # normal game over
            hit_sfx.play()
            if score > high_score:
                high_score = score
            state = STATE_OVER
            return False

    # day/night cycle advance
    cycle_t = (cycle_t + 1) % CYCLE_FRAMES

    return True

def draw_daycycle_overlay():
    """DAY → SUNSET → NIGHT soft overlay tints."""
    # thirds of the cycle
    phase_len = CYCLE_FRAMES // 3
    t = cycle_t % CYCLE_FRAMES

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    if t < phase_len:
        # DAY: minimal tint
        pass
    elif t < phase_len*2:
        # SUNSET: dusty pink gentle
        a = int(80 * (0.5 + 0.5 * math.sin((t - phase_len) / phase_len * math.pi)))
        overlay.fill((255, 170, 180, a))
        screen.blit(overlay, (0, 0))
    else:
        # NIGHT: deep purple stronger
        a = int(120 * (0.6 + 0.4 * math.sin((t - 2*phase_len) / phase_len * math.pi)))
        overlay.fill((90, 60, 120, a))
        screen.blit(overlay, (0, 0))

def draw_play_scene():
    screen.fill(WHITE)
    draw_mountains()               # behind clouds
    draw_clouds(parallax=True)     # in front of mountains
    draw_tiled_ground()

    # dino
    sprite = RUN_FRAMES[frame_idx] if dino_y == DINO_STAND_Y else idle
    screen.blit(sprite, (DINO_X, dino_y))

    # shield aura visual if active or boost timer running
    if has_shield or shield_boost_t > 0:
        aura_idx = (pygame.time.get_ticks() // 120) % len(aura_frames)
        aura = aura_frames[aura_idx]
        ax = DINO_X - 6
        ay = dino_y - 10
        screen.blit(aura, (ax, ay))

    # obstacles, powerups, sparks
    for ob in obstacles:
        ob.draw(screen)
    for pu in powerups:
        pu.draw(screen)
    for spu in shield_powerups:
        spu.draw(screen)
    for sp in sparks:
        sp.draw(screen)

    # day/night overlay last for mood
    draw_daycycle_overlay()

    # UI
    s = ui_font.render(f"Score: {score}", True, BLACK)
    screen.blit(s, (20, 20))
    # HUD indicators
    if has_double_jump:
        hud = pygame.transform.smoothscale(wing_img, (30, 22))
        screen.blit(hud, (20, 55))
        dj = ui_font.render("x2 Jump", True, BLACK)
        screen.blit(dj, (55, 52))
    if shield_boost_t > 0 or has_shield:
        # tiny purple star icon next to HUD text
        star = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.polygon(star, (200,160,255,255), [(7,0),(9,4),(14,4),(10,8),(11,13),(7,10),(3,13),(4,8),(0,4),(5,4)])
        screen.blit(star, (20, 85))
        st = ui_font.render("Shield", True, BLACK)
        screen.blit(st, (40, 80))

def over_events():
    global state
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
            state = STATE_START

def draw_over_screen():
    # base dim overlay
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((255, 255, 255, 230))
    screen.blit(overlay, (0, 0))

    over = title_font.render("Game Over", True, BLACK)
    sc   = ui_font.render(f"Score: {score}", True, BLACK)
    hs   = ui_font.render(f"High Score: {high_score}", True, BLACK)
    tip  = ui_font.render("Press SPACE to return to Start", True, BLACK)

    screen.blit(over, ((WIDTH - over.get_width()) // 2, 110))
    screen.blit(sc,   ((WIDTH - sc.get_width())   // 2, 190))
    screen.blit(hs,   ((WIDTH - hs.get_width())   // 2, 230))
    screen.blit(tip,  ((WIDTH - tip.get_width())  // 2, 300))

    # medals based on thresholds
    medal = None
    if score >= THRESH_GOLD:
        medal = trophy_gold
        label = "Gold!"
    elif score >= THRESH_SILVER:
        medal = trophy_silver
        label = "Silver!"
    elif score >= THRESH_BRONZE:
        medal = trophy_bronze
        label = "Bronze!"

    if medal:
        m = pygame.transform.smoothscale(medal, (60, 60))
        screen.blit(m, ((WIDTH - 60)//2, 245))
        ml = ui_font.render(label, True, BLACK)
        screen.blit(ml, ((WIDTH - ml.get_width()) // 2, 245 + 120))

# -------------- Main loop --------------
def main():
    global state
    reset_game()
    while True:
        clock.tick(60)

        if state == STATE_START:
            start_events()
            draw_start_screen()
            pygame.display.update()
            continue

        if state == STATE_PLAYING:
            game_events()
            update_game()
            draw_play_scene()
            pygame.display.update()
            continue

        if state == STATE_OVER:
            over_events()
            draw_play_scene()
            draw_over_screen()
            pygame.display.update()
            continue

if __name__ == "__main__":
    main()
