import thumby


thumby.display.setFPS(60)

Playerup = bytearray([0,60,118,126,126,118,60,0])
Playerdown = bytearray([0,60,110,126,126,110,60,0])
Playerleft = bytearray([0,60,126,90,126,126,60,0])
Playerright = bytearray([0,60,126,126,90,126,60,0])

PlayerSprite = thumby.Sprite(7, 7,Playerup, key=0)

PlayerSprite.x = -1
PlayerSprite.y = 33


def checkWall(x,y):
    print(x,y)
    
    if x in list(range(23,32)) and y in list(range(13,34)):
        return True
        
    
# Main loop
while(1):
    thumby.display.fill(0) # Fill canvas to black
    thumby.display.drawFilledRectangle(30, 20, 2, 20, 1)
        
    if checkWall(PlayerSprite.x,PlayerSprite.y):
        if (thumby.buttonU.pressed() == True and PlayerSprite.y > -1):
            PlayerSprite = thumby.Sprite(7, 7,Playerup,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y -= 1
        if (thumby.buttonD.pressed() == True and PlayerSprite.y < 33 ): 
            PlayerSprite = thumby.Sprite(7, 7,Playerdown,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y += 1
    else:
        
        if (thumby.buttonL.pressed() == True and PlayerSprite.x > -1 ): #Dpad movement
            PlayerSprite = thumby.Sprite(7, 7,Playerleft,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.x -= 1
        if (thumby.buttonR.pressed() == True and PlayerSprite.x < 65): 
            PlayerSprite = thumby.Sprite(7, 7,Playerright,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.x += 1
        if (thumby.buttonU.pressed() == True and PlayerSprite.y > -1):
            PlayerSprite = thumby.Sprite(7, 7,Playerup,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y -= 1
        if (thumby.buttonD.pressed() == True and PlayerSprite.y < 33 ): 
            PlayerSprite = thumby.Sprite(7, 7,Playerdown,PlayerSprite.x,PlayerSprite.y, key=0)
            PlayerSprite.y += 1

    
    thumby.display.drawSprite(PlayerSprite)
    thumby.display.update()