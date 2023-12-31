import os

# Tell SDL to not open a windowby setting the video driver to dummy
os.environ["SDL_VIDEODRIVER"] = "dummy"

# Silence pygame welcome message
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = ""

import pygame
from typing import Optional
from pygame import joystick
from pygame.time import Clock
from pygame.joystick import JoystickType
from controller import DolphinController, Button, Trigger, Stick


def main():
    pygame.init()
    clock = Clock()
    dc = DolphinController("~/Library/Application Support/Dolphin/Pipes/pipe")
    controller: Optional[JoystickType] = None

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.JOYDEVICEADDED:
                print("Controller connected")
                controller = joystick.Joystick(event.device_index)
            if event.type == pygame.JOYDEVICEREMOVED:
                print("Controller disconnected")
                controller = None
            if event.type == pygame.JOYBUTTONDOWN:
                print(f"{event.button} pressed")
                try:
                    button = Button(event.button)
                    dc.press_button(button)
                except ValueError:
                    pass
            if event.type == pygame.JOYBUTTONUP:
                print(f"{event.button} released")
                try:
                    button = Button(event.button)
                    dc.release_button(button)
                except ValueError:
                    pass
            if event.type == pygame.JOYAXISMOTION:
                if controller is None:
                    continue

                if event.axis in (0, 1):  # Left stick
                    print(event)
                    x = (controller.get_axis(0) + 1) / 2
                    y = (controller.get_axis(1) + 1) / 2
                    dc.set_stick(Stick.MAIN, x, y)
                elif event.axis in (2, 3):  # Right stick
                    x = (controller.get_axis(2) + 1) / 2
                    y = (controller.get_axis(3) + 1) / 2
                    dc.set_stick(Stick.C, x, y)
                if event.axis in (4, 5):  # Trigger
                    val = (controller.get_axis(event.axis) + 1) / 2
                    dc.set_trigger(Trigger(event.axis), val)
            if event.type == pygame.QUIT:
                running = False

        # Limits the loop to run at most 60 times per second
        clock.tick(60)


if __name__ == "__main__":
    # Hide traceback
    try:
        main()
    except KeyboardInterrupt:
        pass
