import thumby
import time

thumby.display.setFPS(60)

Playerup = bytearray([0,60,118,126,126,118,60,0])
Playerdown = bytearray([0,60,110,126,126,110,60,0])
Playerleft = bytearray([0,60,126,90,126,126,60,0])
Playerright = bytearray([0,60,126,126,90,126,60,0])

PlayerSprite = thumby.Sprite(7, 7,Playerup, key=0)

PlayerSprite.x = -1
PlayerSprite.y = 33

move_speed = 0.5 #speed of player

IMMUNE_DURATION = 3000          # IMMUNITY: how long immunity lasts (ms)
IMMUNE_COOLDOWN = 10000         # IMMUNITY: wait time before it can be used again (ms)
BAR_WIDTH = 72                  # IMMUNITY: bar spans the full screen width
immune = False                  # IMMUNITY: True while the player can't be hurt
immune_start = 0                # IMMUNITY: when immunity started
cooldown_end = time.ticks_ms()  # IMMUNITY: when immunity becomes available again

wall1= bytearray([255,255,255,255,15,15])
wall1Sprite = thumby.Sprite(2,20,wall1,25,20,key = 0)

wall2= bytearray([255,255,255,255,15,15])
wall2Sprite = thumby.Sprite(2,20,wall2,50,0,key = 0)

wall3 = bytearray([3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3,3])
wall3Sprite = thumby.Sprite(20,2,wall3,15,18,key = 0)

walls = [wall1Sprite,wall2Sprite,wall3Sprite]

def checkWall(x,y,walls): #checking wall collisions
    for wall in walls:
        if (x + 7 > wall.x and x < wall.x + wall.width and y + 7 > wall.y and y < wall.y + wall.height):
            return True
    return False

# Main loop
while(1):
    thumby.display.fill(0) # Fill canvas to black

    now = time.ticks_ms()  # IMMUNITY
    ready = not immune and time.ticks_diff(now, cooldown_end) >= 0  # IMMUNITY (new)

    # IMMUNITY: B button starts immunity only when it's ready
    if thumby.buttonB.justPressed():
        if ready:
            immune = True
            immune_start = now

    # IMMUNITY: turn immunity off when time runs out and start the cooldown
    if immune and time.ticks_diff(now, immune_start) >= IMMUNE_DURATION:
        immune = False
        cooldown_end = time.ticks_add(now, IMMUNE_COOLDOWN)

    if (thumby.buttonL.pressed() == True and PlayerSprite.x > -1 ): #Dpad movement
        newx = PlayerSprite.x - move_speed
        if not checkWall(newx,PlayerSprite.y,walls):
            PlayerSprite = thumby.Sprite(7, 7,Playerleft,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if (thumby.buttonR.pressed() == True and PlayerSprite.x < 65):
        newx = PlayerSprite.x + move_speed
        if not checkWall(newx,PlayerSprite.y,walls):
            PlayerSprite = thumby.Sprite(7, 7,Playerright,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.x = newx

    if (thumby.buttonU.pressed() == True and PlayerSprite.y > -1):
        newy = PlayerSprite.y - move_speed
        if not checkWall(PlayerSprite.x,newy,walls):
            PlayerSprite = thumby.Sprite(7, 7,Playerup,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    if (thumby.buttonD.pressed() == True and PlayerSprite.y < 33 ):
        newy = PlayerSprite.y + move_speed
        if not checkWall(PlayerSprite.x,newy,walls):
            PlayerSprite = thumby.Sprite(7, 7,Playerdown,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y = newy

    thumby.display.drawSprite(wall1Sprite)
    thumby.display.drawSprite(wall2Sprite)
    thumby.display.drawSprite(wall3Sprite)
    thumby.display.drawSprite(PlayerSprite)

    if immune:  # IMMUNE: solid bar shrinks as immunity runs out
        remaining = IMMUNE_DURATION - time.ticks_diff(now, immune_start)
        if remaining > 1000 or (remaining // 100) % 2 == 0:  # blink box in last second
            thumby.display.drawRectangle(int(PlayerSprite.x) - 1, int(PlayerSprite.y) - 1, 9, 9, 1)
        thumby.display.drawLine(0, 0, remaining * BAR_WIDTH // IMMUNE_DURATION, 0, 1)
    elif time.ticks_diff(now, cooldown_end) < 0:  # IMMUNITY (new): dotted bar fills while recharging
        waited = IMMUNE_COOLDOWN - time.ticks_diff(cooldown_end, now)
        for x in range(0, waited * BAR_WIDTH // IMMUNE_COOLDOWN, 2):
            thumby.display.setPixel(x, 0, 1)
    else:  # IMMUNITY: small square in the top-right = ready
        thumby.display.drawFilledRectangle(BAR_WIDTH - 2, 0, 2, 2, 1)

    thumby.display.update()


