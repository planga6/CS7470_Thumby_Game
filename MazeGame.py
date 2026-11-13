import thumby

thumby.display.setFPS(60)

Playerup = bytearray([0,60,118,126,126,118,60,0])
Playerdown = bytearray([0,60,110,126,126,110,60,0])
Playerleft = bytearray([0,60,126,90,126,126,60,0])
Playerright = bytearray([0,60,126,126,90,126,60,0])

PlayerSprite = thumby.Sprite(7, 7,Playerup, key=0)

PlayerSprite.x = -1
PlayerSprite.y = 33

move_speed = 0.5 #speed of player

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
    thumby.display.update()
