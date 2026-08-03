"""
ANPY Engine — движок визуальных новелл

Пример синтаксиса .apy:

define a = Character("Алиса", color="#ff5577")

label start:
a "Привет, как дела?"
a: "Привет, как дела?"

"Текст рассказчика"

# Поменять цвет имени персонажа:
color a "#00ff00"
namecolor a "#00ff00"

# Или поменять цвет прямо в строке диалога:
a "Привет" color="#ff0000"

menu:
choice "Пойти налево":
jump left_path

choice "Пойти направо":
jump right_path
"""

import os
import re


def parse_color(color):
    """
    Конвертирует цвет в (r, g, b, a).

    Поддерживает:
    - (255, 0, 0)
    - (255, 0, 0, 255)
    - "#ff0000"
    - "ff0000"
    - "#f00"
    - "#ff0000ff"
    """
    if isinstance(color, (tuple, list)):
        if len(color) == 3:
            return (int(color[0]), int(color[1]), int(color[2]), 255)

        if len(color) == 4:
            return (int(color[0]), int(color[1]), int(color[2]), int(color[3]))

    try:
        color = str(color).strip()
        color = color.strip('"').strip("'").lstrip("#")

        if len(color) == 8:
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)
            a = int(color[6:8], 16)
            return (r, g, b, a)

        if len(color) == 6:
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)
            return (r, g, b, 255)

        if len(color) == 3:
            r = int(color[0] * 2, 16)
            g = int(color[1] * 2, 16)
            b = int(color[2] * 2, 16)
            return (r, g, b, 255)

    except Exception:
        pass

    return (255, 255, 255, 255)


class Character:
    """Персонаж визуальной новеллы"""

    def __init__(self, name, color="#ffffff", images=None):
        self.name = str(name).strip()
        self.color = self._parse_color(color)
        self.images = images or {}
        self.current_emotion = None

    def _parse_color(self, color):
        return parse_color(color)

    def __repr__(self):
        return f"Character('{self.name}')"


class Scene:
    """Фон сцены"""

    def __init__(self, name, image_path=None):
        self.name = str(name).strip()

        safe_name = self.name.replace(" ", "_")

        self.image_path = image_path or os.path.join(
            "images",
            f"{safe_name}.png"
        )

    def __repr__(self):
        return f"Scene('{self.name}')"


class APYParser:
    """Парсер скриптов .apy"""

    RE_DEFINE = re.compile(
        r'^define\s+(\w+)\s*=\s*Character\s*\((.*)\)',
        re.IGNORECASE
    )

    RE_COLOR = re.compile(
        r'^(?:color|namecolor)\s+(\w+)\s*=?\s*["\']?([^"\']+)["\']?\s*$',
        re.IGNORECASE
    )

    RE_SCENE = re.compile(
        r'^scene\s+(.+?)\s*$',
        re.IGNORECASE
    )

    RE_SHOW = re.compile(
        r'^show\s+(\w+)(?:\s+(\w+))?\s*$',
        re.IGNORECASE
    )

    RE_HIDE = re.compile(
        r'^hide\s+(\w+)\s*$',
        re.IGNORECASE
    )

    RE_LABEL = re.compile(
        r'^label\s+(\w+)\s*:\s*$',
        re.IGNORECASE
    )

    RE_JUMP = re.compile(
        r'^jump\s+(\w+)\s*$',
        re.IGNORECASE
    )

    RE_MENU = re.compile(
        r'^menu\s*:\s*$',
        re.IGNORECASE
    )

    RE_CHOICE = re.compile(
        r'^choice\s+"([^"]*)"\s*:\s*$',
        re.IGNORECASE
    )

    RE_DIALOGUE = re.compile(
        r'^(\w+)\s*:?\s*"([^"]*)"(?:\s+color\s*=\s*["\']?([^"\']+)["\']?)?\s*$',
        re.IGNORECASE
    )

    RE_NARRATOR = re.compile(
        r'^"([^"]*)"\s*$'
    )

    RE_VAR_ASSIGN = re.compile(
        r'^(\w+)\s*=\s*(.+)$'
    )

    def __init__(self, engine):
        self.engine = engine

    def parse_line(self, line):
        """Парсит одну строку и возвращает команду"""
        line = line.strip()

        if not line or line.startswith("#"):
            return None

        # define a = Character("Алиса", color="#ff5577")
        m = self.RE_DEFINE.match(line)
        if m:
            var_name = m.group(1)
            args_str = m.group(2)
            return ("define", var_name, args_str)

        # color a "#ff0000"
        # namecolor a "#ff0000"
        m = self.RE_COLOR.match(line)
        if m:
            return ("color", m.group(1), m.group(2).strip())

        # scene bg room
        m = self.RE_SCENE.match(line)
        if m:
            return ("scene", m.group(1))

        # show a happy
        m = self.RE_SHOW.match(line)
        if m:
            return ("show", m.group(1), m.group(2))

        # hide a
        m = self.RE_HIDE.match(line)
        if m:
            return ("hide", m.group(1))

        # label start:
        m = self.RE_LABEL.match(line)
        if m:
            return ("label", m.group(1))

        # jump start
        m = self.RE_JUMP.match(line)
        if m:
            return ("jump", m.group(1))

        # menu:
        if self.RE_MENU.match(line):
            return ("menu",)

        # choice "Вариант 1":
        m = self.RE_CHOICE.match(line)
        if m:
            return ("choice", m.group(1))

        # a "Привет!"
        # a: "Привет!"
        # a "Привет!" color="#ff0000"
        m = self.RE_DIALOGUE.match(line)
        if m:
            return ("dialogue", m.group(1), m.group(2), m.group(3))

        # "Текст рассказчика"
        m = self.RE_NARRATOR.match(line)
        if m:
            return ("narrator", m.group(1))

        # x = 5
        m = self.RE_VAR_ASSIGN.match(line)
        if m:
            return ("assign", m.group(1), m.group(2))

        print(f"[Парсер] Неизвестная команда: {line}")
        return ("unknown", line)


class VNEngine:
    """Главный движок визуальной новеллы"""

    def __init__(self, project_path):
        self.project_path = project_path

        self.characters = {}
        self.scenes = {}
        self.variables = {}
        self.labels = {}

        self.current_scene = None
        self.visible_characters = {}

        self.current_speaker = None
        self.current_text = ""

        self.history = []

        self.lines = []
        self.current_line = 0

        self.running = False
        self.waiting_for_input = False
        self.waiting_for_choice = False

        self.menu_choices = []

        self.parser = APYParser(self)

        # Коллбэки для UI
        self.on_scene_change = None
        self.on_character_show = None
        self.on_character_hide = None
        self.on_dialogue = None
        self.on_menu = None
        self.on_finish = None

    def load_script(self, script_name="script.apy"):
        """Загружает .apy скрипт из папки проекта"""
        path = os.path.join(self.project_path, script_name)

        if not os.path.exists(path):
            print(f"[Движок] Скрипт не найден: {path}")
            return False

        with open(path, "r", encoding="utf-8") as f:
            self.lines = [line.rstrip("\n") for line in f.readlines()]

        self.labels = {}
        self.characters = {}

        # Первый проход: собираем метки
        for i, line in enumerate(self.lines):
            stripped = line.strip()
            m = APYParser.RE_LABEL.match(stripped)
            if m:
                self.labels[m.group(1)] = i

        # Второй проход: заранее применяем все define,
        # даже если они стоят до label start
        for line in self.lines:
            stripped = line.strip()
            m = APYParser.RE_DEFINE.match(stripped)
            if m:
                self._exec_define(m.group(1), m.group(2))

        # Третий проход: заранее применяем color/namecolor,
        # если они стоят до label start
        start_index = self.labels.get("start", 0)

        for line in self.lines[:start_index]:
            stripped = line.strip()
            m = APYParser.RE_COLOR.match(stripped)
            if m:
                self._exec_color(m.group(1), m.group(2).strip())

        print(
            f"[Движок] Загружен скрипт: {len(self.lines)} строк, "
            f"{len(self.labels)} меток"
        )

        return True

    def start(self):
        """Запуск скрипта с начала или с метки start"""
        self.running = True
        self.waiting_for_choice = False
        self.menu_choices = []

        if "start" in self.labels:
            self.current_line = self.labels["start"]
        else:
            self.current_line = 0

        self.step()

    def step(self):
        """Выполняет следующую команду"""
        if not self.running:
            return

        while self.current_line < len(self.lines):
            line = self.lines[self.current_line]
            cmd = self.parser.parse_line(line)

            if cmd is None:
                self.current_line += 1
                continue

            action = cmd[0]

            if action == "define":
                self._exec_define(cmd[1], cmd[2])
                self.current_line += 1

            elif action == "color":
                self._exec_color(cmd[1], cmd[2])
                self.current_line += 1

            elif action == "scene":
                self._exec_scene(cmd[1])
                self.current_line += 1

            elif action == "show":
                emotion = cmd[2] if len(cmd) > 2 else None
                self._exec_show(cmd[1], emotion)
                self.current_line += 1

            elif action == "hide":
                self._exec_hide(cmd[1])
                self.current_line += 1

            elif action == "label":
                self.current_line += 1

            elif action == "jump":
                self._exec_jump(cmd[1])

            elif action == "dialogue":
                dialogue_color = cmd[3] if len(cmd) > 3 else None
                self._exec_dialogue(cmd[1], cmd[2], dialogue_color)
                self.current_line += 1
                return

            elif action == "narrator":
                self._exec_narrator(cmd[1])
                self.current_line += 1
                return

            elif action == "menu":
                self._exec_menu_start()
                return

            elif action == "choice":
                self._exec_choice(cmd[1])
                self.current_line += 1

            elif action == "assign":
                self._exec_assign(cmd[1], cmd[2])
                self.current_line += 1

            else:
                self.current_line += 1

        self.running = False

        if self.on_finish:
            self.on_finish()

    def advance(self):
        """Пользователь нажал 'дальше'"""
        if self.waiting_for_choice:
            return

        self.step()

    def choose(self, index):
        """Пользователь выбрал вариант в меню"""
        if not self.waiting_for_choice:
            return

        if 0 <= index < len(self.menu_choices):
            target = self.menu_choices[index][1]

            self.menu_choices = []
            self.waiting_for_choice = False

            if target in self.labels:
                self.current_line = self.labels[target]

            self.step()

    def _exec_define(self, var_name, args_str):
        """define a = Character(...)"""
        try:
            name_match = re.search(r'"([^"]*)"', args_str)

            if not name_match:
                name_match = re.search(r"'([^']*)'", args_str)

            name = name_match.group(1).strip() if name_match else var_name

            color_match = re.search(
                r'color\s*=\s*["\']([^"\']+)["\']',
                args_str,
                re.IGNORECASE
            )

            if not color_match:
                color_match = re.search(
                    r'color\s*=\s*([^\s,]+)',
                    args_str,
                    re.IGNORECASE
                )

            color = color_match.group(1).strip() if color_match else "#ffffff"

            char = Character(name, color)
            self.characters[var_name] = char

            print(f"[Движок] Определён персонаж: {var_name} = {char}")

        except Exception as e:
            print(f"[Движок] Ошибка в define: {e}")

    def _exec_color(self, var_name, color_str):
        """
        color a "#ff0000"
        namecolor a "#ff0000"
        """
        try:
            color_str = str(color_str).strip()

            char = self.characters.get(var_name)

            if char is None:
                char = Character(var_name, color=color_str)
                self.characters[var_name] = char
            else:
                char.color = parse_color(color_str)

            print(f"[Движок] Цвет имени {var_name} изменён на {color_str}")

        except Exception as e:
            print(f"[Движок] Ошибка смены цвета: {e}")

    def _exec_scene(self, scene_name):
        """scene bg room"""
        self.current_scene = Scene(scene_name)
        self.scenes[scene_name] = self.current_scene

        print(f"[Движок] Сцена: {scene_name}")

        if self.on_scene_change:
            self.on_scene_change(self.current_scene)

    def _exec_show(self, char_name, emotion=None):
        """show a happy"""
        if char_name in self.characters:
            self.visible_characters[char_name] = emotion
            self.characters[char_name].current_emotion = emotion

            print(f"[Движок] Показан: {char_name} ({emotion})")

            if self.on_character_show:
                self.on_character_show(char_name, emotion)

    def _exec_hide(self, char_name):
        """hide a"""
        if char_name in self.visible_characters:
            del self.visible_characters[char_name]

            print(f"[Движок] Скрыт: {char_name}")

            if self.on_character_hide:
                self.on_character_hide(char_name)

    def _exec_jump(self, label_name):
        """jump start"""
        if label_name in self.labels:
            self.current_line = self.labels[label_name]
            print(f"[Движок] Переход к метке: {label_name}")
        else:
            print(f"[Движок] Метка не найдена: {label_name}")
            self.current_line += 1

    def _exec_dialogue(self, speaker_var, text, color=None):
        """
        a "Привет!"
        """
        text = str(text).strip()

        prefix = f"{speaker_var}:"
        if text.startswith(prefix):
            text = text[len(prefix):].strip()

        char = self.characters.get(speaker_var)

        if char is None:
            char = Character(
                speaker_var,
                color=color if color is not None else "#ffffff"
            )
            self.characters[speaker_var] = char

        elif color is not None:
            char.color = parse_color(color)

        self.current_speaker = char
        self.current_text = text

        self.history.append((char.name, text))

        print(f"[{char.name}]: {text}")

        if self.on_dialogue:
            self.on_dialogue(char, text)

    def _exec_narrator(self, text):
        """ "Текст от рассказчика" """
        text = str(text).strip()

        self.current_speaker = None
        self.current_text = text

        self.history.append((None, text))

        print(f"[Рассказчик]: {text}")

        if self.on_dialogue:
            self.on_dialogue(None, text)

    def _exec_menu_start(self):
        """menu: — начало меню выбора"""
        self.waiting_for_choice = True
        self.menu_choices = []
        self.current_line += 1

        while self.current_line < len(self.lines):
            line = self.lines[self.current_line].strip()

            if not line or line.startswith("#"):
                self.current_line += 1
                continue

            m = APYParser.RE_CHOICE.match(line)

            if m:
                choice_text = m.group(1).strip()
                self.current_line += 1
                target = None

                while self.current_line < len(self.lines):
                    inner = self.lines[self.current_line].strip()

                    mj = APYParser.RE_JUMP.match(inner)

                    if mj:
                        target = mj.group(1)
                        self.current_line += 1
                        break

                    elif inner and not inner.startswith("#"):
                        break

                    self.current_line += 1

                self.menu_choices.append((choice_text, target))
            else:
                break

        print(f"[Движок] Меню: {self.menu_choices}")

        if self.on_menu:
            self.on_menu(self.menu_choices)

    def _exec_choice(self, text):
        """choice "Вариант": — обрабатывается в _exec_menu_start"""
        pass

    def _exec_assign(self, var_name, value_str):
        """x = 5"""
        try:
            value = eval(
                value_str,
                {"__builtins__": {}},
                self.variables
            )

            self.variables[var_name] = value

            print(f"[Движок] {var_name} = {value}")

        except Exception as e:
            print(f"[Движок] Ошибка присваивания: {e}")