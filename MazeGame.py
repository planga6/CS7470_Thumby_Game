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

current_state = STATE_MAIN_MENU

# --- MENU & SETTINGS VARIABLES ---
menu_selection = 0
settings_selection = 0  # 0: Visibility, 1: Clap->Light, 2: Secondary Joystick

visibility_levels = ["Dim", "Normal", "Bright"]
visibility_radii = [10, 14, 20]
visibility_index = 1

sound_reveal_enabled = True
joystick_enabled = True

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
serial_shade_active = False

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

# --- PLAYER ---
Playerup = bytearray([0, 60, 118, 126, 126, 118, 60, 0])
Playerdown = bytearray([0, 60, 110, 126, 126, 110, 60, 0])
Playerleft = bytearray([0, 60, 126, 90, 126, 126, 60, 0])
Playerright = bytearray([0, 60, 126, 126, 90, 126, 60, 0])

PlayerSprite = thumby.Sprite(7, 7, Playerup, key=0)
PlayerSprite.x = -1
PlayerSprite.y = 33

move_speed = 0.5

IMMUNE_DURATION = 3000          # HOLD: maximum time immunity lasts while active
IMMUNE_COOLDOWN = 10000
BAR_WIDTH = 72
immune = False
immune_start = 0
cooldown_end = time.ticks_ms()

# BITMAP: width: 7, height: 7
star1 = bytearray([68, 44, 62, 31, 62, 44, 68])
starSprite1 = thumby.Sprite(7, 7, star1, 17, 21, key=0)
starSprite2 = thumby.Sprite(7, 7, star1, 41, 2, key=0)
starSprite3 = thumby.Sprite(7, 7, star1, 62, 10, key=0)

# --- WALLS ---
wall1 = bytearray([255, 255, 255, 255, 15, 15])
wall1Sprite = thumby.Sprite(2, 20, wall1, 25, 20, key=0)

wall2 = bytearray([255, 255, 255, 255, 15, 15])
wall2Sprite = thumby.Sprite(2, 20, wall2, 50, 0, key=0)

wall3 = bytearray([3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3])
wall3Sprite = thumby.Sprite(20, 2, wall3, 15, 18, key=0)

walls = [wall1Sprite, wall2Sprite, wall3Sprite]

def checkWall(x, y, walls):
    for wall in walls:
        if (x + 7 > wall.x and x < wall.x + wall.width and y + 7 > wall.y and y < wall.y + wall.height):
            return True
    return False

def collect_stars(player, star):
    if (player.x < star.x + 7 and player.x + 7 > star.x and player.y < star.y + 7 and player.y + 7 > star.y):
        return True
    return False

star1C = False
star2C = False
star3C = False

# --- HEARTS ---
fullheart = bytearray([14, 31, 62, 124, 62, 31, 14])
twoheart = bytearray([10, 17, 34, 124, 62, 31, 14])
oneheart = bytearray([10, 17, 34, 68, 34, 31, 14])
noheart = bytearray([10, 17, 34, 68, 34, 17, 10])

heartSprite = thumby.Sprite(7, 7, fullheart + twoheart + oneheart + noheart, 64, 31, key=0)
heartctr = 0

def hearts():
    # Clear a small backing box around the 7x7 heart at (64, 31) so walls don't clutter it
    thumby.display.drawFilledRectangle(63, 30, 9, 9, 0)
    thumby.display.drawSprite(heartSprite)

# --- MONSTERS ---
class Monster:
    def __init__(self, sprite_bytearray, min_x, max_x, x, y, speed, dir, t):
        self.sprite = thumby.Sprite(7, 7, sprite_bytearray, x, y, key=0)
        self.min_x, self.max_x = min_x, max_x
        self.x, self.y = x, y
        self.speed = speed
        self.dir = dir
        self.t = t

    def update(self):
        self.x += self.dir * self.speed
        self.t += 0.2

        if self.x >= self.max_x:
            self.x, self.dir = self.max_x, -1
        elif self.x <= self.min_x:
            self.x, self.dir = self.min_x, 1

        self.sprite.x, self.sprite.y = self.x, int(math.sin(self.t) * 3 + self.y)

MONSTER_BYTE_ARRAY = bytearray([177, 109, 62, 60, 62, 109, 177])
monsters = [
    Monster(MONSTER_BYTE_ARRAY, 15, 40, 28, 4, 0.1, 1, 0),
    Monster(MONSTER_BYTE_ARRAY, 30, 50, 40, 30, 0.1, -1, 0)
]

# --- MONSTER COLLISION ---
HIT_GRACE = 1500
hit_grace_end = time.ticks_ms()

def resetGame():
    global heartctr, immune, cooldown_end, hit_grace_end, star1C, star2C, star3C
    global reveal_active, last_reveal_source
    heartctr = 0
    heartSprite.setFrame(0)
    PlayerSprite.x, PlayerSprite.y = -1, 33
    immune = False
    cooldown_end = time.ticks_ms()
    hit_grace_end = time.ticks_ms()
    star1C = star2C = star3C = False
    reveal_active = False
    last_reveal_source = "NONE"

def checkMonsterHit():
    global heartctr, hit_grace_end, current_state
    now = time.ticks_ms()
    if immune or time.ticks_diff(hit_grace_end, now) > 0:
        return
    if checkWall(PlayerSprite.x, PlayerSprite.y, [m.sprite for m in monsters]):
        heartctr += 1
        heartSprite.setFrame(heartctr)
        hit_grace_end = time.ticks_add(now, HIT_GRACE)
        if heartctr >= 3:
            resetGame()
            current_state = STATE_GAME_OVER

# --- BRIDGE, SOUND SENSOR & JOYSTICK HELPERS ---
def poll_bridge_events(now):
    """
    Reads available serial lines from PC/Arduino bridge.
    Supports sound triggers ('CLAP', 'SOUND', 'REVEAL'),
    joystick updates ('JOY:dx,dy'), and optional shade state ('SHADE:1'/'SHADE:0').
    Returns True if a valid sound-reveal event arrived.
    """
    global serial_joy_dx, serial_joy_dy, serial_shade_active
    clap_detected = False

    if serial_poll is None:
        return False

    try:
        while serial_poll.poll(0):
            line = sys.stdin.readline()
            if not line:
                break
            msg = line.strip().upper()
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
                    except ValueError:
                        pass
            elif msg.startswith("SHADE:"):
                val = msg[6:].strip()
                serial_shade_active = val in ("1", "TRUE", "ON")
            elif sound_reveal_enabled and ("CLAP" in msg or "SOUND" in msg or "REVEAL" in msg):
                if time.ticks_diff(now, reveal_cooldown_end) >= 0:
                    clap_detected = True
    except Exception:
        pass

    return clap_detected

def get_secondary_joystick_dir():
    """Returns (dx, dy) in {-1, 0, 1} from serial bridge joystick or direct ADC pins."""
    if not joystick_enabled:
        return 0, 0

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
    global current_state, settings_selection, visibility_index, sound_reveal_enabled, joystick_enabled

    if thumby.buttonU.pressed():
        settings_selection = max(0, settings_selection - 1)
        time.sleep(0.15)
    if thumby.buttonD.pressed():
        settings_selection = min(2, settings_selection + 1)
        time.sleep(0.15)

    if thumby.buttonL.pressed() or thumby.buttonR.pressed():
        delta = -1 if thumby.buttonL.pressed() else 1
        if settings_selection == 0:
            visibility_index = max(0, min(len(visibility_levels) - 1, visibility_index + delta))
        elif settings_selection == 1:
            sound_reveal_enabled = not sound_reveal_enabled
        elif settings_selection == 2:
            joystick_enabled = not joystick_enabled
        time.sleep(0.2)

    if thumby.buttonB.pressed():
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_settings():
    thumby.display.fill(0)
    p0 = ">" if settings_selection == 0 else " "
    p1 = ">" if settings_selection == 1 else " "
    p2 = ">" if settings_selection == 2 else " "

    clap_str = "ON" if sound_reveal_enabled else "OFF"
    joy_str = "ON" if joystick_enabled else "OFF"

    thumby.display.drawText(f"{p0}Vis:{visibility_levels[visibility_index]}", 2, 1, 1)
    thumby.display.drawText(f"{p1}Clap:{clap_str}", 2, 11, 1)
    thumby.display.drawText(f"{p2}Joy:{joy_str}", 2, 21, 1)
    thumby.display.drawText("L/R:Chg B:Bk", 2, 31, 1)
    thumby.display.update()

def handle_game_over_input():
    global current_state
    if thumby.buttonA.pressed():
        resetGame()
        current_state = STATE_PLAYING
        time.sleep(0.2)
    if thumby.buttonB.pressed():
        resetGame()
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_game_over():
    thumby.display.fill(0)
    thumby.display.drawText("GAME OVER", 10, 1, 1)
    thumby.display.drawText("A: Retry", 2, 20, 1)
    thumby.display.drawText("B: Menu", 2, 30, 1)
    thumby.display.update()

# --- GAME LOOP LOGIC ---
def run_game_logic():
    global immune, immune_start, cooldown_end, PlayerSprite, current_state
    global star1C, star2C, star3C, reveal_active, reveal_start, reveal_cooldown_end, last_reveal_source

    thumby.display.fill(0)

    now = time.ticks_ms()
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0

    clap_triggered = poll_bridge_events(now)
    cloak_held = thumby.buttonB.pressed() or serial_shade_active
    cloak_just_pressed = thumby.buttonB.justPressed() or (serial_shade_active and not immune)

    if cloak_just_pressed and ready:
        immune = True
        immune_start = now

    if immune and (not cloak_held or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION):
        immune = False
        cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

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

    # Draw maze walls, player, stars, and monsters
    thumby.display.drawSprite(wall1Sprite)
    thumby.display.drawSprite(wall2Sprite)
    thumby.display.drawSprite(wall3Sprite)
    thumby.display.drawSprite(PlayerSprite)

    if collect_stars(PlayerSprite, starSprite1):
        star1C = True
    if not star1C:
        thumby.display.drawSprite(starSprite1)

    if collect_stars(PlayerSprite, starSprite2):
        star2C = True
    if not star2C:
        thumby.display.drawSprite(starSprite2)

    if collect_stars(PlayerSprite, starSprite3):
        star3C = True
    if not star3C:
        thumby.display.drawSprite(starSprite3)

    for monster in monsters:
        monster.update()
        thumby.display.drawSprite(monster.sprite)

    checkMonsterHit()

    # Apply circular vision mask over the maze
    center_x = int(PlayerSprite.x) + 3
    center_y = int(PlayerSprite.y) + 3
    sight_radius = visibility_radii[visibility_index]
    if reveal_active:
        sight_radius += REVEAL_BOOST_RADIUS
    apply_vision_circle(center_x, center_y, sight_radius)

    # Draw persistent HUD: heartSprite (health) + immunity/cooldown bar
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

# --- MASTER LOOP ---
while True:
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
        run_game_logic()
    elif current_state == STATE_GAME_OVER:
        handle_game_over_input()
        draw_game_over()

    time.sleep(0.01)
