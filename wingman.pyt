import sys
import math
import ctypes
from PyQt6.QtWidgets import QApplication, QLabel, QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QMovie, QCursor, QPixmap, QTransform
from threading import Timer
from ctypes import wintypes

class Companion(QWidget):

    path:str = "Animations/"
    idle:str = path + "wingman-idle-anim.gif"
    pickup:str = path + "pickup.gif"
    walk:str = path + "walk.gif"
    run:str = path + "run.gif"
    getBall:bool = False
    ballActive:bool = False
    perFrame:float = 0.01
    speed:float = 3.0
    run_multiplier:float = 2.5
    running:bool = False
    grabbed:bool = False
    flipped:bool = False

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
        self.timer.start((int)(self.perFrame*1000))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.setSprite(self.pickup)
            self.grabbed = True
        
        if event.button() == Qt.MouseButton.RightButton and not self.getBall:
            self.ballActive = True

            self.ballTimer = QTimer()
            self.ballTimer.singleShot(500, self.goGetBall)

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
            self.setSprite(self.idle)
            self.grabbed = False
        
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
        if(self.ballActive and not self.grabbed):
            xDist = self.ball.x() - self.x()
            yDist = self.ball.y() - self.y()

            #Flips Sprite if ball is on right
            self.flipped = xDist > 0

            distanceMagnitude = math.sqrt(xDist**2 + yDist**2)
            if(distanceMagnitude <= 5):
                if(self.ball.released):
                    if(self.running):
                        self.speed /= self.run_multiplier
                        self.running = False
                    self.setSprite(self.idle)
                    self.getBall = False
                    self.ballActive = False
                    self.ball.hide()
            elif(self.getBall):
                xVel = self.speed * xDist / distanceMagnitude
                yVel = self.speed * yDist / distanceMagnitude
                self.move((int)(self.x() + xVel), (int)(self.y() + yVel))
    
    def goGetBall(self):
        self.getBall = True
        self.setSprite(self.walk)

        self.runTimer = QTimer()
        self.runTimer.singleShot(1500, self.startRun)
    
    def startRun(self):
        if(self.getBall and not self.running):
            self.running = True
            self.speed *= self.run_multiplier
            self.setSprite(self.run)

class Ball(QWidget):

    path:str = "SpriteFrames/Ball/"
    ball:str = path + "ball.png"
    xVel:float = 0.0
    yVel:float = 0.0
    perFrame:float = 0.01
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
        self.timer.start((int)(self.perFrame*1000))
    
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
        newX = (int)(self.xVel*self.perFrame) + self.x()
        newY = (int)(self.yVel*self.perFrame) + self.y()
        slowdown = 20
        screenSize = QApplication.primaryScreen().size()

        if(newX < 0 or newX > screenSize.width()):
            self.xVel *= -1
            newX = (int)(self.xVel*self.perFrame) + self.x()
        if(newY < 0 or newY > screenSize.height()):
            self.yVel *= -1
            newY = (int)(self.yVel*self.perFrame) + self.y()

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
            self.xVel = (QCursor.pos().x() - self.x())/(self.perFrame*5)
            self.yVel = (QCursor.pos().y() - self.y())/(self.perFrame*5)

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
