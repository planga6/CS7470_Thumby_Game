import time
import thumby
import math

try:
    import sys
    import uselect
except ImportError:
    sys = None
    uselect = None

try:
    from machine import ADC, Pin
except ImportError:
    ADC = None
    Pin = None

thumby.display.setFPS(60)

# --- GAME STATES ---
STATE_MAIN_MENU = 0
STATE_INSTRUCTIONS = 1
STATE_SETTINGS = 2
STATE_PLAYING = 3
STATE_GAME_OVER = 4
STATE_WIN = 5
STATE_STATS = 6

current_state = STATE_MAIN_MENU
level1 = False
level2 = False
level3 = False

game_start = 0
game_time = 0

# --- MENU & SETTINGS VARIABLES ---
menu_selection = 0
settings_selection = 0  # 0: Visibility, 1: Clap->Light, 2: Secondary Joystick
visibility_levels = ["Dim", "Normal", "Bright"]
visibility_radii = [10, 14, 20]
visibility_index = 1
sound_reveal_enabled = True
joystick_enabled = True
dynamic_difficulty_enabled = True
instruction_lines = [
    "-- GOAL --",
    "3stars+exit",
    "Dodge foes!",
    "-----------",
    "- CONTROLS-",
    "Move:DPad/J",
    "A/Clap:Lght",
    "B/Shad:Clok",
    "-----------",
    "B: Back"
]
scroll_offset = 0
max_scroll = max(0, len(instruction_lines) - 4)

# --- ILLUMINATION / SOUND SENSOR STATE ---
REVEAL_DURATION = 2500          # Temporary illumination boost duration (ms)
REVEAL_COOLDOWN = 3500          # Cooldown before another reveal can trigger (ms)
REVEAL_BOOST_RADIUS = 14        # Extra pixels added to sight radius while illuminated
reveal_active = False
reveal_start = 0
reveal_cooldown_end = time.ticks_ms()
last_reveal_source = "NONE"

# Serial bridge input state (PC/Arduino -> Thumby)
serial_poll = None
if sys is not None and uselect is not None and hasattr(sys, "stdin"):
    try:
        serial_poll = uselect.poll()
        serial_poll.register(sys.stdin, uselect.POLLIN)
    except Exception:
        serial_poll = None
serial_joy_dx = 0
serial_joy_dy = 0
serial_joy_seen = None
serial_rx = ""
serial_rx_overflow = False
JOY_TIMEOUT_MS = 300
serial_shade_active = False
prev_serial_shade_active = False

# Optional direct ADC joystick pins (leave as None when using serial bridge)
JOY_X_PIN = None
JOY_Y_PIN = None
JOY_CENTER = 32768
JOY_DEADZONE = 9000

joy_adc_x = None
joy_adc_y = None
if ADC is not None and Pin is not None and JOY_X_PIN is not None and JOY_Y_PIN is not None:
    try:
        joy_adc_x = ADC(Pin(JOY_X_PIN))
        joy_adc_y = ADC(Pin(JOY_Y_PIN))
    except Exception:
        joy_adc_x = None
        joy_adc_y = None

Playerup = bytearray([0, 60, 118, 126, 126, 118, 60, 0])
Playerdown = bytearray([0, 60, 110, 126, 126, 110, 60, 0])
Playerleft = bytearray([0, 60, 126, 90, 126, 126, 60, 0])
Playerright = bytearray([0, 60, 126, 126, 90, 126, 60, 0])
PlayerSprite = thumby.Sprite(7, 7, Playerup, key=0)
PlayerSprite.x = -1
PlayerSprite.y = 33
move_speed = 0.5

IMMUNE_DURATION = 3000          # HOLD: max duration while held/shaded
IMMUNE_COOLDOWN = 10000
BAR_WIDTH = 72
immune = False
immune_source = None            # "BTN" or "SHADE" so releasing one doesn't cancel the other
immune_start = 0
cooldown_end = time.ticks_ms()

# --- PHOTORESISTOR IMMUNITY ---
LDR_IMMUNITY_ENABLED = True   # PHOTORESISTOR IMMUNITY: Change to False fir button instead of sensor
SHOW_LDR_DOT = True           # PHOTORESISTOR IMMUNITY: test line at top-left while "covered"
serial_ldr_covered = False    # PHOTORESISTOR IMMUNITY: latest state from Arduino ("LDR:1"/"LDR:0") to determine if covered or not
prev_ldr_covered = False      # PHOTORESISTOR IMMUNITY: last frame's state in order to detect if photoresistor is newly covered

def update_ldr_immunity(now):  # PHOTORESISTOR IMMUNITY
    global immune, immune_source, immune_start, cooldown_end, prev_ldr_covered
    covered = LDR_IMMUNITY_ENABLED and serial_ldr_covered
    just_covered = covered and not prev_ldr_covered
    prev_ldr_covered = covered

    # Fresh cover starts immunity (same rule as a fresh B press)
    if just_covered and not immune and time.ticks_diff(now, cooldown_end) >= 0:
        immune = True
        immune_source = "LDR"
        immune_start = now

    # Uncover OR max duration ends it (same rule as releasing B)
    if immune and immune_source == "LDR":
        if not covered or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION:
            immune = False
            immune_source = None
            cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    if SHOW_LDR_DOT and serial_ldr_covered:
        thumby.display.drawLine(0, 1, 3, 1, 1)

# --- STARS (7x7) ---
star1 = bytearray([68, 44, 62, 31, 62, 44, 68])
starSprite1 = thumby.Sprite(7, 7, star1, 17, 21, key=0)
starSprite2 = thumby.Sprite(7, 7, star1, 41, 2, key=0)
starSprite3 = thumby.Sprite(7, 7, star1, 62, 10, key=0)
starSprite4 = thumby.Sprite(7, 7, star1, 17, 21, key=0)
starSprite5 = thumby.Sprite(7, 7, star1, 2, 2, key=0)
starSprite6 = thumby.Sprite(7, 7, star1, 40, 33, key=0)
starSprite7 = thumby.Sprite(7, 7, star1, 5, 5, key=0)
starSprite8 = thumby.Sprite(7, 7, star1, 20, 5, key=0)
starSprite9 = thumby.Sprite(7, 7, star1, 63, 10, key=0)

MAX_STARS = 9
starctr = 0

# --- LEVEL 1 WALLS ---
wall1 = bytearray([255, 255, 255, 255, 15, 15])
wall1Sprite = thumby.Sprite(2, 20, wall1, 25, 20, key=0)
wall2 = bytearray([255, 255, 255, 255, 15, 15])
wall2Sprite = thumby.Sprite(2, 20, wall2, 50, 0, key=0)
wall3 = bytearray([3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3])
wall3Sprite = thumby.Sprite(20, 2, wall3, 15, 18, key=0)

walls_level1 = [wall1Sprite, wall2Sprite, wall3Sprite]

# --- LEVEL 2 WALLS ---
wall4 = bytearray([255, 255, 255, 255, 15, 15])
wall4Sprite = thumby.Sprite(2, 20, wall4, 10, 20, key=0)

wall5 = bytearray([255, 255, 255, 255, 15, 15])
wall5Sprite = thumby.Sprite(2, 20, wall5, 50, 20, key=0)

wall6 = bytearray([3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3])
wall6Sprite = thumby.Sprite(20, 2, wall6, 15, 18, key=0)

walls_level2 = [wall4Sprite, wall5Sprite, wall6Sprite]

# --- LEVEL 3 WALLS ---
wall7 = bytearray([255, 255, 255, 255, 15, 15])
wall7Sprite = thumby.Sprite(2, 20, wall7, 15, 0, key=0)

wall8 = bytearray([255, 255, 255, 255, 15, 15])
wall8Sprite = thumby.Sprite(2, 20, wall8, 35, 20, key=0)

wall9 = bytearray([3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3])
wall9Sprite = thumby.Sprite(20, 2, wall9, 40, 15, key=0)

walls_level3 = [wall7Sprite, wall8Sprite, wall9Sprite]
star1C = False
star2C = False
star3C = False
star4C = False
star5C = False
star6C = False
star7C = False
star8C = False
star9C = False

def checkWall(x, y, walls):
    for wall in walls:
        if (x + 7 > wall.x and x < wall.x + wall.width and y + 7 > wall.y and y < wall.y + wall.height):
            return True
    return False

def collect_stars(player, star):
    if (player.x < star.x + 7 and player.x + 7 > star.x and player.y < star.y + 7 and player.y + 7 > star.y):
        return True
    return False

fullheart = bytearray([14, 31, 62, 124, 62, 31, 14])
heart1= bytearray([10,31,62,124,62,31,14])
heart2 = bytearray([10,17,62,124,62,31,14])
heart3 = bytearray([10,17,34,124,62,31,14])
heart4 = bytearray([10,17,34,68,62,31,14])
heart5 = bytearray([10,17,34,68,34,31,14])
heart6 = bytearray([10,17,34,68,34,17,14])
heart7= bytearray([10,17,34,68,34,17,10])

heartSprite = thumby.Sprite(7, 7, fullheart + heart1 + heart2 + heart3 + heart4 + heart5 + heart6 + heart7, 64, 31, key=0)
heartctr = 0
MAX_HEARTS = 7

def hearts():
    thumby.display.drawFilledRectangle(63, 30, 9, 9, 0)
    thumby.display.drawSprite(heartSprite)

difficulty = 'medium'
monster_speed = 0.05

def dynamic_difficulty():
    global difficulty,monster_speed,heartctr,REVEAL_DURATION,REVEAL_BOOST_RADIUS, dynamic_difficulty_enabled

    #set difficulty based on heart count
    if dynamic_difficulty_enabled:

        if heartctr in [0,1]:
            difficulty = 'hard'
        if heartctr in [2,3]:
            difficulty = 'medium'
        if heartctr in [4,5,6,7]:
            difficulty = 'easy'
        
        if difficulty == 'hard':
            monster_speed = 0.08
            REVEAL_DURATION = 2000
            REVEAL_BOOST_RADIUS = 10 
        if difficulty == 'medium':
            monster_speed = 0.05
            REVEAL_DURATION = 2500 
            REVEAL_BOOST_RADIUS = 14  
        if difficulty == 'easy':
            monster_speed = 0.01
            REVEAL_DURATION = 5000 
            REVEAL_BOOST_RADIUS = 20  

    #updating monster speeds
    for monsters in (LEVEL_1_MONSTERS, LEVEL_2_MONSTERS, LEVEL_3_MONSTERS):
        for monster in monsters:
            monster.speed = monster_speed


class HorizontalMovingMonster:
    def __init__(self, sprite_bytearray, min_x, max_x, x, y, speed, dir):
        self.sprite = thumby.Sprite(7, 7, sprite_bytearray, x, y, key=0)
        self.min_x, self.max_x = min_x, max_x # left and right boundaries
        self.x, self.y = x, y
        self.speed = speed
        self.dir = dir  # 1 is right, -1 is left
        self.t = 0

    def update(self):
        self.x += self.dir * self.speed
        self.t += 0.2
        if self.x >= self.max_x:
            self.x, self.dir = self.max_x, -1
        elif self.x <= self.min_x:
            self.x, self.dir = self.min_x, 1
        self.sprite.mirrorX = (self.dir == 1)
        self.sprite.x, self.sprite.y = self.x, int(math.sin(self.t) * 3 + self.y)

class VerticalMovingMonster:
    def __init__(self, sprite_bytearray, min_y, max_y, x, y, speed, dir):
        self.sprite = thumby.Sprite(
                    7, 7, sprite_bytearray, x, y, key=0)
        self.min_y, self.max_y = min_y, max_y # top and bottom boundaries
        self.x, self.y = x, y
        self.speed = speed
        self.dir = dir  # 1 is up, -1 is down
        self.t = 0

    def update(self):
        self.y += self.dir * self.speed
        self.t += 0.2
        if self.y >= self.max_y:
            self.y, self.dir = self.max_y, -1
        elif self.y <= self.min_y:
            self.y, self.dir = self.min_y, 1
        self.sprite.x, self.sprite.y = self.x, int(math.sin(self.t) * 2 + self.y)


MONSTER_BYTE_ARRAY = bytearray([177, 109, 62, 60, 62, 109, 177])
MONSTER_BYTE_ARRAY_2 = bytearray([12, 14, 127, 58, 63, 56, 124])
MONSTER_BYTE_ARRAY_3 = bytearray([18, 41, 125, 62, 109, 57, 18])
LEVEL_1_MONSTERS = [VerticalMovingMonster(MONSTER_BYTE_ARRAY_3, 1, 25, 3, 13, monster_speed, 1), HorizontalMovingMonster(MONSTER_BYTE_ARRAY, 15, 40, 28, 6, monster_speed, -1), HorizontalMovingMonster(
    MONSTER_BYTE_ARRAY_2, 30, 50, 40, 30, monster_speed, -1)]
LEVEL_2_MONSTERS = [VerticalMovingMonster(MONSTER_BYTE_ARRAY_3, 5, 25, 60, 15, monster_speed, 1), HorizontalMovingMonster(
    MONSTER_BYTE_ARRAY_2, 10, 40, 12, 6, monster_speed, 1), HorizontalMovingMonster(MONSTER_BYTE_ARRAY, 30, 35, 30, 25, monster_speed, -1)]
LEVEL_3_MONSTERS = [VerticalMovingMonster(
    MONSTER_BYTE_ARRAY_3, 5, 30, 5, 20, monster_speed, 1), VerticalMovingMonster(
    MONSTER_BYTE_ARRAY_3, 15, 30, 25, 20, monster_speed, -1), HorizontalMovingMonster(MONSTER_BYTE_ARRAY, 30, 50, 40, 5, monster_speed, -1), HorizontalMovingMonster(MONSTER_BYTE_ARRAY_2, 40, 65, 50, 25, monster_speed, 1)]

HIT_GRACE = 1500
hit_grace_end = time.ticks_ms()

def resetGame():
    global heartctr, immune, immune_source, cooldown_end, hit_grace_end, game_start, difficulty, monster_speed
    global star1C, star2C, star3C, star4C, star5C, star6C, star7C, star8C, star9C, starctr
    global level1, level2, level3, reveal_active, last_reveal_source
    heartctr = 0
    heartSprite.setFrame(0)
    PlayerSprite.x, PlayerSprite.y = -1, 33
    immune = False
    immune_source = None
    cooldown_end = time.ticks_ms()
    hit_grace_end = time.ticks_ms()
    star1C = star2C = star3C = False
    star4C = star5C = star6C = False
    star7C = star8C = star9C = False
    starctr = 0
    level1 = level2 = level3 = False
    reveal_active = False
    last_reveal_source = "NONE"
    difficulty = 'medium'
    monster_speed = 0.05
    game_start = time.ticks_ms()

def update_game_time():
    global game_time
    game_time = time.ticks_diff(
                    time.ticks_ms(), game_start) // 1000  # in seconds

def checkMonsterHit(monsters):
    global heartctr, hit_grace_end, current_state, game_time
    now = time.ticks_ms()
    if immune or time.ticks_diff(hit_grace_end, now) > 0:
        return
    if checkWall(PlayerSprite.x, PlayerSprite.y, [m.sprite for m in monsters]):
        heartctr += 1
        heartSprite.setFrame(heartctr)
        hit_grace_end = time.ticks_add(now, HIT_GRACE)
        if heartctr >= 7:
            update_game_time()
            current_state = STATE_GAME_OVER
    dynamic_difficulty()

# --- BRIDGE, SOUND SENSOR & JOYSTICK HELPERS ---
def poll_bridge_events(now):
    global serial_joy_dx, serial_joy_dy, serial_shade_active
    global serial_rx, serial_rx_overflow, serial_joy_seen
    global serial_ldr_covered  # PHOTORESISTOR IMMUNITY
    clap_detected = False
    if serial_poll is None:
        return False
    try:
        # Read only available characters; a partial line must never stall the game.
        for _ in range(256):
            if not serial_poll.poll(0):
                break
            char = sys.stdin.read(1)
            if not char:
                break
            if char != "\n":
                if not serial_rx_overflow:
                    if len(serial_rx) < 64:
                        serial_rx += char
                    else:
                        serial_rx_overflow = True
                continue
            msg = serial_rx.strip().upper() if not serial_rx_overflow else ""
            serial_rx = ""
            serial_rx_overflow = False
            if not msg:
                continue
            if msg.startswith("JOY:"):
                parts = msg[4:].split(",")
                if len(parts) == 2:
                    try:
                        vx = int(parts[0].strip())
                        vy = int(parts[1].strip())
                        serial_joy_dx = -1 if vx < 0 else (1 if vx > 0 else 0)
                        serial_joy_dy = -1 if vy < 0 else (1 if vy > 0 else 0)
                        serial_joy_seen = now
                    except ValueError:
                        pass
            elif msg.startswith("SHADE:"):
                val = msg[6:].strip()
                serial_shade_active = val in ("1", "TRUE", "ON")
            elif msg.startswith("LDR:"):  # PHOTORESISTOR IMMUNITY
                serial_ldr_covered = msg[4:].strip() == "1"  # PHOTORESISTOR IMMUNITY
            elif sound_reveal_enabled and ("CLAP" in msg or "SOUND" in msg or "REVEAL" in msg):
                if time.ticks_diff(now, reveal_cooldown_end) >= 0:
                    clap_detected = True
    except Exception:
        pass

    return clap_detected

def get_secondary_joystick_dir():
    if not joystick_enabled:
        return 0, 0

    dx, dy = 0, 0
    if serial_joy_seen is not None and time.ticks_diff(time.ticks_ms(), serial_joy_seen) <= JOY_TIMEOUT_MS:
        dx, dy = serial_joy_dx, serial_joy_dy

    if joy_adc_x is not None and joy_adc_y is not None:
        try:
            raw_x = joy_adc_x.read_u16()
            raw_y = joy_adc_y.read_u16()
            if raw_x < JOY_CENTER - JOY_DEADZONE:
                dx = -1
            elif raw_x > JOY_CENTER + JOY_DEADZONE:
                dx = 1
            if raw_y < JOY_CENTER - JOY_DEADZONE:
                dy = -1
            elif raw_y > JOY_CENTER + JOY_DEADZONE:
                dy = 1
        except Exception:
            pass
    return dx, dy

# --- FOG OF WAR / VISION CIRCLE MASK ---
def isqrt_int(n):
    if n <= 0:
        return 0
    x = n
    y = (x + 1) // 2
    while y < x:
        x = y
        y = (x + n // x) // 2
    return x

def apply_vision_circle(cx, cy, radius):
    r_sq = radius * radius
    top = max(2, cy - radius)
    bot = min(39, cy + radius)
    if top > 2:
        thumby.display.drawFilledRectangle(0, 2, 72, top - 2, 0)
    if bot < 39:
        thumby.display.drawFilledRectangle(0, bot + 1, 72, 39 - bot, 0)
    for y in range(top, bot + 1):
        dy = y - cy
        dx_max = isqrt_int(r_sq - dy * dy)
        left_end = cx - dx_max - 1
        right_start = cx + dx_max + 1
        if left_end >= 0:
            thumby.display.drawLine(0, y, min(71, left_end), y, 0)
        if right_start <= 71:
            thumby.display.drawLine(max(0, right_start), y, 71, y, 0)

def step_level(walls, stars_and_flags, monsters, on_complete):
    global immune, immune_source, immune_start, cooldown_end, PlayerSprite, starctr
    global prev_serial_shade_active, reveal_active, reveal_start, reveal_cooldown_end, last_reveal_source

    thumby.display.fill(0)

    now = time.ticks_ms()
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0

    clap_triggered = poll_bridge_events(now)
    shade_just_started = serial_shade_active and not prev_serial_shade_active
    prev_serial_shade_active = serial_shade_active

    # HOLD: B press or shade starts immunity while ready
    if ready:
        if thumby.buttonB.justPressed():
            immune = True
            immune_source = "BTN"
            immune_start = now
        elif shade_just_started:
            immune = True
            immune_source = "SHADE"
            immune_start = now

    # HOLD: immunity ends when held input is released/unshaded OR max duration runs out
    if immune:
        hold_released = (immune_source == "BTN" and not thumby.buttonB.pressed()) or (
            immune_source == "SHADE" and not serial_shade_active
        )
        if hold_released or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION:
            immune = False
            immune_source = None
            cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    update_ldr_immunity(now)  # PHOTORESISTOR IMMUNITY

    button_reveal = thumby.buttonA.justPressed() if hasattr(thumby.buttonA, "justPressed") else thumby.buttonA.pressed()
    if not reveal_active and time.ticks_diff(now, reveal_cooldown_end) >= 0:
        if clap_triggered:
            reveal_active = True
            reveal_start = now
            last_reveal_source = "CLAP"
        elif button_reveal:
            reveal_active = True
            reveal_start = now
            last_reveal_source = "BTN"

    if reveal_active and time.ticks_diff(now, reveal_start) >= REVEAL_DURATION:
        reveal_active = False
        reveal_cooldown_end = time.ticks_add(now, REVEAL_COOLDOWN)

    joy_dx, joy_dy = get_secondary_joystick_dir()
    move_left = thumby.buttonL.pressed() or (joy_dx < 0)
    move_right = thumby.buttonR.pressed() or (joy_dx > 0)
    move_up = thumby.buttonU.pressed() or (joy_dy < 0)
    move_down = thumby.buttonD.pressed() or (joy_dy > 0)

    if move_left and PlayerSprite.x > -1:
        newx = PlayerSprite.x - move_speed
        if not checkWall(newx, PlayerSprite.y, walls):
            PlayerSprite = thumby.Sprite(7, 7, Playerleft, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if move_right and PlayerSprite.x < 65:
        newx = PlayerSprite.x + move_speed
        if not checkWall(newx, PlayerSprite.y, walls):
            PlayerSprite = thumby.Sprite(7, 7, Playerright, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if move_up and PlayerSprite.y > -1:
        newy = PlayerSprite.y - move_speed
        if not checkWall(PlayerSprite.x, newy, walls):
            PlayerSprite = thumby.Sprite(7, 7, Playerup, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    if move_down and PlayerSprite.y < 33:
        newy = PlayerSprite.y + move_speed
        if not checkWall(PlayerSprite.x, newy, walls):
            PlayerSprite = thumby.Sprite(7, 7, Playerdown, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    for wall in walls:
        thumby.display.drawSprite(wall)

    thumby.display.drawSprite(PlayerSprite)

    all_collected = True
    for idx, (star_sprite, collected) in enumerate(stars_and_flags):
        if not collected and collect_stars(PlayerSprite, star_sprite):
            collected = True
            starctr += 1
            stars_and_flags[idx] = (star_sprite, True)
        if not collected:
            thumby.display.drawSprite(star_sprite)
            all_collected = False

    if all_collected:
        on_complete()

    for monster in monsters:
        monster.update()
        thumby.display.drawSprite(monster.sprite)

    checkMonsterHit(monsters)

    center_x = int(PlayerSprite.x) + 3
    center_y = int(PlayerSprite.y) + 3
    sight_radius = visibility_radii[visibility_index]
    if reveal_active:
        sight_radius += REVEAL_BOOST_RADIUS
    apply_vision_circle(center_x, center_y, sight_radius)

    hearts()

    if immune:
        remaining = IMMUNE_DURATION - time.ticks_diff(now, immune_start)
        if remaining > 1000 or (remaining // 100) % 2 == 0:
            thumby.display.drawRectangle(int(PlayerSprite.x) - 1, int(PlayerSprite.y) - 1, 9, 9, 1)
        thumby.display.drawLine(0, 0, remaining * BAR_WIDTH // IMMUNE_DURATION, 0, 1)
    elif time.ticks_diff(now, cooldown_end) < 0:
        waited = IMMUNE_COOLDOWN - time.ticks_diff(cooldown_end, now)
        for x in range(0, waited * BAR_WIDTH // IMMUNE_COOLDOWN, 2):
            thumby.display.setPixel(x, 0, 1)
    else:
        thumby.display.drawFilledRectangle(BAR_WIDTH - 2, 0, 2, 2, 1)

    thumby.display.update()

def run_game_logic_level1():
    global level1, star1C, star2C, star3C
    items = [[starSprite1, star1C], [starSprite2, star2C], [starSprite3, star3C]]

    def complete_l1():
        global level1
        level1 = True
        PlayerSprite.x = 65
        PlayerSprite.y = 2

    step_level(walls_level1, items, LEVEL_1_MONSTERS, complete_l1)
    star1C, star2C, star3C = items[0][1], items[1][1], items[2][1]

def run_game_logic_level2():
    global level2, star4C, star5C, star6C
    items = [[starSprite4, star4C], [starSprite5, star5C], [starSprite6, star6C]]

    def complete_l2():
        global level2
        level2 = True               
        PlayerSprite.x = -1
        PlayerSprite.y = 33

    step_level(walls_level2, items, LEVEL_2_MONSTERS, complete_l2)
    star4C, star5C, star6C = items[0][1], items[1][1], items[2][1]

def run_game_logic_level3():
    global level3, star7C, star8C, star9C
    items = [[starSprite7, star7C], [starSprite8, star8C], [starSprite9, star9C]]

    def complete_l3():
        global level3, current_state, heartctr
        level3 = True
        update_game_time()
        current_state = STATE_WIN

    step_level(walls_level3, items, LEVEL_3_MONSTERS, complete_l3)
    star7C, star8C, star9C = items[0][1], items[1][1], items[2][1]

# --- MENU HANDLERS ---
def handle_main_menu_input():
    global current_state, menu_selection, scroll_offset
    if thumby.buttonU.pressed():
        menu_selection = max(0, menu_selection - 1)
        time.sleep(0.15)
    if thumby.buttonD.pressed():
        menu_selection = min(2, menu_selection + 1)
        time.sleep(0.15)

    if thumby.buttonA.pressed():
        if menu_selection == 0:
            resetGame()
            current_state = STATE_PLAYING
        elif menu_selection == 1:
            scroll_offset = 0
            current_state = STATE_INSTRUCTIONS
        elif menu_selection == 2:
            current_state = STATE_SETTINGS
        time.sleep(0.2)

def draw_main_menu():
    thumby.display.fill(0)
    thumby.display.drawText("8-BIT MAZE", 4, 1, 1)

    ptr_0 = ">" if menu_selection == 0 else " "
    ptr_1 = ">" if menu_selection == 1 else " "
    ptr_2 = ">" if menu_selection == 2 else " "

    thumby.display.drawText(ptr_0 + "Start", 10, 11, 1)
    thumby.display.drawText(ptr_1 + "Goal/Help", 10, 21, 1)
    thumby.display.drawText(ptr_2 + "Settings", 10, 31, 1)
    thumby.display.update()

def handle_instructions_input():
    global current_state, scroll_offset
    if thumby.buttonU.pressed():
        scroll_offset = max(0, scroll_offset - 1)
        time.sleep(0.15)
    if thumby.buttonD.pressed():
        scroll_offset = min(max_scroll, scroll_offset + 1)
        time.sleep(0.15)
    if thumby.buttonB.pressed():
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_instructions():
    thumby.display.fill(0)
    for i in range(4):
        line_idx = scroll_offset + i
        if line_idx < len(instruction_lines):
            y_pos = 1 + (i * 10)
            thumby.display.drawText(instruction_lines[line_idx], 2, y_pos, 1)
    thumby.display.update()

def handle_settings_input():
    global current_state, settings_selection, visibility_index, sound_reveal_enabled, joystick_enabled, dynamic_difficulty_enabled

    if thumby.buttonU.pressed():
        settings_selection = max(0, settings_selection - 1)
        time.sleep(0.15)
    if thumby.buttonD.pressed():
        settings_selection = min(3, settings_selection + 1)
        time.sleep(0.15)

    if thumby.buttonL.pressed() or thumby.buttonR.pressed():
        delta = -1 if thumby.buttonL.pressed() else 1
        if settings_selection == 0:
            visibility_index = max(0, min(len(visibility_levels) - 1, visibility_index + delta))
        elif settings_selection == 1:
            sound_reveal_enabled = not sound_reveal_enabled
        elif settings_selection == 2:
            joystick_enabled = not joystick_enabled
        elif settings_selection == 3:
            dynamic_difficulty_enabled = not dynamic_difficulty_enabled
            dynamic_difficulty()
        time.sleep(0.2)

    if thumby.buttonB.pressed():
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_settings():
    thumby.display.fill(0)
    p0 = ">" if settings_selection == 0 else " "
    p1 = ">" if settings_selection == 1 else " "
    p2 = ">" if settings_selection == 2 else " "
    p3 = ">" if settings_selection == 3 else " "

    clap_str = "ON" if sound_reveal_enabled else "OFF"
    joy_str = "ON" if joystick_enabled else "OFF"
    difficulty_str = "ON" if dynamic_difficulty_enabled else "OFF"


    thumby.display.drawText(f"{p0}Vis:{visibility_levels[visibility_index]}", 0, 0, 1)
    thumby.display.drawText(f"{p1}Clap:{clap_str}", 0, 8, 1)
    thumby.display.drawText(f"{p2}Joy:{joy_str}", 0, 16, 1)
    thumby.display.drawText(f"{p3}DynDiff:{difficulty_str}", 0, 24, 1)
    thumby.display.drawText("L/R:Chg B:Bk", 0, 32, 1)
    thumby.display.update()

def handle_game_over_input():
    global current_state
    if thumby.buttonA.pressed():
        current_state = STATE_STATS
        time.sleep(0.2)
    if thumby.buttonB.pressed():
        resetGame()
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_game_over():
    thumby.display.fill(0)
    thumby.display.drawText("GAME OVER", 10, 1, 1)
    thumby.display.drawText("A: Stats", 2, 20, 1)
    thumby.display.drawText("B: Menu", 2, 30, 1)
    thumby.display.update()

def handle_game_complete_input():
    global current_state
    if thumby.buttonA.pressed():
        current_state = STATE_STATS
        time.sleep(0.2)
    if thumby.buttonB.pressed():
        resetGame()
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_game_complete():
    thumby.display.fill(0)
    thumby.display.drawText("YOU WIN!", 10, 1, 1)
    thumby.display.drawText("A: Stats", 2, 20, 1)
    thumby.display.drawText("B: Menu", 2, 30, 1)
    thumby.display.update()

def handle_game_stats_input():
    global current_state
    if thumby.buttonB.pressed():
        resetGame()
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_game_stats():
    thumby.display.fill(0)
    thumby.display.drawText("STATS", 21, 0, 1)
    thumby.display.drawText("Time: " + str(game_time) + "s", 2, 8, 1)
    thumby.display.drawText("Hits: " + str(heartctr) + "/" + str(MAX_HEARTS), 2, 16, 1)
    thumby.display.drawText("Stars: " + str(starctr) + "/" + str(MAX_STARS), 2, 24, 1)
    thumby.display.drawText("B: Menu", 2, 32, 1)
    thumby.display.update()

# --- MASTER APPLICATION CONTROLLER LOOP ---
while True:
    if current_state != STATE_PLAYING:
        poll_bridge_events(time.ticks_ms())
    if current_state == STATE_MAIN_MENU:
        handle_main_menu_input()
        draw_main_menu()
    elif current_state == STATE_INSTRUCTIONS:
        handle_instructions_input()
        draw_instructions()
    elif current_state == STATE_SETTINGS:
        handle_settings_input()
        draw_settings()
    elif current_state == STATE_PLAYING:
        if not level1 and not level2 and not level3:
            run_game_logic_level1()
        elif level1 and not level2 and not level3:
            run_game_logic_level2()
        elif level1 and level2 and not level3:
            run_game_logic_level3()
    elif current_state == STATE_GAME_OVER:
        handle_game_over_input()
        draw_game_over()
    elif current_state == STATE_WIN:
        handle_game_complete_input()
        draw_game_complete()
    elif current_state == STATE_STATS:
        handle_game_stats_input()
        draw_game_stats()
    time.sleep(0.01)