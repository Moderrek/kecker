"""
Kecker - Keyboard Auto-Clicker
Python-based terminal keyboard auto clicker with an interctive command system.
With support for special keys (such as `f7`, `space`, `enter`) and ANSI terminal colors.

Author: Tymon Woźniak (https://github.com/Moderrek)

Example session:
    > click R
    Set key to r
    > toggle f8
    Set toggle key to f8
    > speed 10
    Clicking now r: 10.0/s
    >
    Enabled
    >
    Disabled
    > bye
"""

import os
import sys
import threading
import time

from pynput.keyboard import Key, Controller, Listener, KeyCode

def parse_key(raw: str):
    token = raw.strip().lower()
    if not token:
        return None
    if hasattr(Key, token):
        return getattr(Key, token)
    if len(token) == 1:
        return KeyCode.from_char(token)
    return None


def format_key(k) -> str:
    if k is None:
        return "none"
    if isinstance(k, Key):
        return k.name
    if isinstance(k, KeyCode) and k.char:
        return k.char
    return str(k)


def keys_equal(pressed, configured) -> bool:
    if pressed is None or configured is None:
        return False
    if pressed == configured:
        return True
    if isinstance(pressed, KeyCode) and isinstance(configured, KeyCode):
        if pressed.char and configured.char:
            return pressed.char.lower() == configured.char.lower()
    return False

class Cmd:
  def __init__(self, label, description, func):
    self.label = label
    self.description = description
    self.func = func

  def execute(self, args: list[str]) -> None:
        if self.func is None:
            raise NotImplementedError()

        try:
            self.func(args)
        except TypeError:
            try:
                self.func()
            except Exception as e:
                print(paint(f"error {self.label}: {e}", Color.RED))
        except Exception as e:
            print(paint(f"error {self.label}: {e}", Color.RED))


# Default Configuration
tap_per_sec = 5.0             # taps 5 times per sec
tap_key     = parse_key('a')  # tap key = a
toggle_key  = None            # DEFAULT NONE
tap_streak  = 1               # EXPERIMENTAL (like double-click)

# Program State
state_lock = threading.Lock()
program_running = True
tapping = False
cmds: dict[str, Cmd] = {}
listener_instance = None
keyboard_controller = Controller()

def _enable_windows_ansi() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11) # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
              kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        return


_enable_windows_ansi()
USE_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None

def c(x):
    return x if USE_COLOR else ""

class Color:
    RESET = c("\033[0m")
    BOLD = c("\033[1m")
    DIM = c("\033[2m")
    YELLOW = c("\033[33m")
    CYAN = c("\033[36m")
    GREEN = c("\033[32m")
    RED = c("\033[31m")


def paint(text: str, *styles: str) -> str:
    if not USE_COLOR or not styles:
        return text
    return "".join(styles) + text + Color.RESET


def print_config():
    with state_lock:
        tps = tap_per_sec
        delay = 1.0 / tps
        k_str = format_key(tap_key)
        t_str = format_key(toggle_key)

    print(paint("Config:", Color.BOLD, Color.CYAN))
    print(f"    Speed:      {paint(f"{tps}/s", Color.YELLOW)} (delay {delay:.4g}s)")
    print(f"    Clicking:   {paint(k_str, Color.GREEN)}")
    print(f"    Toggle key: {paint(t_str, Color.GREEN)}")


def on_press(pressed_key):
    global tapping

    with state_lock:
        if toggle_key is not None and keys_equal(pressed_key, toggle_key):
            tapping = not tapping
            status = paint("Enabled", Color.GREEN, Color.BOLD) if tapping else paint("Disabled", Color.RED, Color.BOLD)
            print(f"\n{status}")
            print(paint("> ", Color.CYAN), end="", flush=True)


def tap_worker():
    while True:
        with state_lock:
          if not program_running:
            return
          active = tapping
          current_key = tap_key
          streak = tap_streak
          delay = 1.0 / tap_per_sec

        if active and current_key is not None:
          for _ in range(streak):
            keyboard_controller.tap(current_key)
        time.sleep(delay)


def listener_worker():
    global listener_instance
    with Listener(on_press=on_press) as listener:
        with state_lock:
            listener_instance = listener
        listener.join()


def process_line(line: str):
    splited = line.split(' ')

    label = splited[0].lower()
    args = splited[1::]

    if label not in cmds:
        print(f"Command {label} does not exists!")
        return
    cmds[label].execute(args)


def register_cmd(command: Cmd) -> None:
    if command.label in cmds:
        print(f"Command {command.label} is already registered!")
        return
    cmds[command.label] = command


def cmd_exit():
    global program_running, tapping
    with state_lock:
        program_running = False
        tapping = False
        l = listener_instance
        if l is not None:
            l.stop()
    print(paint("bye", Color.CYAN))


def cmd_speed(args: list[str]):
    global tap_per_sec
    if not args:
        with state_lock:
            print(f"Current speed: {paint(format_key(tap_key), Color.GREEN)}: {paint(str(tap_per_sec), Color.YELLOW)}/s")
        return

    try:
        speed = float(args[0])
    except ValueError:
        print(paint("Speed must be a number (e.g. 5 or 12.5).", Color.YELLOW))
        return
    if speed <= 0:
        print(paint("Speed must be greater than 0.", Color.YELLOW))
        return

    with state_lock:
        tap_per_sec = speed

    print(f"Clicking now {paint(format_key(tap_key), Color.GREEN)}: {paint(str(speed), Color.YELLOW)}/s")


def cmd_key(args: list[str]):
    global tap_key
    if not args:
        with state_lock:
            print(f"Current tapping key is {paint(format_key(tap_key), Color.GREEN)}")
        return
    parsed = parse_key(args[0])
    if parsed is None:
        print(paint(f"Unsupported key: '{args[0]}' (try e.g. a, space, enter, f7).", Color.RED))
        return
    with state_lock:
        tap_key = parsed
    print(f"Set key to {paint(format_key(parsed), Color.GREEN)}")


def cmd_toggle_key(args: list[str]):
    global toggle_key
    if not args:
      with state_lock:
        print(f"Current toggle key is {paint(format_key(toggle_key), Color.GREEN)}")
      return
    if args[0].lower() in ("none", "off", "clear"):
      with state_lock:
        toggle_key = None
      print(f"Cleared toggle key ({paint('none', Color.DIM)})")
      return
    parsed = parse_key(args[0])
    if parsed is None:
      print(paint(f"Unsupported toggle key: '{args[0]}' (try e.g. f7, f8, space).", Color.RED))
      return
    with state_lock:
      toggle_key = parsed
    print(f"Set toggle key to {paint(format_key(parsed), Color.GREEN)}")


def cmd_start():
    global tapping
    with state_lock:
        tapping = True
        print(paint("Enabled", Color.GREEN, Color.BOLD))


def cmd_stop():
    global tapping
    with state_lock:
        tapping = False
    print(paint("Disabled", Color.RED, Color.BOLD))


def cmd_help():
    print(paint("Commands:", Color.BOLD, Color.CYAN))
    for cmd in cmds.values():
        print(f"  {paint(f'{cmd.label:<24}', Color.YELLOW)} {cmd.description}")


def print_program_info():
    print(paint("Kecker v1.1", Color.GREEN))
    print(paint("Created by Tymon Wozniak | https://github.com/Moderrek\n"))


def register_commands():
    register_cmd(Cmd("help",   "prints help",                                cmd_help))
    register_cmd(Cmd("start",  "starts clicking",                            cmd_start))
    register_cmd(Cmd("stop",   "stops clicking",                             cmd_stop))
    register_cmd(Cmd("exit",   "stops program",                              cmd_exit))
    register_cmd(Cmd("speed",  "sets/gets clicking speed | speed <per sec>", cmd_speed))
    register_cmd(Cmd("toggle", "sets/gets the toggle key",                   cmd_toggle_key))
    register_cmd(Cmd("key",    "sets/gets the clicking key",                 cmd_key))
    register_cmd(Cmd("click",  "sets/gets the clicking key",                 cmd_key))
    register_cmd(Cmd("config", "prints the config",                          print_config))
    register_cmd(Cmd("info",   "prints the program info",                    print_program_info))


if __name__ == "__main__":
    register_commands()

    print_program_info()
    print_config()
    print()
    print("Press CTRL+C to stop or type \"exit\"\n")

    threads = [
        threading.Thread(target=tap_worker),
        threading.Thread(target=listener_worker),
    ]

    for t in threads:
        t.start()

    print("Type \"help\" for commands.")

    while True:
        with state_lock:
            if not program_running:
                break

        try:
            line = input(paint("> ", Color.CYAN))
        except (KeyboardInterrupt, EOFError):
            cmd_exit()
            break

        if line:
            process_line(line)
