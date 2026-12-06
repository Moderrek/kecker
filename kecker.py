""" Kecker - v1.3.2 - MIT - https://github.com/Moderrek/kecker

Kecker - Keyboard Auto-Clicker
Python-based terminal keyboard auto clicker with an interactive command system.
With support for special keys (such as `f7`, `space`, `enter`), mouse buttons
(`lmb`, `rmb`, `mmb`) and ANSI terminal colors.

Author: Tymon Woźniak (https://github.com/Moderrek)

Example session:
    /click R
    Set key to r
    /toggle f8
    Set toggle key to f8
    /speed 10
    Clicking now r: 10.0/s
"""

import inspect
import threading
import time
import os
import sys


VERSION = "1.3.2"
MIN_PYTHON = (3, 9)


def _check_python_version() -> None:
    if sys.version_info < MIN_PYTHON:
        need = ".".join(map(str, MIN_PYTHON))
        have = ".".join(map(str, sys.version_info[:3]))
        sys.exit(f"Kecker requires Python {need} or newer (you have {have}).\n"
                 f"Download a newer version from https://www.python.org/downloads/")


def _import_pynput():
    try:
        from pynput import keyboard, mouse
        return keyboard, mouse
    except ImportError as e:
        if getattr(e, "name", None) and e.name is not None and e.name.split(".")[0] == "pynput":
            sys.exit("Kecker requires the \"pynput\" package, which is not installed.\n"
                    f"Install it with:\n    \"{sys.executable}\" -m pip install pynput")

        sys.exit(f"pynput is installed but failed to load: {e}")


_check_python_version()
_kb, _mouse = _import_pynput()
Key, Controller, Listener, KeyCode = _kb.Key, _kb.Controller, _kb.Listener, _kb.KeyCode
Button = _mouse.Button


MOUSE_BUTTONS: dict[str, object] = {}
for _names, _attr in (
    (("lmb", "mouse1", "mouse_left", "mouseleft"), "left"),
    (("rmb", "mouse2", "mouse_right", "mouseright"), "right"),
    (("mmb", "mouse3", "mouse_middle", "mousemiddle", "scroll", "wheel", "middle"), "middle"),
    (("mouse4", "x1"), "x1"),
    (("mouse5", "x2"), "x2"),
):
    _btn = getattr(Button, _attr, None)
    if _btn is not None:
        for _name in _names:
            MOUSE_BUTTONS[_name] = _btn


MOUSE_BUTTON_NAMES: dict[object, str] = {}
for _name, _btn in MOUSE_BUTTONS.items():
    MOUSE_BUTTON_NAMES.setdefault(_btn, _name)


def is_mouse_button(k) -> bool:
    return isinstance(k, Button)


def parse_key(raw: str):
    token = raw.strip().lower()
    if not token:
        return None
    if token in MOUSE_BUTTONS:
        return MOUSE_BUTTONS[token]
    if hasattr(Key, token):
        return getattr(Key, token)
    if len(token) == 1:
        return KeyCode.from_char(token)
    return None


def format_key(k) -> str:
    if k is None:
        return "none"
    if is_mouse_button(k):
        return MOUSE_BUTTON_NAMES.get(k, str(k))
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
    if isinstance(pressed, KeyCode) and isinstance(configured, KeyCode) and pressed.char and configured.char:
        return pressed.char.lower() == configured.char.lower()
    return False


def _accept_args(func) -> bool:
    try:
        return len(inspect.signature(func).parameters) > 0
    except (TypeError, ValueError):
        return True


class Cmd:
    def __init__(self, label, description, func, usage="", aliases=(), examples=()):
        self.label = label
        self.description = description
        self.func = func
        self.takes_args = _accept_args(func) if func is not None else False
        self.usage = usage or label
        self.aliases = tuple(aliases)
        self.examples = tuple(examples)

    def execute(self, args: list[str]) -> None:
        if self.func is None:
            print(paint("error: ", Color.RED), end="")
            print(f"command {self.label} is not implemented.")
            return

        try:
            if self.takes_args:
                self.func(args)
            else:
                if args:
                    print(paint(f"command {self.label} ignores arguments.", Color.DIM))
                self.func()
        except Exception as e:
            print(paint(f"error: {self.label}: ", Color.RED), end="")
            print(str(e))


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
aliases: dict[str, str] = {}
listener_instance = None
keyboard_controller = Controller()
mouse_controller = _mouse.Controller()


def _enable_windows_ansi() -> None:
    if os.name != "nt":
        return

    STD_OUTPUT_HANDLE = -11
    ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004

    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING)
    except Exception:
        return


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
    print(f"    Speed:      {paint(f'{tps}/s', Color.YELLOW)} (delay {delay:.4g}s)")
    print(f"    Clicking:   {paint(k_str, Color.GREEN)}")
    print(f"    Toggle key: {paint(t_str, Color.GREEN)}")


def on_press(pressed_key):
    global tapping

    with state_lock:
        if toggle_key is not None and keys_equal(pressed_key, toggle_key):
            tapping = not tapping
            status = paint("Enabled", Color.GREEN, Color.BOLD) if tapping else paint("Disabled", Color.RED, Color.BOLD)
            print(f"\n{status}")
            print(paint("/", Color.CYAN), end="", flush=True)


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
                if is_mouse_button(current_key):
                    mouse_controller.click(current_key)
                else:
                    keyboard_controller.tap(current_key)

        time.sleep(delay)


def listener_worker():
    global listener_instance

    with Listener(on_press=on_press) as listener:
        with state_lock:
            listener_instance = listener

        listener.join()


def resolve_cmd(name: str):
    name = name.lower()

    if name in cmds:
        return cmds[name]

    if name in aliases:
        return cmds[aliases[name]]

    return None


def all_cmd_names():
    for label in cmds:
        yield label, label
    for alias, label in aliases.items():
        yield alias, label


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a or not b:
        return len(a) or len(b)

    prev2: list[int] = []
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        curr = [i]
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            d = min(
                prev[j] + 1,          # deletion
                curr[j - 1] + 1,      # insertion
                prev[j - 1] + cost,   # substitution
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d = min(d, prev2[j - 2] + 1)  # transposition
            curr.append(d)
        prev2, prev = prev, curr
    return prev[-1]


def suggest_cmds(name: str, limit = 3) -> list[str]:
    name = name.lower()

    prefixed = sorted({label for cand, label in all_cmd_names() if cand.startswith(name)})
    if prefixed:
        return prefixed[:limit]

    max_dist = 1 if len(name) <= 3 else 2
    best: dict[str, int] = {}
    for candidate, label in all_cmd_names():
        dist = levenshtein(name, candidate)
        if dist <= max_dist and dist < best.get(label, max_dist + 1):
            best[label] = dist

    if not best:
        return []

    closest = min(best.values())
    return sorted(lbl for lbl, d in best.items() if d == closest)[:limit]


def print_unknown(label: str):
    print(paint(f"Command \"{label}\" does not exist.", Color.RED))

    hints = suggest_cmds(label)
    if hints:
        joined = ", ".join(paint(h, Color.YELLOW) for h in hints)
        print(f"Did you mean: {joined}?")
    else:
        print(f"Type {paint('help', Color.YELLOW)} to see all commands.")


def process_line(line: str):
    parts = line.split()
    if not parts:
        return

    label, args = parts[0], parts[1::]

    cmd = resolve_cmd(label)
    if cmd is None:
        print_unknown(label)
        return

    cmd.execute(args)


def register_cmd(cmd: Cmd) -> None:
    for name in (cmd.label, *cmd.aliases):
        if name in cmds or name in aliases:
            print(f"Command {name} is already registered!")
            return

    cmds[cmd.label] = cmd

    for alias in cmd.aliases:
        aliases[alias] = cmd.label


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
            print(f"Speed: {paint(format_key(tap_key), Color.GREEN)}: {paint(str(tap_per_sec), Color.YELLOW)}/s")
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
            print(f"Toggle key is {paint(format_key(toggle_key), Color.GREEN)}")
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

    if is_mouse_button(parsed):
        print(paint("The toggle key must be a keyboard key.", Color.RED))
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


def print_cmd_details(cmd: Cmd) -> None:
    print(f"{paint(cmd.label, Color.BOLD, Color.YELLOW)} - {cmd.description}")
    print(f"  {paint('Usage:', Color.CYAN)}   {cmd.usage}")
    if cmd.aliases:
        print(f"  {paint('Aliases:', Color.CYAN)} {', '.join(cmd.aliases)}")
    if cmd.examples:
        print(f"  {paint('Examples:', Color.CYAN)}")
        for example in cmd.examples:
            print(f"    /{example}")


def cmd_help(args: list[str]):
    if args:
        cmd = resolve_cmd(args[0])
        if cmd is None:
            print_unknown(args[0])
            return
        print_cmd_details(cmd)
        return

    width = max(len(cmd.usage) for cmd in cmds.values()) + 2
    print(paint("Commands:", Color.BOLD, Color.CYAN))
    for cmd in cmds.values():
        line = f"  {paint(f'{cmd.usage:<{width}}', Color.YELLOW)} {cmd.description}"
        if cmd.aliases:
            line += paint(f" (alias: {', '.join(cmd.aliases)})", Color.DIM)
        print(line)
    print()
    print(f"Type {paint('help <command>', Color.YELLOW)} for details and examples.")


def print_program_info():
    print(paint(f"Kecker v{VERSION}", Color.GREEN))
    print(paint("Created by Tymon Wozniak | https://github.com/Moderrek\n"))


def register_cmds() -> None:
    register_cmd(Cmd("help", "shows commands, or details of one command", cmd_help,
                     usage="help [command]", aliases=("?", "h"),
                     examples=("help", "help speed")))
    register_cmd(Cmd("start", "starts clicking", cmd_start, aliases=("on",)))
    register_cmd(Cmd("stop", "stops clicking", cmd_stop, aliases=("off",)))
    register_cmd(Cmd("speed",  "sets or shows click per second", cmd_speed,
                     usage="speed [per sec]",
                     examples=("speed", "speed 10", "speed 12.5")))
    register_cmd(Cmd("key", "sets or shows the key being clicked", cmd_key,
                     usage="key [key]", aliases=("click",),
                     examples=("key a", "key space", "click f7", "click mouseleft")))
    register_cmd(Cmd("toggle", "sets, shows or clears the on/off hotkey", cmd_toggle_key,
                     usage="toggle [key|none]", aliases=("hotkey",),
                     examples=("toggle f8", "toggle none")))
    register_cmd(Cmd("config", "shows the current config", print_config))
    register_cmd(Cmd("info", "shows program info", print_program_info, aliases=("version",)))
    register_cmd(Cmd("exit", "closes the program", cmd_exit, aliases=("q", "quit", "bye",)))


def main() -> None:
    _enable_windows_ansi()
    register_cmds()

    print_program_info()
    print_config()
    print()
    print("Press CTRL+C to stop or type \"exit\"\n")

    threads = [
        threading.Thread(target=tap_worker,      daemon=True),
        threading.Thread(target=listener_worker, daemon=True),
    ]

    for t in threads:
        t.start()

    print("Type \"help\" for commands.")

    while True:
        with state_lock:
            if not program_running:
                break

        try:
            line = input(paint("/", Color.CYAN))
        except (KeyboardInterrupt, EOFError):
            cmd_exit()
            break

        if line.strip():
            process_line(line)

    threads[0].join(timeout=1.0) # let tap_worker finish its tap.


if __name__ == "__main__":
    main()

"""
MIT License

Copyright (c) 2024 Tymon Woźniak

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
