# Kecker - Keyboard Auto-Clicker

![GitHub License](https://img.shields.io/github/license/Moderrek/kecker)
![GitHub all releases](https://img.shields.io/github/downloads/Moderrek/kecker/total)

Python-based terminal keyboard auto clicker with an interctive command system.

With support for special keys (such as `f7`, `space`, `enter`) and ANSI terminal colors.

## Quick start

```shell
git clone https://github.com/Moderrek/kecker.git
cd kecker/
python -m pip install pynput

python main.py
> click R
Set key to r
> toggle f8
Set toggle key to f8
> speed 10
Clicking now r: 10.0/s
>
Enabled
Disabled
bye
```
Enjoy usage :)

# How to run

 * Download and install [Python](https://www.python.org/downloads/).
 * Install the dependency:
   ```shell
   python -m pip install pynput
   ```
 * Run the script:
   ```shell
   python main.py
   ```

# Usage

Kecker runs interactively in the terminal:

1. Set the target key using `key <key>` or `click <key>` (for example `key a` or `key f7`)
2. Set the clicking rate in taps per second using `speed <per sec>` (for example `speed 10` or `speed 2.5`)
3. Start and stop clicking via `start` / `stop`, or bind a toggle key with `toggle <key>` (for example `toggle f8`) and clear it with `toggle none`.
4. Exit using `exit` or `CTRL+C`.

# Commands

| Command             | Description                                             |
|---------------------|---------------------------------------------------------|
| `help`              | Prints available commands                               |
| `start`             | Starts clicking                                         |
| `stop`              | Stops clicking                                          |
| `exit`              | Stops the program                                       |
| `speed <per sec>`   | Gets or sets clicking speed (taps per second)           |
| `key <key>`         | Gets or sets the clicking key (e.g. `a`, `space`, `f7`) |
| `click <key>`       | Alias for `key <key>`                                   |
| `toggle <key|none>` | Gets, sets, or clears the toggle key                    |
| `config`            | Prints the current configuration                        |
| `info`              | Prints program and author info                          |
