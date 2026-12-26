import sys
import math
import os
import ctypes
import random
from enum import Enum
from PyQt6.QtWidgets import QApplication, QLabel, QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QMovie, QCursor, QTransform
from threading import Timer
from datetime import datetime

class State(Enum):
    IDLE_STILL = 0
    IDLE_TIRED = 1
    IDLE_WALK = 2
    FALL_ASLEEP = 3
    SLEEPING = 4
    SLEEPING_PICKED_UP = 5
    RISE = 7
    PHONE_WALK = 8
    PHONE_RUN = 9
    TIRED_WALK = 10
    PICKED_UP = 11
    REACTING = 12
    TIRED_REACTING = 13
    TALK = 14

class Companion(QWidget):

    
    def resource_path(relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")

        return os.path.join(base_path, relative_path)

    path:str = resource_path("Animations/")
    idle:str = path + "idle.gif"
    idleTired:str = path + "tired.gif"
    idleHappy:str = path + "happyIdle.gif"
    pickup:str = path + "pickup.gif"
    walk:str = path + "walk.gif"
    run:str = path + "run.gif"
    tiredWalk:str = path + "tiredWalk.gif"
    happyWalk:str = path + "happyWalk.gif"
    fall:str = path + "fall.gif"
    sleep:str = path + "sleep.gif"
    sleepPickup:str = path + "sleepPickup.gif"
    tiredPickup:str = path + "tiredPickup.gif"
    happyPickup:str = path + "happyPickup.gif"
    rise:str = path + "rise.gif"
    talk:str = path + "talk.gif"
    state:int = State.IDLE_STILL
    idleSpotX:int = 0
    idleSpotY:int = 0
    idleWaitTime:int = 0
    idleSpotReached: bool = True
    phoneActive:bool = False
    sleepCount:int = 0
    delta:float = 0.01
    speed:float = 3.0
    run_multiplier:float = 2
    flipped:bool = False
    dropState = State.IDLE_STILL
    runTimer:QTimer = QTimer()
    tired:bool = False
    happy:bool = True
    mouseLeftDown:bool = False
    mouseRightDown:bool = False

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Animation label
        self.label = QLabel(self)
        self.label.setScaledContents(True)

        self.setSprite(self.idleHappy)
        
        # FORWARD mouse events from label → window
        self.label.mousePressEvent = self.mousePressEvent
        self.label.mouseMoveEvent = self.mouseMoveEvent
        self.label.mouseReleaseEvent = self.mouseReleaseEvent
        self.label.keyPressEvent = self.keyPressEvent

        self.n = 0
        self.drag_pos = None

        self.timer = QTimer()
        self.timer.timeout.connect(self.process)
        self.timer.start((int)(self.delta * 1000))

        self.runTimer.setSingleShot(True)
        self.runTimer.timeout.connect(lambda: (self.switchState(State.PHONE_RUN, False)))

        seed = random.random()
        time = datetime.now().time().hour

        if time >= 20 or time <= 6:
            if seed < 0.1:
                self.resetIdleTimer()
            elif seed < 0.3:
                self.tired = True
                self.state = State.IDLE_TIRED
                self.setSprite(self.idleTired)
                self.resetIdleTimer()
            else:
                self.tired = True
                self.state = State.SLEEPING
                self.setSprite(self.sleep)
                self.sleepCount = 5
        elif time <= 9:
            if seed < 0.1:
                self.resetIdleTimer()
            elif seed < 0.3:
                self.tired = True
                self.state = State.SLEEPING
                self.setSprite(self.sleep)
                self.sleepCount = 5
            else:
                self.tired = True
                self.state = State.IDLE_TIRED
                self.setSprite(self.idleTired)
                self.resetIdleTimer()
        else:
            if seed < 0.1:
                self.tired = True
                self.state = State.IDLE_TIRED
                self.setSprite(self.idleTired)
                self.resetIdleTimer()
            elif seed < 0.3:
                self.tired = True
                self.state = State.SLEEPING
                self.setSprite(self.sleep)
                self.sleepCount = 5
            else:
                self.resetIdleTimer()

        self.dropState = self.state

    def keyPressEvent(self, event):
        if event.text() == "`":
            quit()
        if event.text() == "1":
            self.toggleZLayer()

    def toggleZLayer(self):
        is_on_top = bool(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)

        self.destroy()

        if is_on_top:
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)
            self.setWindowFlag(Qt.WindowType.WindowStaysOnBottomHint, True)
            self.show()
            self.lower()
        else:
            self.setWindowFlag(Qt.WindowType.WindowStaysOnBottomHint, False)
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
            self.show()
            self.raise_()

    def mousePressEvent(self, event):
        if self.mouseLeftDown or self.mouseRightDown or self.state == State.FALL_ASLEEP or self.state == State.RISE:
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self.mouseLeftDown = True
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            if self.state != State.SLEEPING:
                self.switchState(State.PICKED_UP, False)
            else:
                self.sleepCount -= 1
                self.switchState(State.SLEEPING_PICKED_UP, False)
        
        if event.button() == Qt.MouseButton.RightButton and not self.phoneActive and self.state != State.SLEEPING:
            self.mouseRightDown = True
            self.phoneActive = True
            if self.tired:
                self.switchState(State.TIRED_WALK)
            else:
                self.switchState(State.PHONE_WALK)

            self.phone = Phone()
            self.phone.move(event.globalPosition().toPoint())
            self.phone.released = False
            self.phone.show()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        if self.state == State.FALL_ASLEEP or self.state == State.RISE:
            return

        if event.button() == Qt.MouseButton.LeftButton and self.mouseLeftDown:
            self.mouseLeftDown = False
            self.drag_pos = None
            self.switchState(self.dropState)
        
        if event.button() == Qt.MouseButton.RightButton and self.state != State.SLEEPING and self.mouseRightDown:
            self.mouseRightDown = False
            self.phone.mouseReleaseEvent(event)

    def setSprite(self, image:str):
        self.movie = QMovie(image)
        self.label.setMovie(self.movie)
        self.movie.start()

        # Resize window & label to GIF size
        size = self.movie.frameRect().size()
        self.resize(size)
        self.label.resize(size)
    
    def process(self): 
        xTransform = 1
        if(self.flipped):
            xTransform = -1
        pixmap = self.movie.currentPixmap()

        transformed = pixmap.transformed(QTransform().scale(xTransform, 1))

        self.label.setPixmap(transformed)
        if(self.state == State.PHONE_WALK or self.state == State.PHONE_RUN or self.state == State.TIRED_WALK):
            xDist = self.phone.x() - self.x()
            yDist = self.phone.y() - self.y()

            #Flips Sprite if phone is on right
            self.flipped = xDist > 0

            distanceMagnitude = math.sqrt(xDist**2 + yDist**2)
            if(distanceMagnitude <= 5):
                if(self.phone.released):
                    if not self.tired:
                        self.switchState(State.IDLE_STILL)
                    else:
                        self.switchState(State.IDLE_TIRED)
                    self.phoneActive = False
                    self.phone.hide()
            elif(self.state == State.PHONE_WALK or self.state == State.PHONE_RUN or self.state == State.TIRED_WALK):
                runModifier = self.run_multiplier if self.state == State.PHONE_RUN else 1
                xVel = self.speed * runModifier * xDist / distanceMagnitude
                yVel = self.speed * runModifier * yDist / distanceMagnitude
                self.move((int)(self.x() + xVel), (int)(self.y() + yVel))
        elif(self.state == State.IDLE_STILL or self.state == State.IDLE_TIRED or self.state == State.TALK):
            if self.phoneActive:
                if self.state == State.IDLE_TIRED:
                    self.switchState(State.TIRED_WALK)
                    print("gottem")
                else:
                    self.switchState(State.PHONE_WALK)
            
            if(self.idleWaitTime <= 0):
                new_state = self.chooseTimeBasedIdle()
                match(new_state):
                    case State.IDLE_STILL:
                        self.tired = False
                        if self.state == State.IDLE_STILL or self.state == State.IDLE_WALK or self.state == State.TALK or random.random() < 0.3:
                            if self.happy and self.state != State.TALK and random.random() < 0.9:
                                self.switchState(State.TALK)
                            else:
                                self.setNewIdleSpot()
                                self.switchState(State.IDLE_WALK)
                        else:
                            self.switchState(State.IDLE_STILL)
                    case State.IDLE_TIRED:
                        self.tired = True
                        if self.state != State.IDLE_TIRED:
                            self.switchState(State.IDLE_TIRED)
                    case State.SLEEPING:
                        self.tried = True
                        if self.state == State.SLEEPING:
                            self.resetIdleTimer()
                        else:
                            self.switchState(State.FALL_ASLEEP)
                            self.sleepCount = 5
            else:
                self.idleWaitTime -= self.delta
        elif(self.state == State.IDLE_WALK):
            xDist = self.idleSpotX - self.x()
            yDist = self.idleSpotY - self.y()

            #Flips Sprite if spot is on right
            self.flipped = xDist > 0

            distanceMagnitude = math.sqrt(xDist**2 + yDist**2)
            if(distanceMagnitude <= 5):
                self.switchState(State.IDLE_STILL)
            else:
                xVel = self.speed / 1.5 * xDist / distanceMagnitude
                yVel = self.speed / 1.5 * yDist / distanceMagnitude
                self.move((int)(self.x() + xVel), (int)(self.y() + yVel))

    def resetIdleTimer(self):
        cumFreq = random.random()

        #Inverse of an exponential distribution function with mean 30
        self.idleWaitTime = 5 - 25 * math.log(cumFreq)
        if self.state == State.SLEEPING:
            self.idleWaitTime *= 60
        elif self.state == State.TALK:
            self.idleWaitTime /= 5
        #print("New wait time: ", self.idleWaitTime) 


    def chooseTimeBasedIdle(self):
        seed = random.random()
        time = datetime.now().time().hour

        self.tryHappinessChange()

        if time >= 20 or time <= 6:
            if seed < 0.7:
                return State.IDLE_STILL if not self.tired else State.IDLE_TIRED
            elif seed < 0.9:
                return State.IDLE_TIRED if not self.tired else State.IDLE_STILL
            else:
                return State.SLEEPING
        elif time <= 9:
            if seed < 0.7:
                return State.IDLE_STILL if not self.tired else State.IDLE_TIRED
            elif seed < 0.95:
                return State.IDLE_TIRED if not self.tired else State.IDLE_STILL
            else:
                return State.SLEEPING
        else:
            if seed < 0.975:
                return State.IDLE_STILL
            elif seed < 0.99:
                return State.IDLE_TIRED
            else:
                return State.IDLE_SLEEPING

    def tryHappinessChange(self):
        seed = random.random()
        if seed < 0.2:
            self.happy = not self.happy



    def setNewIdleSpot(self):
        screenSize = QApplication.primaryScreen().size()
        self.idleSpotX = random.random() * (screenSize.width() - 142)
        self.idleSpotY = random.random() * (screenSize.height() - 142)

        #print("New spot: (", self.idleSpotX, ", ", self.idleSpotY, ")")

    def switchState(self, state:int, react:bool = True):
        if self.runTimer.isActive():
            self.runTimer.stop()

        if react:
            if self.state == State.SLEEPING_PICKED_UP:
                if self.sleepCount > 0:
                    self.switchState(State.SLEEPING, react=False)
                else:
                    self.switchState(State.RISE, react=False)
                return
            self.reactTimer = QTimer()
            self.reactTimer.singleShot(500, lambda: (self.switchState(state, react=False)))
            self.state = State.REACTING if not self.tired else State.TIRED_REACTING
        else:
            if self.state == State.PICKED_UP or self.state != State.RISE and state != State.PICKED_UP and state != State.SLEEPING_PICKED_UP and state != State.SLEEPING and state != State.RISE and self.state != State.REACTING and self.state != State.TIRED_REACTING and state != State.PHONE_RUN:
                return
            self.reactTimer = None
            self.state = state

        
        #print("Switched state to", self.state)
        
        
        match(self.state):
            case State.IDLE_STILL:
                self.dropState = self.state
                self.resetIdleTimer()
                self.setSprite(self.idle if not self.happy else self.idleHappy)
            case State.IDLE_TIRED:
                self.tired = True
                self.dropState = self.state
                self.resetIdleTimer()
                self.setSprite(self.idleTired)
            case State.IDLE_WALK:
                self.setSprite(self.walk if not self.happy else self.happyWalk)
            case State.TIRED_WALK:
                self.dropState = self.state
                self.setSprite(self.tiredWalk)
            case State.FALL_ASLEEP:
                self.setSprite(self.fall)
                self.reactTimer = QTimer()
                self.reactTimer.singleShot(1300, lambda: (self.switchState(State.SLEEPING, react=False)))
            case State.SLEEPING:
                self.tired = True
                self.dropState = self.state
                self.resetIdleTimer()
                self.setSprite(self.sleep)
            case State.SLEEPING_PICKED_UP:
                self.setSprite(self.sleepPickup)
            case State.RISE:
                self.setSprite(self.rise)
                self.reactTimer = QTimer()
                self.reactTimer.singleShot(2200, lambda: (self.switchState(State.IDLE_TIRED if self.tired else State.IDLE_STILL, react=False)))
            case State.PHONE_WALK:
                self.dropState = self.state
                self.setSprite(self.walk if not self.happy else self.happyWalk)
                self.runTimer.start(1500)
            case State.PHONE_RUN:
                self.setSprite(self.walk if not self.happy else self.happyWalk)
            case State.PICKED_UP:
                self.setSprite(self.tiredPickup if self.tired else (self.pickup if not self.happy else self.happyPickup))
            case State.REACTING:
                self.setSprite(self.idle if not self.happy else self.idleHappy)
            case State.TIRED_REACTING:
                self.setSprite(self.idleTired)
            case State.TALK:
                self.setSprite(self.talk)
                self.reactTimer = QTimer()
                self.resetIdleTimer()

        pixmap = self.movie.currentPixmap()
        transformed = pixmap.transformed(QTransform().scale(-1 if self.flipped else 1, 1))
        
        self.label.setPixmap(transformed)

class Phone(QWidget):

    def resource_path(relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)
    
    path:str = resource_path("Animations/")
    phone:str = path + "phone.png"
    xVel:float = 0.0
    yVel:float = 0.0
    delta:float = 0.01
    timer:Timer
    released:bool = True

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Animation label
        self.label = QLabel(self)
        self.label.setScaledContents(True)

        self.setSprite(self.phone)
        
        # FORWARD mouse events from label → window
        self.label.mousePressEvent = self.mousePressEvent
        self.label.mouseMoveEvent = self.mouseMoveEvent
        self.label.mouseReleaseEvent = self.mouseReleaseEvent

        self.drag_pos = None

        self.timer = QTimer()
        self.timer.timeout.connect(self.process)
        self.timer.start((int)(self.delta * 1000))
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.released = False

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.drag_pos = None
            self.released = True
    
    def setSprite(self, image:str):
        self.movie = QMovie(image)
        self.label.setMovie(self.movie)
        self.movie.start()

        # Resize window & label to GIF size
        size = self.movie.frameRect().size()
        self.resize(size)
        self.label.resize(size)
    
    def process(self):
        newX = (int)(self.xVel * self.delta) + self.x()
        newY = (int)(self.yVel * self.delta) + self.y()
        slowdown = 20
        screenSize = QApplication.primaryScreen().size()

        if(newX < 0 or newX > screenSize.width()):
            self.xVel *= -1
            newX = (int)(self.xVel * self.delta) + self.x()
        if(newY < 0 or newY > screenSize.height()):
            self.yVel *= -1
            newY = (int)(self.yVel * self.delta) + self.y()

        self.move(newX, newY)

        if(self.released):

            velocityMagnitude = math.sqrt(self.xVel**2 + self.yVel**2)
            if(velocityMagnitude > 0):
                xSlowdown = abs(slowdown * self.xVel / velocityMagnitude)
                if(self.xVel > xSlowdown):
                    self.xVel -= xSlowdown
                elif(self.xVel < -xSlowdown):
                    self.xVel += xSlowdown
                else:
                    self.xVel = 0

                ySlowdown = abs(slowdown * self.yVel / velocityMagnitude)
                if(self.yVel > ySlowdown):
                    self.yVel -= ySlowdown
                elif(self.yVel < -ySlowdown):
                    self.yVel += ySlowdown
                else:
                    self.yVel = 0

            else:
                self.xVel = 0
                self.yVel = 0
        else:
            self.xVel = (QCursor.pos().x() - self.x())/(self.delta * 5)
            self.yVel = (QCursor.pos().y() - self.y())/(self.delta * 5)

def make_window_topmost(hwnd):
    HWND_TOPMOST = -1
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_SHOWWINDOW = 0x0040

    ctypes.windll.user32.SetWindowPos(
        hwnd,
        HWND_TOPMOST,
        0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
    )

def set_tool_window(hwnd):
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080

    style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW)

app = QApplication(sys.argv)
companion = Companion()
companion.show()
hwnd = (int)(companion.winId())
make_window_topmost(hwnd)
set_tool_window(hwnd)
sys.exit(app.exec())