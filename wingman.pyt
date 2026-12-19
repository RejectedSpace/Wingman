import sys
import math
import ctypes
import random
from enum import Enum
from PyQt6.QtWidgets import QApplication, QLabel, QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QMovie, QCursor, QPixmap, QTransform
from threading import Timer
from ctypes import wintypes

class State(Enum):
    IDLE_STILL = 0
    IDLE_WALK = 1
    BALL_WALK = 2
    BALL_RUN = 3
    PICKED_UP = 4
    REACTING = 5

class Companion(QWidget):

    path:str = "Animations/"
    idle:str = path + "wingman-idle-anim.gif"
    pickup:str = path + "pickup.gif"
    walk:str = path + "walk.gif"
    run:str = path + "run.gif"
    state:int = State.IDLE_STILL
    idleSpotX:int = 0
    idleSpotY:int = 0
    idleWaitTime:int = 0
    idleSpotReached: bool = True
    ballActive:bool = False
    delta:float = 0.01
    speed:float = 3.0
    run_multiplier:float = 2
    flipped:bool = False
    dropState = State.IDLE_STILL
    runTimer:QTimer = QTimer()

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

        self.setSprite(self.idle)
        
        # FORWARD mouse events from label → window
        self.label.mousePressEvent = self.mousePressEvent
        self.label.mouseMoveEvent = self.mouseMoveEvent
        self.label.mouseReleaseEvent = self.mouseReleaseEvent

        self.n = 0
        self.drag_pos = None

        self.timer = QTimer()
        self.timer.timeout.connect(self.process)
        self.timer.start((int)(self.delta * 1000))

        self.runTimer.setSingleShot(True)
        self.runTimer.timeout.connect(lambda: (self.switchState(State.BALL_RUN, False)))

        self.resetIdleTimer()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.switchState(State.PICKED_UP, False)
        
        if event.button() == Qt.MouseButton.RightButton and not self.ballActive:
            self.ballActive = True
            self.switchState(State.BALL_WALK)

            self.ball = Ball()
            self.ball.move(event.globalPosition().toPoint())
            self.ball.released = False
            self.ball.show()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = None
            self.switchState(self.dropState)
        
        if event.button() == Qt.MouseButton.RightButton:
            self.ball.mouseReleaseEvent(event)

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
        if(self.state == State.BALL_WALK or self.state == State.BALL_RUN):
            xDist = self.ball.x() - self.x()
            yDist = self.ball.y() - self.y()

            #Flips Sprite if ball is on right
            self.flipped = xDist > 0

            distanceMagnitude = math.sqrt(xDist**2 + yDist**2)
            if(distanceMagnitude <= 5):
                if(self.ball.released):
                    self.switchState(State.IDLE_STILL)
                    self.ballActive = False
                    self.ball.hide()
            elif(self.state == State.BALL_WALK or self.state == State.BALL_RUN):
                runModifier = self.run_multiplier if self.state == State.BALL_RUN else 1
                xVel = self.speed * runModifier * xDist / distanceMagnitude
                yVel = self.speed * runModifier * yDist / distanceMagnitude
                self.move((int)(self.x() + xVel), (int)(self.y() + yVel))
        elif(self.state == State.IDLE_STILL):
            if(self.idleWaitTime <= 0):
                self.setNewIdleSpot()
                self.switchState(State.IDLE_WALK)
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
        print("New wait time: ", self.idleWaitTime)

    def setNewIdleSpot(self):
        screenSize = QApplication.primaryScreen().size()
        self.idleSpotX = random.random() * (screenSize.width() - 142)
        self.idleSpotY = random.random() * (screenSize.height() - 142)

        #print("New spot: (", self.idleSpotX, ", ", self.idleSpotY, ")")

    def switchState(self, state:int, react:bool = True):
        if self.runTimer.isActive():
            self.runTimer.stop()

        if react:
            self.reactTimer = QTimer()
            self.reactTimer.singleShot(500, lambda: (self.switchState(state, react=False)))
            self.state = State.REACTING
        else:
            if self.state == State.PICKED_UP or state != State.PICKED_UP and self.state != State.REACTING and state != State.BALL_RUN:
                return
            self.reactTimer = None
            self.state = state

        print("Switched state to", self.state)
        
        
        match(self.state):
            case State.IDLE_STILL:
                self.dropState = self.state
                self.resetIdleTimer()
                self.setSprite(self.idle)
            case State.IDLE_WALK:
                self.setSprite(self.walk)
            case State.BALL_WALK:
                self.dropState = self.state
                self.setSprite(self.walk)
                self.runTimer.start(1500)
            case State.BALL_RUN:
                self.setSprite(self.run)
            case State.PICKED_UP:
                self.setSprite(self.pickup)
            case State.REACTING:
                self.setSprite(self.idle)

        pixmap = self.movie.currentPixmap()
        transformed = pixmap.transformed(QTransform().scale(-1 if self.flipped else 1, 1))
        
        self.label.setPixmap(transformed)

class Ball(QWidget):


    path:str = "SpriteFrames/Ball/"
    ball:str = path + "ball.png"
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

        self.setSprite(self.ball)
        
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
