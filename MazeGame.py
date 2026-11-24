import time
import thumby
import math

thumby.display.setFPS(60)

# --- GAME STATES ---
STATE_MAIN_MENU = 0
STATE_INSTRUCTIONS = 1
STATE_SETTINGS = 2
STATE_PLAYING = 3
STATE_GAME_OVER = 4

current_state = STATE_MAIN_MENU
level1 = False
level2 = False
level3 = False

# --- MENU & SETTINGS VARIABLES ---
menu_selection = 0
visibility_levels = ["Dim", "Normal", "Bright"]
visibility_index = 1

instruction_lines = [
    "--- OBJECTIVE ---",
    "Get through maze!",
    "Avoid obstacles!",
    "-----------------",
    "--- CONTROLS ---",
    "D-Pad: Move",
    "B: Stealth/Immune",
    "-----------------",
    "Press B to Back"
]
scroll_offset = 0
max_scroll = max(0, len(instruction_lines) - 4)

# --- PLAYER ---
Playerup = bytearray([0,60,118,126,126,118,60,0])
Playerdown = bytearray([0,60,110,126,126,110,60,0])
Playerleft = bytearray([0,60,126,90,126,126,60,0])
Playerright = bytearray([0,60,126,126,90,126,60,0])

PlayerSprite = thumby.Sprite(7, 7, Playerup, key=0)
PlayerSprite.x = -1
PlayerSprite.y = 33

move_speed = 0.5

IMMUNE_DURATION = 3000
IMMUNE_COOLDOWN = 10000
BAR_WIDTH = 72
immune = False
immune_start = 0
cooldown_end = time.ticks_ms()


# BITMAP: width: 7, height: 7
star1 = bytearray([68,44,62,31,62,44,68])
starSprite1 = thumby.Sprite(7, 7, star1,17,21, key=0)
starSprite2 = thumby.Sprite(7, 7, star1,41,2, key=0)
starSprite3 = thumby.Sprite(7, 7, star1,62,10, key=0)

starSprite4 = thumby.Sprite(7, 7, star1,17,21, key=0)
starSprite5 = thumby.Sprite(7, 7, star1,2,2, key=0)
starSprite6 = thumby.Sprite(7, 7, star1,40,33, key=0)

starSprite7 = thumby.Sprite(7, 7, star1,5,33, key=0)
starSprite8 = thumby.Sprite(7, 7, star1,20,5, key=0)
starSprite9 = thumby.Sprite(7, 7, star1,63,10, key=0)


#level 1 walls
wall1 = bytearray([255,255,255,255,15,15])
wall1Sprite = thumby.Sprite(2,20,wall1,25,20,key=0)

wall2 = bytearray([255,255,255,255,15,15])
wall2Sprite = thumby.Sprite(2,20,wall2,50,0,key=0)

wall3 = bytearray([3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3])
wall3Sprite = thumby.Sprite(20,2,wall3,15,18,key=0)

walls_level1 = [wall1Sprite, wall2Sprite, wall3Sprite]

#level 2 walls

wall4 = bytearray([255,255,255,255,15,15])
wall4Sprite = thumby.Sprite(2,20,wall4,10,20,key=0)

wall5 = bytearray([255,255,255,255,15,15])
wall5Sprite = thumby.Sprite(2,20,wall5,50,20,key=0)

wall6 = bytearray([3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3])
wall6Sprite = thumby.Sprite(20,2,wall6,15,18,key=0)

walls_level2 = [wall4Sprite, wall5Sprite,wall6Sprite]

#level 3 walls

wall7 = bytearray([255,255,255,255,15,15])
wall7Sprite = thumby.Sprite(2,20,wall7,15,0,key=0)

wall8 = bytearray([255,255,255,255,15,15])
wall8Sprite = thumby.Sprite(2,20,wall8,35,20,key=0)

wall9 = bytearray([3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3])
wall9Sprite = thumby.Sprite(20,2,wall9,40,15,key=0)

walls_level3 = [wall7Sprite, wall8Sprite,wall9Sprite]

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


def collect_stars(player,star):
    if (player.x < star.x + 7 and player.x + 7 > star.x and player.y < star.y + 7 and player.y + 7 > star.y):
        return True

# --- HEARTS ---
fullheart = bytearray([14,31,62,124,62,31,14])
twoheart= bytearray([10,17,34,124,62,31,14])
oneheart = bytearray([10,17,34,68,34,31,14])
noheart = bytearray([10,17,34,68,34,17,10])

heartSprite = thumby.Sprite(7,7, fullheart+twoheart+oneheart+noheart, 64,31,key=0)

heartctr = 0

def hearts():  # Showing the hearts
    thumby.display.drawSprite(heartSprite)  # COLLISION: A-button test removed; monster hits now change the frame

# --- MONSTERS ---
class WaveMonster:
    def __init__(self, sprite_bytearray, min_x, max_x, x, y, speed, dir, t):
        self.sprite = thumby.Sprite(7, 7, sprite_bytearray, x, y, key=0)
        self.min_x, self.max_x = min_x, max_x # left and right boundaries
        self.x, self.y = x, y
        self.speed = speed
        self.dir = dir  # 1 is right, -1 is left
        self.t = t

    def update(self):
        self.x += self.dir * self.speed
        self.t += 0.2

        # If reach bounds, change direction
        if self.x >= self.max_x:
            self.x, self.dir = self.max_x, -1
        elif self.x <= self.min_x:
            self.x, self.dir = self.min_x, 1

        if self.dir == 1:
            self.sprite.mirrorX = True
        else:
            self.sprite.mirrorX = False

        # Set position - bob up and down on sine wave
        self.sprite.x, self.sprite.y = self.x, int(
            math.sin(self.t) * 3 + self.y)

class VerticalMonster:
    def __init__(self, sprite_bytearray, min_y, max_y, x, y, speed, dir, t):
        self.sprite = thumby.Sprite(
                    7, 7, sprite_bytearray, x, y, key=0)
        self.min_y, self.max_y = min_y, max_y # top and bottom boundaries
        self.x, self.y = x, y
        self.speed = speed
        self.dir = dir  # 1 is top, -1 is bottom
        self.t = t

    def update(self):
        self.y += self.dir * self.speed
        self.t += 0.2

        # If reach bounds, change direction top/bottom
        if self.y >= self.max_y:
            self.y, self.dir = self.max_y, -1
        elif self.y <= self.min_y:
            self.y, self.dir = self.min_y, 1

        # Set position - bob up and down on sine wave
        self.sprite.x, self.sprite.y = self.x, int(math.sin(self.t) * 2 + self.y)

MONSTER_BYTE_ARRAY = bytearray([177, 109, 62, 60, 62, 109, 177])
MONSTER_BYTE_ARRAY_2 = bytearray([12, 14, 127, 58, 63, 56, 124])
MONSTER_BYTE_ARRAY_3 = bytearray([18, 41, 125, 62, 109, 57, 18])

LEVEL_1_MONSTERS = [VerticalMonster(MONSTER_BYTE_ARRAY_3, 1, 25, 3, 13, 0.1, 1, 0), WaveMonster(MONSTER_BYTE_ARRAY, 15, 40, 28, 4, 0.1, 1, 0), WaveMonster(
    MONSTER_BYTE_ARRAY_2, 30, 50, 40, 30, 0.1, -1, 0)]
LEVEL_2_MONSTERS = []
LEVEL_3_MONSTERS = []

# --- MONSTER COLLISION ---
HIT_GRACE = 1500                  # ms after a hit when monsters can't hurt again
hit_grace_end = time.ticks_ms()   # when the post-hit grace period ends

def resetGame():  # fresh start for Retry or Menu -> Start
    global heartctr, immune, cooldown_end, hit_grace_end, star1C, star2C, star3C
    heartctr = 0
    heartSprite.setFrame(0)
    PlayerSprite.x, PlayerSprite.y = -1, 33
    immune = False
    cooldown_end = time.ticks_ms()
    hit_grace_end = time.ticks_ms()
    star1C = star2C = star3C = False  # stars reappear on a new run

def checkMonsterHit(monsters):  # COLLISION
    global heartctr, hit_grace_end, current_state
    now = time.ticks_ms()
    if immune or time.ticks_diff(hit_grace_end, now) > 0:
        return  # immune or just hit: no damage
    # Same box-overlap test as walls, using each monster's drawn position
    if checkWall(PlayerSprite.x, PlayerSprite.y, [m.sprite for m in monsters]):
        heartctr += 1
        heartSprite.setFrame(heartctr)
        hit_grace_end = time.ticks_add(now, HIT_GRACE)
        if heartctr >= 3:
            resetGame()
            current_state = STATE_GAME_OVER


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
    global current_state, visibility_index
    if thumby.buttonL.pressed():
        visibility_index = max(0, visibility_index - 1)
        time.sleep(0.2)
    if thumby.buttonR.pressed():
        visibility_index = min(len(visibility_levels) - 1, visibility_index + 1)
        time.sleep(0.2)
    if thumby.buttonB.pressed():
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_settings():
    thumby.display.fill(0)
    thumby.display.drawText("VISIBILITY", 6, 1, 1)
    thumby.display.drawText("<- Adjust ->", 2, 13, 1)
    thumby.display.drawText(f"Level: {visibility_levels[visibility_index]}", 2, 23, 1)
    thumby.display.drawText("B: Back", 2, 33, 1)
    thumby.display.update()

def handle_game_over_input():
    global current_state
    if thumby.buttonA.pressed():
        current_state = STATE_PLAYING
        time.sleep(0.2)
    if thumby.buttonB.pressed():
        current_state = STATE_MAIN_MENU
        time.sleep(0.2)

def draw_game_over():
    thumby.display.fill(0)
    thumby.display.drawText("GAME OVER", 10, 1, 1)
    thumby.display.drawText("A: Retry", 2, 20, 1)
    thumby.display.drawText("B: Menu", 2, 30, 1)
    thumby.display.update()


# --- GAME LOOP LOGIC ---
def run_game_logic_level1():
    global immune, immune_start, cooldown_end, PlayerSprite, current_state,star1C,star2C,star3C,level1

    thumby.display.fill(0)

    now = time.ticks_ms()
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0

    if thumby.buttonB.justPressed():
        if ready:
            immune = True
            immune_start = now

   
    # HOLD: immunity ends when B is released OR the max duration runs out
    if immune and (not thumby.buttonB.pressed() or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION):
        immune = False
        cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    if thumby.buttonL.pressed() == True and PlayerSprite.x > -1:
        newx = PlayerSprite.x - move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level1):
            PlayerSprite = thumby.Sprite(7, 7, Playerleft, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonR.pressed() == True and PlayerSprite.x < 65:
        newx = PlayerSprite.x + move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level1):
            PlayerSprite = thumby.Sprite(7, 7, Playerright, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonU.pressed() == True and PlayerSprite.y > -1:
        newy = PlayerSprite.y - move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level1):
            PlayerSprite = thumby.Sprite(7, 7, Playerup, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    if thumby.buttonD.pressed() == True and PlayerSprite.y < 33:
        newy = PlayerSprite.y + move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level1):
            PlayerSprite = thumby.Sprite(7, 7, Playerdown, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    thumby.display.drawSprite(wall1Sprite)
    thumby.display.drawSprite(wall2Sprite)
    thumby.display.drawSprite(wall3Sprite)
    thumby.display.drawSprite(PlayerSprite)

    collect_stars(PlayerSprite,starSprite1)
    collect_stars(PlayerSprite,starSprite2)
    collect_stars(PlayerSprite,starSprite3)

    if collect_stars(PlayerSprite,starSprite1):
        star1C = True
    if not star1C:
        thumby.display.drawSprite(starSprite1)
    if collect_stars(PlayerSprite,starSprite2):
        star2C = True
    if not star2C:
        thumby.display.drawSprite(starSprite2)
    if collect_stars(PlayerSprite,starSprite3):
        star3C = True
    if not star3C:
        thumby.display.drawSprite(starSprite3)
    
    if star1C and star2C and star3C:
        level1 = True
        PlayerSprite.x = 65
        PlayerSprite.y = 2

    hearts()

    # Update the monster's position and draw them on the screen
    for monster in LEVEL_1_MONSTERS:
        monster.update()
        thumby.display.drawSprite(monster.sprite)

    checkMonsterHit(LEVEL_1_MONSTERS)  # runs after monsters move so positions are current and if user hits monster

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

def run_game_logic_level2():
    global immune, immune_start, cooldown_end, PlayerSprite, current_state,star4C,star5C,star6C,level2

    thumby.display.fill(0)

    now = time.ticks_ms()
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0

    if thumby.buttonB.justPressed():
        if ready:
            immune = True
            immune_start = now

   # HOLD: immunity ends when B is released OR the max duration runs out
    if immune and (not thumby.buttonB.pressed() or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION):
        immune = False
        cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    if thumby.buttonL.pressed() == True and PlayerSprite.x > -1:
        newx = PlayerSprite.x - move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level2):
            PlayerSprite = thumby.Sprite(7, 7, Playerleft, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonR.pressed() == True and PlayerSprite.x < 65:
        newx = PlayerSprite.x + move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level2):
            PlayerSprite = thumby.Sprite(7, 7, Playerright, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonU.pressed() == True and PlayerSprite.y > -1:
        newy = PlayerSprite.y - move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level2):
            PlayerSprite = thumby.Sprite(7, 7, Playerup, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    if thumby.buttonD.pressed() == True and PlayerSprite.y < 33:
        newy = PlayerSprite.y + move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level2):
            PlayerSprite = thumby.Sprite(7, 7, Playerdown, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    thumby.display.drawSprite(wall4Sprite)
    thumby.display.drawSprite(wall5Sprite)
    thumby.display.drawSprite(wall6Sprite)
    thumby.display.drawSprite(PlayerSprite)

    collect_stars(PlayerSprite,starSprite4)
    collect_stars(PlayerSprite,starSprite5)
    collect_stars(PlayerSprite,starSprite6)

    if collect_stars(PlayerSprite,starSprite4):
        star4C = True
    if not star4C:
        thumby.display.drawSprite(starSprite4)
    if collect_stars(PlayerSprite,starSprite5):
        star5C = True
    if not star5C:
        thumby.display.drawSprite(starSprite5)
    if collect_stars(PlayerSprite,starSprite6):
        star6C = True
    if not star6C:
        thumby.display.drawSprite(starSprite6)

    if star4C and star5C and star6C:
        level2 = True
        PlayerSprite.x = -1
        PlayerSprite.y = 33

    hearts()

    # Update the monster's position and draw them on the screen
    for monster in LEVEL_2_MONSTERS:
        monster.update()
        thumby.display.drawSprite(monster.sprite)

    checkMonsterHit(LEVEL_2_MONSTERS)  # runs after monsters move so positions are current and if user hits monster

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

def run_game_logic_level3():
    global immune, immune_start, cooldown_end, PlayerSprite, current_state,star7C,star8C,star9C,level3

    thumby.display.fill(0)

    now = time.ticks_ms()
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0

    if thumby.buttonB.justPressed():
        if ready:
            immune = True
            immune_start = now

    # HOLD: immunity ends when B is released OR the max duration runs out
    if immune and (not thumby.buttonB.pressed() or time.ticks_diff(now, immune_start) >= IMMUNE_DURATION):
        immune = False
        cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    if thumby.buttonL.pressed() == True and PlayerSprite.x > -1:
        newx = PlayerSprite.x - move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level3):
            PlayerSprite = thumby.Sprite(7, 7, Playerleft, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonR.pressed() == True and PlayerSprite.x < 65:
        newx = PlayerSprite.x + move_speed
        if not checkWall(newx, PlayerSprite.y, walls_level3):
            PlayerSprite = thumby.Sprite(7, 7, Playerright, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if thumby.buttonU.pressed() == True and PlayerSprite.y > -1:
        newy = PlayerSprite.y - move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level3):
            PlayerSprite = thumby.Sprite(7, 7, Playerup, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    if thumby.buttonD.pressed() == True and PlayerSprite.y < 33:
        newy = PlayerSprite.y + move_speed
        if not checkWall(PlayerSprite.x, newy, walls_level3):
            PlayerSprite = thumby.Sprite(7, 7, Playerdown, PlayerSprite.x, PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    thumby.display.drawSprite(wall7Sprite)
    thumby.display.drawSprite(wall8Sprite)
    thumby.display.drawSprite(wall9Sprite)
    thumby.display.drawSprite(PlayerSprite)

    collect_stars(PlayerSprite,starSprite7)
    collect_stars(PlayerSprite,starSprite8)
    collect_stars(PlayerSprite,starSprite9)

    if collect_stars(PlayerSprite,starSprite7):
        star7C = True
    if not star7C:
        thumby.display.drawSprite(starSprite7)
    if collect_stars(PlayerSprite,starSprite8):
        star8C = True
    if not star8C:
        thumby.display.drawSprite(starSprite8)
    if collect_stars(PlayerSprite,starSprite9):
        star9C = True
    if not star9C:
        thumby.display.drawSprite(starSprite9)
    
    if star7C and star8C and star9C:
        level3 = True

    hearts()

    # Update the monster's position and draw them on the screen
    for monster in LEVEL_3_MONSTERS:
        monster.update()
        thumby.display.drawSprite(monster.sprite)

    checkMonsterHit(LEVEL_3_MONSTERS)  # runs after monsters move so positions are current and if user hits monster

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

# --- MASTER APPLICATION CONTROLLER LOOP ---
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
        if level1 == False and level2 == False and level3 == False: 
            run_game_logic_level1()
        if level1 == True and level2 == False and level3 == False: 
            run_game_logic_level2()
        if level1 == True and level2 == True and level3 == False: 
            run_game_logic_level3()
       
    elif current_state == STATE_GAME_OVER:
        handle_game_over_input()
        draw_game_over()
        level1 = False
        level2 = False
        level3 = False
        
        star1C = False
        star2C = False
        star3C = False
        star4C = False
        star5C = False
        star6C = False
        star7C = False
        star8C = False
        star9C = False

    time.sleep(0.01)
