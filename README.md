<div align="center">

# Kecker

**Ke**yboard Auto-Cli**cker**

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![GitHub License](https://img.shields.io/github/license/Moderrek/kecker)
![Compile](https://github.com/Moderrek/kecker/actions/workflows/compile.yml/badge.svg)
![GitHub all releases](https://img.shields.io/github/downloads/Moderrek/kecker/total)


</div>

Python-based terminal keyboard auto clicker with an interactive command system.

With support for special keys (such as `f7`, `space`, `enter`), mouse buttons (`lmb`, `rmb`, `mmb`) and ANSI terminal colors.

## Quick Start

```shell
git clone https://github.com/Moderrek/kecker.git
cd kecker/
python -m pip install pynput
python kecker.py
```

Then, inside **Kecker**:

```shell
/click R
Set key to r
/toggle f8
Set toggle key to f8
/speed 10
Clicking now r: 10.0/s
```

Press `F8` to start or stop clicking.

## Requirements

- [Python](https://www.python.org/downloads/) 3.9 or newer
- Python Package: [`pynput`](https://pypi.org/project/pynput/)

Kecker tries to check both on startup. If your Python is too old or `pynput` is missing,
it tells you what to do.
When `pynput` is missing, it also print the exact install command for the Python yo used.

## How to run

1.  Download and install [Python](https://www.python.org/downloads/) (3.9+).
2.  Install the dependency:
    ```shell
    python -m pip install pynput
    ```
3.  Run the script:
    ```shell
    python kecker.py
    ```

## Usage

Kecker runs interactively in the terminal:

1. Set the target key using `key <key>` or `click <key>` (for example `key a` or `key f7`)
2. Set the clicking rate in taps per second using `speed <per sec>` (for example `speed 10` or `speed 2.5`)
3. Start and stop clicking via `start` / `stop`, or bind a toggle key with `toggle <key>` (for example `toggle f8`) and clear it with `toggle none`.
4. Exit using `exit` or `CTRL+C`.

Type `help` to list all commands, or `help <command>` to see the details and examples for a certain command.

If you mistype a command, Kecker suggests the closest one:

```
/sped 10
Command "sped" does not exist.
Did you mean: speed?
```

## Commands

| Command              | Aliases            | Description                                             |
| -------------------- | ------------------ | ------------------------------------------------------- |
| `help [command]`     | `?`, `h`           | Lists commands, or shows details of one command         |
| `start`              | `on`               | Starts auto clicking                                    |
| `stop`               | `off`              | Stops auto clicking                                     |
| `speed [per sec]`    |                    | Shows or sets clicking speed (taps per second)          |
| `key [key]`          | `click [key]`      | Shows or sets the key being clicked (e.g. `a`, `space`) |
| `toggle [key\|none]` | `hotkey`           | Shows, sets or clears the toggle key                    |
| `config`             |                    | Prints the current configuration                        |
| `info`               | `version`          | Prints the program and author info                      |
| `exit`               | `q`, `quit`, `bye` | Closes the program                                      |

Arguments in `[brackets]` are optional. Without an argument,
the command shows the current value.
