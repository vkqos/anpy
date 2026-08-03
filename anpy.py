import os
import sys
import time

import pyglet
from pyglet.window import key
from pyglet.text.caret import Caret
from PIL import Image, ImageFilter, ImageDraw


MOTION_UP = 0
MOTION_RIGHT = 1
MOTION_DOWN = 2
MOTION_LEFT = 3
MOTION_NEXT_WORD = 4
MOTION_PREVIOUS_WORD = 5
MOTION_BEGINNING_OF_LINE = 6
MOTION_END_OF_LINE = 7
MOTION_NEXT_PAGE = 8
MOTION_PREVIOUS_PAGE = 9
MOTION_BEGINNING_OF_FILE = 10
MOTION_END_OF_FILE = 11
MOTION_BACKSPACE = 12
MOTION_DELETE = 13


try:
    from engine import VNEngine
    ENGINE_AVAILABLE = True
except ImportError:
    ENGINE_AVAILABLE = False
    print("[Предупреждение] engine.py не найден — кнопка 'Запустить' будет недоступна")


os.makedirs("games", exist_ok=True)


TEXT_COLOR = (0, 0, 0, 255)
TEXT_HOVER_COLOR = (100, 180, 255, 255)

RUN_COLOR = (50, 180, 80, 255)
RUN_HOVER_COLOR = (80, 220, 110, 255)

FOLDER_COLOR = (50, 120, 200, 255)
FILE_COLOR = (80, 80, 80, 255)
APY_FILE_COLOR = (180, 100, 50, 255)

LOG_FILE = "log.anpylog"


DEFAULT_SCRIPT_CONTENT = '''label start:
"это тестовый диалог"
"он создается в scripts.apy специально чтоб вы поняли как работает код"
"спасибо что пользуетесь anpy!"
'''


window = pyglet.window.Window(800, 500, "ANPY — Меню", resizable=True)
window.set_location(300, 150)


current_state = "language_selection"
selected_language = None

projects = []
selected_project = None

input_mode = False
input_opacity = 0.0
input_text = ""

cursor_visible = True
cursor_blink_time = 0

blurred_bg_image = None
blurred_sprite = None

content_labels = []

editor_mode = False
editor_opacity = 0.0

editor_file_path = None
editor_file_name = None

editor_document = None
editor_layout = None

line_numbers_document = None
line_numbers_layout = None

editor_bg = None
editor_header = None
editor_close_btn = None
editor_modified = False
editor_blurred_sprite = None

save_dialog_visible = False
save_dialog_opacity = 0.0

save_dialog_bg = None
save_dialog_text = None
save_btn = None
dont_save_btn = None
cancel_btn = None

run_button = None
vn_window = None


NON_EDIT_KEYS = (
    key.LSHIFT,
    key.RSHIFT,
    key.LCTRL,
    key.RCTRL,
    key.LALT,
    key.RALT,
    key.CAPSLOCK,
    key.NUMLOCK,
    key.SCROLLLOCK,
    key.LCOMMAND,
    key.RCOMMAND,
)


translations = {
    "ru": {
        "your_projects": "Ваши проекты:",
        "plus": "+",
        "enter_name": "Введите название проекта",
        "create": "Создать",
        "contents": "Содержимое:",
        "empty": "(пусто)",
        "save_question": "Сохранить изменения?",
        "save": "Сохранить",
        "dont_save": "Не сохранять",
        "cancel": "Отмена",
        "editor": "Редактор:",
        "run": "▶ Запустить",
    },
    "en": {
        "your_projects": "Your projects:",
        "plus": "+",
        "enter_name": "Enter project name",
        "create": "Create",
        "contents": "Contents:",
        "empty": "(empty)",
        "save_question": "Save changes?",
        "save": "Save",
        "dont_save": "Don't save",
        "cancel": "Cancel",
        "editor": "Editor:",
        "run": "▶ Run",
    },
}


def get_saved_data():
    if not os.path.exists(LOG_FILE):
        return None

    lang = None

    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("language="):
                    l = line.strip().split("=", 1)[1]
                    if l in translations:
                        lang = l
    except Exception:
        pass

    return lang


def save_data():
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write("# Лог-файл игры\n")
        f.write(f"created={time.time()}\n")
        f.write(f"language={selected_language}\n")


def get_projects_from_folder():
    if not os.path.exists("games"):
        return []

    return [
        d
        for d in os.listdir("games")
        if os.path.isdir(os.path.join("games", d))
    ]


def create_default_dialog_image(path, width=880, height=160):
    """
    Создаёт стандартное окно диалога как PNG-картинку.
    """
    try:
        img = Image.new("RGBA", (width, height), (20, 20, 40, 230))

        draw = ImageDraw.Draw(img)

        draw.rectangle(
            [0, 0, width - 1, height - 1],
            outline=(255, 255, 255, 80)
        )

        img.save(path, "PNG")

        print(f"Создан файл окна диалога: {path}")

    except Exception as e:
        print(f"Не удалось создать dialog.png: {e}")


def create_default_name_image(path, width=200, height=35):
    """
    Создаёт стандартное окно имени персонажа как PNG-картинку.
    """
    try:
        img = Image.new("RGBA", (width, height), (60, 60, 100, 230))

        draw = ImageDraw.Draw(img)

        draw.rectangle(
            [0, 0, width - 1, height - 1],
            outline=(255, 255, 255, 80)
        )

        img.save(path, "PNG")

        print(f"Создан файл окна имени: {path}")

    except Exception as e:
        print(f"Не удалось создать dialog_name.png: {e}")


def ensure_project_gui(project_path):
    """
    Создаёт папку gui и файлы:
    - dialog.png
    - dialog_name.png
    если их ещё нет.
    """
    try:
        gui_path = os.path.join(project_path, "gui")

        dialog_path = os.path.join(gui_path, "dialog.png")
        name_dialog_path = os.path.join(gui_path, "dialog_name.png")

        os.makedirs(gui_path, exist_ok=True)

        if not os.path.exists(dialog_path):
            create_default_dialog_image(dialog_path)

        if not os.path.exists(name_dialog_path):
            create_default_name_image(name_dialog_path)

    except Exception as e:
        print(f"Ошибка создания gui-файлов: {e}")


def create_project_folder(project_name):
    project_path = os.path.join("games", project_name)

    try:
        os.makedirs(project_path, exist_ok=True)
        os.makedirs(os.path.join(project_path, "images"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "saves"), exist_ok=True)

        gui_path = os.path.join(project_path, "gui")
        os.makedirs(gui_path, exist_ok=True)

        script_path = os.path.join(project_path, "script.apy")
        options_path = os.path.join(project_path, "options.apy")

        if not os.path.exists(script_path) or os.path.getsize(script_path) == 0:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(DEFAULT_SCRIPT_CONTENT)

        if not os.path.exists(options_path):
            open(options_path, "w", encoding="utf-8").close()

        ensure_project_gui(project_path)

        print(f"Создан проект: {project_path}")
        return True

    except Exception as e:
        print(f"Ошибка создания проекта: {e}")
        return False


def get_project_contents(project_name):
    project_path = os.path.join("games", project_name)
    contents = []

    if not os.path.exists(project_path):
        return contents

    def scan_folder(folder_path, indent=0):
        try:
            items = sorted(os.listdir(folder_path))

            folders = [
                i
                for i in items
                if os.path.isdir(os.path.join(folder_path, i))
            ]

            files = [
                i
                for i in items
                if os.path.isfile(os.path.join(folder_path, i))
            ]

            for folder in folders:
                prefix = "    " * indent + "[D] "
                contents.append(
                    (
                        prefix + folder,
                        "folder",
                        os.path.join(folder_path, folder),
                    )
                )
                scan_folder(os.path.join(folder_path, folder), indent + 1)

            for file in files:
                prefix = "    " * indent + "[F] "
                full_path = os.path.join(folder_path, file)

                item_type = "apy_file" if file.endswith(".apy") else "file"

                contents.append((prefix + file, item_type, full_path))

        except Exception:
            pass

    scan_folder(project_path)
    return contents


def update_content_labels():
    global content_labels, run_button

    for lbl in content_labels:
        try:
            lbl.delete()
        except Exception:
            pass

    content_labels = []
    run_button = None

    if selected_project is None:
        return

    contents = get_project_contents(selected_project)

    start_x = window.width // 2 + 30
    start_y = window.height - 60

    lang = selected_language if selected_language in translations else "ru"

    title = pyglet.text.Label(
        f"{translations[lang]['contents']} {selected_project}",
        font_name="Arial",
        font_size=20,
        x=start_x,
        y=start_y,
        anchor_x="left",
        anchor_y="top",
        color=(20, 20, 20, 255),
    )

    content_labels.append(title)

    script_path = os.path.join("games", selected_project, "script.apy")

    if os.path.exists(script_path) and ENGINE_AVAILABLE:
        run_button = RunButton(
            start_x,
            50,
            translations[lang]["run"],
            font_size=18,
            anchor_x="left",
        )

    if not contents:
        empty_label = pyglet.text.Label(
            translations[lang]["empty"],
            font_name="Arial",
            font_size=14,
            x=start_x,
            y=start_y - 35,
            anchor_x="left",
            anchor_y="top",
            color=(150, 150, 150, 255),
        )
        content_labels.append(empty_label)
    else:
        y = start_y - 35

        for text, item_type, path in contents:
            if item_type == "folder":
                color = FOLDER_COLOR
            elif item_type == "apy_file":
                color = APY_FILE_COLOR
            else:
                color = FILE_COLOR

            label = pyglet.text.Label(
                text,
                font_name="Arial",
                font_size=13,
                x=start_x,
                y=y,
                anchor_x="left",
                anchor_y="top",
                color=color,
            )

            label._item_type = item_type
            label._item_path = path

            content_labels.append(label)

            y -= 22


class TextButton:
    def __init__(self, x, y, text, font_size=28, anchor_x="left", anchor_y="center"):
        self.x = x
        self.y = y
        self.text = text
        self.hover = False
        self.font_size = font_size
        self.anchor_x = anchor_x
        self.anchor_y = anchor_y

        self.label = pyglet.text.Label(
            text,
            font_name="Arial",
            font_size=font_size,
            x=x,
            y=y,
            anchor_x=anchor_x,
            anchor_y=anchor_y,
            color=TEXT_COLOR,
        )

    def update_text(self, text):
        self.text = text
        self.label.text = text

    def update_position(self, x, y):
        self.x = x
        self.y = y
        self.label.x = x
        self.label.y = y

    def draw(self):
        if self.text == selected_project or self.hover:
            self.label.color = TEXT_HOVER_COLOR
        else:
            self.label.color = TEXT_COLOR

        self.label.draw()

    def get_bounds(self):
        w = len(self.text) * self.font_size * 0.55
        h = self.font_size + 10

        if self.anchor_x == "left":
            x1, x2 = self.x, self.x + w
        elif self.anchor_x == "right":
            x1, x2 = self.x - w, self.x
        else:
            x1, x2 = self.x - w / 2, self.x + w / 2

        y1, y2 = self.y - h / 2, self.y + h / 2

        return (x1, x2, y1, y2)

    def handle_click(self, x, y):
        x1, x2, y1, y2 = self.get_bounds()
        return x1 <= x <= x2 and y1 <= y <= y2

    def handle_hover(self, x, y):
        x1, x2, y1, y2 = self.get_bounds()
        self.hover = x1 <= x <= x2 and y1 <= y <= y2


class RunButton(TextButton):
    def draw(self):
        self.label.color = RUN_HOVER_COLOR if self.hover else RUN_COLOR
        self.label.draw()


class CloseButton:
    def __init__(self, x, y, size=30):
        self.x = x
        self.y = y
        self.size = size
        self.hover = False

    def draw(self):
        color = (255, 100, 100) if self.hover else (200, 200, 200)

        line1 = pyglet.shapes.Line(
            self.x - self.size // 3,
            self.y - self.size // 3,
            self.x + self.size // 3,
            self.y + self.size // 3,
            thickness=2,
            color=color,
        )

        line2 = pyglet.shapes.Line(
            self.x - self.size // 3,
            self.y + self.size // 3,
            self.x + self.size // 3,
            self.y - self.size // 3,
            thickness=2,
            color=color,
        )

        line1.draw()
        line2.draw()

    def handle_click(self, x, y):
        return (
            self.x - self.size // 2 <= x <= self.x + self.size // 2
            and self.y - self.size // 2 <= y <= self.y + self.size // 2
        )

    def handle_hover(self, x, y):
        self.hover = (
            self.x - self.size // 2 <= x <= self.x + self.size // 2
            and self.y - self.size // 2 <= y <= self.y + self.size // 2
        )


title_label = TextButton(
    30,
    window.height - 40,
    "",
    font_size=24,
    anchor_x="left",
    anchor_y="center",
)

plus_button = TextButton(
    30,
    window.height - 90,
    "+",
    font_size=28,
    anchor_x="left",
    anchor_y="center",
)

lang_button_ru = TextButton(
    window.width // 2,
    window.height // 2 + 30,
    "Русский",
    font_size=32,
    anchor_x="center",
)

lang_button_en = TextButton(
    window.width // 2,
    window.height // 2 - 30,
    "English",
    font_size=32,
    anchor_x="center",
)


input_hint = None
input_label = None
input_bg = None
modal_window = None
close_btn = None
create_btn = None
cursor_line = None

project_buttons = []
divider_line = None


def rebuild_project_buttons():
    global project_buttons

    project_buttons = []

    y = plus_button.y - 50

    for name in projects:
        btn = TextButton(40, y, name, font_size=20, anchor_x="left")
        project_buttons.append(btn)
        y -= 35


def update_positions():
    title_label.update_position(30, window.height - 40)
    plus_button.update_position(30, window.height - 90)

    lang_button_ru.update_position(window.width // 2, window.height // 2 + 30)
    lang_button_en.update_position(window.width // 2, window.height // 2 - 30)

    if modal_window is not None:
        modal_window.x = window.width // 2 - 180
        modal_window.y = window.height // 2 - 80

        input_hint.x = window.width // 2
        input_hint.y = window.height // 2 + 50

        input_label.x = window.width // 2 - 145
        input_label.y = window.height // 2 + 10

        input_bg.x = window.width // 2 - 150
        input_bg.y = window.height // 2 - 5

        create_btn.update_position(window.width // 2, window.height // 2 - 50)

        close_btn.x = window.width // 2 + 160
        close_btn.y = window.height // 2 + 60

    if divider_line is not None:
        divider_line.x = window.width // 2
        divider_line.y = window.height - 30
        divider_line.x2 = window.width // 2
        divider_line.y2 = 30

    rebuild_project_buttons()

    if selected_project is not None:
        update_content_labels()

        if run_button is not None:
            run_button.update_position(window.width // 2 + 30, 50)

    if editor_bg is not None:
        editor_bg.width = window.width - 40
        editor_bg.height = window.height - 120
        editor_bg.x = 20
        editor_bg.y = 20

    if editor_header is not None:
        editor_header.x = 40
        editor_header.y = window.height - 50

    if editor_close_btn is not None:
        editor_close_btn.x = window.width - 50
        editor_close_btn.y = window.height - 50

    if line_numbers_layout is not None:
        line_numbers_layout.x = 40
        line_numbers_layout.y = 40
        line_numbers_layout.width = 45
        line_numbers_layout.height = window.height - 140

    if editor_layout is not None:
        editor_layout.x = 90
        editor_layout.y = 40
        editor_layout.width = window.width - 135
        editor_layout.height = window.height - 140

    if save_dialog_bg is not None:
        save_dialog_bg.x = window.width // 2 - 180
        save_dialog_bg.y = window.height // 2 - 80


def apply_language(lang):
    global selected_language, current_state

    selected_language = lang

    title_label.update_text(translations[lang]["your_projects"])
    plus_button.update_text(translations[lang]["plus"])

    rebuild_project_buttons()

    current_state = "menu"


def init_input_elements():
    global input_hint, input_label, input_bg
    global modal_window, close_btn, create_btn, cursor_line, divider_line

    lang = selected_language if selected_language in translations else "ru"

    modal_window = pyglet.shapes.Rectangle(
        window.width // 2 - 180,
        window.height // 2 - 80,
        360,
        200,
        color=(255, 255, 255),
    )
    modal_window.opacity = 0

    input_hint = pyglet.text.Label(
        translations[lang]["enter_name"],
        font_name="Arial",
        font_size=14,
        x=window.width // 2,
        y=window.height // 2 + 50,
        anchor_x="center",
        anchor_y="center",
        color=(0, 0, 0, 255),
    )

    input_label = pyglet.text.Label(
        "",
        font_name="Arial",
        font_size=18,
        x=window.width // 2 - 145,
        y=window.height // 2 + 10,
        anchor_x="left",
        anchor_y="center",
        color=(0, 0, 0, 255),
    )

    input_bg = pyglet.shapes.Rectangle(
        window.width // 2 - 150,
        window.height // 2 - 5,
        300,
        35,
        color=(240, 240, 240),
    )
    input_bg.opacity = 0

    create_btn = TextButton(
        window.width // 2,
        window.height // 2 - 50,
        translations[lang]["create"],
        font_size=22,
        anchor_x="center",
    )

    close_btn = CloseButton(
        window.width // 2 + 160,
        window.height // 2 + 60,
        size=30,
    )

    cursor_line = pyglet.shapes.Line(0, 0, 0, 20, thickness=1, color=(0, 0, 0))
    cursor_line.opacity = 0

    divider_line = pyglet.shapes.Line(
        window.width // 2,
        window.height - 30,
        window.width // 2,
        30,
        thickness=1,
        color=(200, 200, 200),
    )


def update_line_numbers():
    if editor_document is None or line_numbers_document is None:
        return

    line_count = editor_document.text.count("\n") + 1
    numbers_text = "\n".join(str(i) for i in range(1, line_count + 1))

    line_numbers_document.text = numbers_text

    line_numbers_document.set_style(
        0,
        len(numbers_text),
        dict(
            font_name="Consolas",
            font_size=13,
            color=(150, 150, 150, 255),
        ),
    )


def _key_to_motion(symbol, modifiers):
    ctrl = modifiers & key.MOD_CTRL

    if symbol == key.LEFT:
        return MOTION_PREVIOUS_WORD if ctrl else MOTION_LEFT

    elif symbol == key.RIGHT:
        return MOTION_NEXT_WORD if ctrl else MOTION_RIGHT

    elif symbol == key.UP:
        return MOTION_UP

    elif symbol == key.DOWN:
        return MOTION_DOWN

    elif symbol == key.HOME:
        return MOTION_BEGINNING_OF_LINE

    elif symbol == key.END:
        return MOTION_END_OF_LINE

    elif symbol == key.PAGEUP:
        return MOTION_PREVIOUS_PAGE

    elif symbol == key.PAGEDOWN:
        return MOTION_NEXT_PAGE

    return None


def _delete_at_caret(forward=False):
    global editor_modified

    if editor_document is None or editor_layout is None:
        return False

    caret = editor_layout.caret
    pos = caret.position
    text = editor_document.text

    if caret.mark is not None and caret.mark != pos:
        start = min(pos, caret.mark)
        end = max(pos, caret.mark)

        editor_document.delete_text(start, end)

        caret.mark = None
        caret.position = start

        editor_modified = True
        update_line_numbers()

        return True

    if forward:
        if pos < len(text):
            editor_document.delete_text(pos, pos + 1)
            editor_modified = True
            update_line_numbers()
            return True
    else:
        if pos > 0:
            editor_document.delete_text(pos - 1, pos)
            caret.position = pos - 1
            editor_modified = True
            update_line_numbers()
            return True

    return False


def _set_clipboard_text(text):
    try:
        pyglet.window.set_clipboard_text(text)
        return True
    except Exception:
        pass

    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()

        return True
    except Exception:
        return False


def _get_clipboard_text():
    try:
        text = pyglet.window.get_clipboard_text()
        if text:
            return text
    except Exception:
        pass

    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        text = root.clipboard_get()
        root.destroy()

        return text
    except Exception:
        return ""


def _get_selected_text():
    if editor_document is None or editor_layout is None:
        return ""

    caret = editor_layout.caret
    pos = caret.position

    if caret.mark is None or caret.mark == pos:
        return ""

    start = min(pos, caret.mark)
    end = max(pos, caret.mark)

    return editor_document.text[start:end]


def _copy_to_clipboard():
    selected = _get_selected_text()

    if not selected:
        return

    if _set_clipboard_text(selected):
        print(f"[Буфер] Скопировано: {len(selected)} символов")
    else:
        print("[Буфер] Не удалось скопировать текст")


def _cut_to_clipboard():
    global editor_modified

    selected = _get_selected_text()

    if not selected:
        return

    if not _set_clipboard_text(selected):
        print("[Буфер] Не удалось вырезать текст")
        return

    caret = editor_layout.caret
    pos = caret.position

    start = min(pos, caret.mark)
    end = max(pos, caret.mark)

    editor_document.delete_text(start, end)

    caret.mark = None
    caret.position = start

    editor_modified = True
    update_line_numbers()

    print(f"[Буфер] Вырезано: {len(selected)} символов")


def _paste_from_clipboard():
    global editor_modified

    text = _get_clipboard_text()

    if not text:
        return

    caret = editor_layout.caret
    pos = caret.position

    if caret.mark is not None and caret.mark != pos:
        start = min(pos, caret.mark)
        end = max(pos, caret.mark)

        editor_document.delete_text(start, end)

        caret.mark = None
        caret.position = start
        pos = start

    editor_document.insert_text(pos, text)
    caret.position = pos + len(text)

    editor_modified = True
    update_line_numbers()

    print(f"[Буфер] Вставлено: {len(text)} символов")


def _select_all():
    if editor_document is None or editor_layout is None:
        return

    caret = editor_layout.caret
    caret.mark = 0
    caret.position = len(editor_document.text)

    print(f"[Буфер] Выделено: {len(editor_document.text)} символов")


def init_editor_elements():
    global editor_bg, editor_header, editor_close_btn
    global editor_document, editor_layout
    global line_numbers_document, line_numbers_layout
    global save_dialog_bg, save_dialog_text
    global save_btn, dont_save_btn, cancel_btn

    lang = selected_language if selected_language in translations else "ru"

    editor_bg = pyglet.shapes.Rectangle(
        20,
        20,
        window.width - 40,
        window.height - 120,
        color=(250, 250, 250),
    )
    editor_bg.opacity = 0

    editor_header = pyglet.text.Label(
        "",
        font_name="Arial",
        font_size=16,
        x=40,
        y=window.height - 50,
        anchor_x="left",
        anchor_y="center",
        color=(40, 40, 40, 255),
    )

    editor_close_btn = CloseButton(
        window.width - 50,
        window.height - 50,
        size=30,
    )

    line_numbers_document = pyglet.text.document.UnformattedDocument("1")
    line_numbers_document.set_style(
        0,
        1,
        dict(
            font_name="Consolas",
            font_size=13,
            color=(150, 150, 150, 255),
        ),
    )

    line_numbers_layout = pyglet.text.layout.IncrementalTextLayout(
        line_numbers_document,
        width=45,
        height=window.height - 140,
        multiline=True,
    )
    line_numbers_layout.x = 40
    line_numbers_layout.y = 40

    editor_document = pyglet.text.document.UnformattedDocument("")
    editor_document.set_style(
        0,
        0,
        dict(
            font_name="Consolas",
            font_size=13,
            color=(30, 30, 30, 255),
        ),
    )

    editor_layout = pyglet.text.layout.IncrementalTextLayout(
        editor_document,
        width=window.width - 135,
        height=window.height - 140,
        multiline=True,
    )
    editor_layout.x = 90
    editor_layout.y = 40

    editor_layout.caret = Caret(editor_layout)
    editor_layout.caret.visible = True
    editor_layout.caret.color = (0, 0, 0, 255)

    save_dialog_bg = pyglet.shapes.Rectangle(
        window.width // 2 - 180,
        window.height // 2 - 80,
        360,
        180,
        color=(255, 255, 255),
    )
    save_dialog_bg.opacity = 0

    save_dialog_text = pyglet.text.Label(
        translations[lang]["save_question"],
        font_name="Arial",
        font_size=18,
        x=window.width // 2,
        y=window.height // 2 + 50,
        anchor_x="center",
        anchor_y="center",
        color=(0, 0, 0, 255),
    )

    save_btn = TextButton(
        window.width // 2 - 120,
        window.height // 2 - 20,
        translations[lang]["save"],
        font_size=18,
        anchor_x="center",
    )

    dont_save_btn = TextButton(
        window.width // 2,
        window.height // 2 - 20,
        translations[lang]["dont_save"],
        font_size=18,
        anchor_x="center",
    )

    cancel_btn = TextButton(
        window.width // 2 + 120,
        window.height // 2 - 20,
        translations[lang]["cancel"],
        font_size=18,
        anchor_x="center",
    )


def open_file_in_editor(file_path):
    global editor_mode, editor_opacity, editor_file_path, editor_file_name
    global editor_modified, editor_blurred_sprite

    if not os.path.exists(file_path):
        print(f"Файл не найден: {file_path}")
        return

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"Ошибка чтения файла: {e}")
        return

    try:
        image_buffer = pyglet.image.get_buffer_manager().get_color_buffer()
        image_data = image_buffer.get_image_data()

        raw_data = image_data.get_data("RGBA", image_data.width * 4)

        pil_image = Image.frombytes(
            "RGBA",
            (image_data.width, image_data.height),
            raw_data,
        )

        blurred = pil_image.filter(ImageFilter.GaussianBlur(radius=10))
        raw_data = blurred.tobytes()

        blurred_img = pyglet.image.ImageData(
            blurred.width,
            blurred.height,
            "RGBA",
            raw_data,
        )

        editor_blurred_sprite = pyglet.sprite.Sprite(blurred_img, x=0, y=0)
        editor_blurred_sprite.opacity = 0

    except Exception as e:
        print(f"Ошибка размытия: {e}")
        editor_blurred_sprite = None

    editor_file_path = file_path
    editor_file_name = os.path.basename(file_path)

    lang = selected_language if selected_language in translations else "ru"

    editor_header.text = f"{translations[lang]['editor']} {editor_file_name}"

    editor_document.text = content

    if len(content) > 0:
        editor_document.set_style(
            0,
            len(content),
            dict(
                font_name="Consolas",
                font_size=13,
                color=(30, 30, 30, 255),
            ),
        )

    update_line_numbers()

    editor_layout.view_y = editor_layout.height
    line_numbers_layout.view_y = line_numbers_layout.height

    editor_layout.caret.mark = None
    editor_layout.caret.position = 0

    editor_modified = False

    editor_mode = True
    editor_opacity = 0.0

    print(f"Открыт файл в редакторе: {file_path}")


def save_editor_file():
    global editor_modified

    if editor_file_path is None:
        return

    try:
        with open(editor_file_path, "w", encoding="utf-8") as f:
            f.write(editor_document.text)

        editor_modified = False

        print(f"Файл сохранён: {editor_file_path}")

    except Exception as e:
        print(f"Ошибка сохранения: {e}")


def close_editor():
    global save_dialog_visible, save_dialog_opacity

    if editor_modified:
        save_dialog_visible = True
        save_dialog_opacity = 0.0
    else:
        _actually_close_editor()


def _actually_close_editor():
    global editor_mode
    editor_mode = False


def confirm_save_dialog(action):
    global save_dialog_visible

    if action == "save":
        save_editor_file()
        save_dialog_visible = False
        _actually_close_editor()

    elif action == "dont_save":
        save_dialog_visible = False
        _actually_close_editor()

    elif action == "cancel":
        save_dialog_visible = False


def launch_vn_engine():
    global vn_window

    if selected_project is None:
        return

    if not ENGINE_AVAILABLE:
        print("[Ошибка] Движок не загружен!")
        return

    project_path = os.path.join("games", selected_project)
    script_path = os.path.join(project_path, "script.apy")

    if not os.path.exists(script_path):
        print(f"[Ошибка] Скрипт не найден: {script_path}")
        return

    if os.path.getsize(script_path) == 0:
        print("[Предупреждение] Скрипт пустой — нечего запускать")
        return

    ensure_project_gui(project_path)

    try:
        vn_window = VNWindow(project_path, selected_project)
        print(f"[Движок] Запущен проект: {selected_project}")
    except Exception as e:
        print(f"[Ошибка] Не удалось создать окно движка: {e}")


class VNWindow(pyglet.window.Window):
    def __init__(self, project_path, project_name):
        super().__init__(960, 640, f"ANPY VN — {project_name}", resizable=False)

        self.set_location(200, 50)

        self.project_path = project_path
        self.engine = VNEngine(project_path)

        self.bg_image = None

        self.current_text = ""
        self.menu_choices = []
        self.menu_buttons = []

        self.is_finished = False

        self.text_box = pyglet.shapes.Rectangle(
            40,
            30,
            880,
            160,
            color=(20, 20, 40),
        )
        self.text_box.opacity = 230

        self.dialog_image = None
        self.dialog_sprite = None
        self._load_dialog_image()

        self.name_box = pyglet.shapes.Rectangle(
            40,
            190,
            200,
            35,
            color=(60, 60, 100),
        )
        self.name_box.opacity = 0

        self.name_image = None
        self.name_sprite = None
        self._load_name_image()

        self.name_label = pyglet.text.Label(
            "",
            font_name="Arial",
            font_size=16,
            x=140,
            y=207,
            anchor_x="center",
            anchor_y="center",
            color=(255, 255, 255, 255),
        )

        self.text_label = pyglet.text.Label(
            "",
            font_name="Arial",
            font_size=16,
            x=60,
            y=150,
            anchor_x="left",
            anchor_y="top",
            color=(255, 255, 255, 255),
            multiline=True,
            width=840,
        )

        self.hint_label = pyglet.text.Label(
            "▼ Нажмите для продолжения",
            font_name="Arial",
            font_size=11,
            x=900,
            y=40,
            anchor_x="right",
            anchor_y="center",
            color=(200, 200, 200, 200),
        )

        self.engine.on_scene_change = self._on_scene_change
        self.engine.on_dialogue = self._on_dialogue
        self.engine.on_menu = self._on_menu
        self.engine.on_finish = self._on_finish

        if self.engine.load_script():
            self.engine.start()
        else:
            self.current_text = "[Ошибка загрузки скрипта]"

    def _load_dialog_image(self):
        """
        Загружает gui/dialog.png из папки проекта.
        """
        dialog_path = os.path.join(self.project_path, "gui", "dialog.png")

        self.dialog_image = None
        self.dialog_sprite = None

        if not os.path.exists(dialog_path):
            return

        try:
            self.dialog_image = pyglet.image.load(dialog_path)

            self.dialog_sprite = pyglet.sprite.Sprite(
                self.dialog_image,
                x=self.text_box.x,
                y=self.text_box.y,
            )

            if self.dialog_image.width > 0 and self.dialog_image.height > 0:
                self.dialog_sprite.scale_x = self.text_box.width / self.dialog_image.width
                self.dialog_sprite.scale_y = self.text_box.height / self.dialog_image.height

        except Exception as e:
            print(f"[VN] Не удалось загрузить gui/dialog.png: {e}")
            self.dialog_sprite = None

    def _load_name_image(self):
        """
        Загружает gui/dialog_name.png из папки проекта.
        """
        name_path = os.path.join(self.project_path, "gui", "dialog_name.png")

        self.name_image = None
        self.name_sprite = None

        if not os.path.exists(name_path):
            return

        try:
            self.name_image = pyglet.image.load(name_path)

            self.name_sprite = pyglet.sprite.Sprite(
                self.name_image,
                x=self.name_box.x,
                y=self.name_box.y,
            )

            self.name_sprite.opacity = 0

            self._update_name_sprite_scale()

        except Exception as e:
            print(f"[VN] Не удалось загрузить gui/dialog_name.png: {e}")
            self.name_sprite = None

    def _update_name_sprite_scale(self):
        """
        Подгоняет dialog_name.png под текущий размер окна имени.
        """
        if self.name_sprite is None or self.name_image is None:
            return

        if self.name_image.width > 0 and self.name_image.height > 0:
            self.name_sprite.scale_x = self.name_box.width / self.name_image.width
            self.name_sprite.scale_y = self.name_box.height / self.name_image.height

    def _on_scene_change(self, scene):
        possible_paths = [
            os.path.join(self.project_path, "images", f"{scene.name}.png"),
            os.path.join(self.project_path, "images", f"{scene.name}.jpg"),
        ]

        self.bg_image = None

        for path in possible_paths:
            if os.path.exists(path):
                try:
                    self.bg_image = pyglet.image.load(path)
                except Exception:
                    pass
                break

    def _on_dialogue(self, char, text):
        dialog_text = str(text)

        speaker = ""
        color = (255, 255, 255, 255)

        if char is not None:
            if hasattr(char, "name"):
                speaker = str(char.name)
            else:
                speaker = str(char)

            color = getattr(char, "color", color)

            try:
                if len(color) == 3:
                    color = (color[0], color[1], color[2], 255)
                elif len(color) != 4:
                    color = (255, 255, 255, 255)
            except Exception:
                color = (255, 255, 255, 255)
        else:
            if ":" in dialog_text:
                left, right = dialog_text.split(":", 1)
                left = left.strip()

                if left and len(left) <= 3 and left.isalpha():
                    speaker = left
                    dialog_text = right.strip()

        if speaker:
            name_width = max(120, len(speaker) * 11 + 40)

            self.name_box.opacity = 255
            self.name_box.width = name_width

            self.name_label.text = speaker
            self.name_label.color = color
            self.name_label.x = self.name_box.x + name_width // 2

            if self.name_sprite is not None:
                self.name_sprite.opacity = 255
                self._update_name_sprite_scale()
        else:
            self.name_box.opacity = 0
            self.name_label.text = ""

            if self.name_sprite is not None:
                self.name_sprite.opacity = 0

        self.current_text = dialog_text
        self.text_label.text = dialog_text

        self.menu_choices = []
        self.menu_buttons = []

    def _on_menu(self, choices):
        self.menu_choices = choices
        self.menu_buttons = []

        y = 400

        for i, (txt, target) in enumerate(choices):
            btn = pyglet.shapes.Rectangle(
                300,
                y,
                360,
                40,
                color=(80, 80, 120),
            )

            lbl = pyglet.text.Label(
                txt,
                font_name="Arial",
                font_size=16,
                x=480,
                y=y + 20,
                anchor_x="center",
                anchor_y="center",
                color=(255, 255, 255, 255),
            )

            self.menu_buttons.append((btn, lbl, i))

            y -= 55

    def _on_finish(self):
        self.is_finished = True

        self.text_label.text = "[Конец]"

        self.name_label.text = ""
        self.name_box.opacity = 0

        if self.name_sprite is not None:
            self.name_sprite.opacity = 0

        self.hint_label.text = "Нажмите ESC для выхода"

    def on_draw(self):
        pyglet.gl.glClearColor(0.1, 0.1, 0.15, 1.0)
        self.clear()

        if self.bg_image is not None:
            self.bg_image.blit(0, 0, width=self.width, height=self.height)

        if self.dialog_sprite is not None:
            self.dialog_sprite.draw()
        else:
            self.text_box.draw()

        if self.name_sprite is not None:
            self.name_sprite.draw()
        else:
            self.name_box.draw()

        self.name_label.draw()
        self.text_label.draw()

        if not self.menu_choices:
            self.hint_label.draw()

        for btn, lbl, idx in self.menu_buttons:
            btn.draw()
            lbl.draw()

    def on_mouse_press(self, x, y, button, modifiers):
        if self.menu_choices:
            for btn, lbl, idx in self.menu_buttons:
                if (
                    btn.x <= x <= btn.x + btn.width
                    and btn.y <= y <= btn.y + btn.height
                ):
                    self.engine.choose(idx)
                    self.menu_choices = []
                    self.menu_buttons = []
                    return
        else:
            if self.is_finished:
                self.close()
            else:
                self.engine.advance()

    def on_key_press(self, symbol, modifiers):
        if symbol == key.ESCAPE:
            self.close()

        elif symbol in (key.ENTER, key.SPACE):
            if self.is_finished:
                self.close()
            elif not self.menu_choices:
                self.engine.advance()

    def on_close(self):
        super().on_close()

        global vn_window
        vn_window = None


def capture_and_blur_background():
    global blurred_bg_image, blurred_sprite

    try:
        image_buffer = pyglet.image.get_buffer_manager().get_color_buffer()
        image_data = image_buffer.get_image_data()

        raw_data = image_data.get_data("RGBA", image_data.width * 4)

        pil_image = Image.frombytes(
            "RGBA",
            (image_data.width, image_data.height),
            raw_data,
        )

        blurred = pil_image.filter(ImageFilter.GaussianBlur(radius=10))
        raw_data = blurred.tobytes()

        blurred_bg_image = pyglet.image.ImageData(
            blurred.width,
            blurred.height,
            "RGBA",
            raw_data,
        )

        blurred_sprite = pyglet.sprite.Sprite(blurred_bg_image, x=0, y=0)
        blurred_sprite.opacity = 0

    except Exception as e:
        print(f"Ошибка захвата фона: {e}")
        blurred_bg_image = None
        blurred_sprite = None


def open_input_mode():
    global input_mode, input_opacity, input_text

    capture_and_blur_background()

    input_hint.text = translations[selected_language]["enter_name"]
    create_btn.update_text(translations[selected_language]["create"])

    input_mode = True
    input_opacity = 0.0
    input_text = ""

    input_label.text = ""


def close_input_mode():
    global input_mode
    input_mode = False


@window.event
def on_draw():
    pyglet.gl.glClearColor(1.0, 1.0, 1.0, 1.0)
    window.clear()

    if current_state == "language_selection":
        lang_button_ru.draw()
        lang_button_en.draw()

    elif current_state == "menu":
        title_label.draw()
        plus_button.draw()

        for btn in project_buttons:
            btn.draw()

        if divider_line is not None:
            divider_line.draw()

        for lbl in content_labels:
            lbl.draw()

        if run_button is not None:
            run_button.draw()

    if input_opacity > 0.0:
        if blurred_sprite is not None:
            blurred_sprite.opacity = int(input_opacity * 255)
            blurred_sprite.draw()

        alpha = int(input_opacity * 255)

        modal_window.opacity = alpha
        modal_window.draw()

        input_hint.color = (0, 0, 0, alpha)
        input_hint.draw()

        input_bg.opacity = alpha
        input_bg.draw()

        input_label.color = (0, 0, 0, alpha)
        input_label.draw()

        if cursor_visible and cursor_line is not None:
            cursor_x = input_label.x + len(input_text) * 9 + 5
            cursor_y = input_label.y - 10

            cursor_line.x = cursor_x
            cursor_line.y = cursor_y
            cursor_line.x2 = cursor_x
            cursor_line.y2 = cursor_y + 20
            cursor_line.opacity = alpha
            cursor_line.draw()

        create_btn.label.color = (0, 0, 0, alpha)
        create_btn.draw()

        close_btn.draw()

    if editor_opacity > 0.0:
        if editor_blurred_sprite is not None:
            editor_blurred_sprite.opacity = int(editor_opacity * 255)
            editor_blurred_sprite.draw()

        alpha = int(editor_opacity * 255)

        editor_bg.opacity = alpha
        editor_bg.draw()

        editor_header.color = (40, 40, 40, alpha)
        editor_header.draw()

        editor_close_btn.draw()

        if editor_layout is not None and line_numbers_layout is not None:
            line_numbers_layout.view_y = editor_layout.view_y

        pyglet.gl.glEnable(pyglet.gl.GL_BLEND)
        pyglet.gl.glBlendFunc(
            pyglet.gl.GL_SRC_ALPHA,
            pyglet.gl.GL_ONE_MINUS_SRC_ALPHA,
        )

        if line_numbers_layout is not None:
            line_numbers_layout.draw()

        if editor_layout is not None:
            editor_layout.draw()

        pyglet.gl.glDisable(pyglet.gl.GL_BLEND)

    if save_dialog_opacity > 0.0:
        alpha = int(save_dialog_opacity * 255)

        overlay = pyglet.shapes.Rectangle(
            0,
            0,
            window.width,
            window.height,
            color=(0, 0, 0),
        )
        overlay.opacity = int(alpha * 0.4)
        overlay.draw()

        save_dialog_bg.opacity = alpha
        save_dialog_bg.draw()

        border = pyglet.shapes.BorderedRectangle(
            save_dialog_bg.x,
            save_dialog_bg.y,
            save_dialog_bg.width,
            save_dialog_bg.height,
            border=2,
            color=(255, 255, 255),
            border_color=(120, 120, 120),
        )
        border.opacity = alpha
        border.draw()

        save_dialog_text.color = (0, 0, 0, alpha)
        save_dialog_text.draw()

        save_btn.label.color = (0, 0, 0, alpha)
        save_btn.draw()

        dont_save_btn.label.color = (0, 0, 0, alpha)
        dont_save_btn.draw()

        cancel_btn.label.color = (0, 0, 0, alpha)
        cancel_btn.draw()


@window.event
def on_mouse_motion(x, y, dx, dy):
    if current_state == "language_selection":
        lang_button_ru.handle_hover(x, y)
        lang_button_en.handle_hover(x, y)

    elif current_state == "menu":
        if not input_mode and not editor_mode:
            plus_button.handle_hover(x, y)

            for btn in project_buttons:
                btn.handle_hover(x, y)

            if run_button is not None:
                run_button.handle_hover(x, y)

        elif input_mode:
            create_btn.handle_hover(x, y)
            close_btn.handle_hover(x, y)

        elif editor_mode:
            editor_close_btn.handle_hover(x, y)

    if save_dialog_visible:
        save_btn.handle_hover(x, y)
        dont_save_btn.handle_hover(x, y)
        cancel_btn.handle_hover(x, y)


@window.event
def on_mouse_press(x, y, button, modifiers):
    global current_state, selected_language, projects, selected_project

    if vn_window is not None:
        return

    if save_dialog_visible:
        if save_btn.handle_click(x, y):
            confirm_save_dialog("save")
        elif dont_save_btn.handle_click(x, y):
            confirm_save_dialog("dont_save")
        elif cancel_btn.handle_click(x, y):
            confirm_save_dialog("cancel")
        return

    if editor_mode:
        if editor_close_btn.handle_click(x, y):
            close_editor()
            return

        if editor_layout is not None and editor_layout.caret is not None:
            editor_layout.caret.on_mouse_press(x, y, button, modifiers)
            return

    if current_state == "language_selection":
        if lang_button_ru.handle_click(x, y):
            selected_language = "ru"
            save_data()
            apply_language("ru")

        elif lang_button_en.handle_click(x, y):
            selected_language = "en"
            save_data()
            apply_language("en")

    elif current_state == "menu":
        if input_mode:
            if close_btn.handle_click(x, y):
                close_input_mode()

            elif create_btn.handle_click(x, y):
                name = input_text.strip()

                if name and name not in projects:
                    if create_project_folder(name):
                        projects = get_projects_from_folder()
                        rebuild_project_buttons()
                        print(f"Проект создан: {name}")
                        close_input_mode()

        else:
            if run_button is not None and run_button.handle_click(x, y):
                launch_vn_engine()
                return

            clicked_on_content = False

            for lbl in content_labels:
                if hasattr(lbl, "_item_path"):
                    w = len(lbl.text) * lbl.font_size * 0.55
                    h = lbl.font_size + 10

                    x1 = lbl.x
                    x2 = lbl.x + w

                    y1 = lbl.y - h
                    y2 = lbl.y

                    if x1 <= x <= x2 and y1 <= y <= y2:
                        if lbl._item_type == "apy_file":
                            print(f"Клик по файлу: {lbl._item_path}")
                            open_file_in_editor(lbl._item_path)
                            clicked_on_content = True
                            break

            if not clicked_on_content:
                if plus_button.handle_click(x, y):
                    open_input_mode()
                else:
                    for btn in project_buttons:
                        if btn.handle_click(x, y):
                            selected_project = btn.text
                            print(f"Открыт проект: {btn.text}")
                            update_content_labels()
                            break


@window.event
def on_mouse_drag(x, y, dx, dy, buttons, modifiers):
    if editor_mode and not save_dialog_visible:
        if editor_layout is not None and editor_layout.caret is not None:
            editor_layout.caret.on_mouse_drag(x, y, dx, dy, buttons, modifiers)


@window.event
def on_text(text):
    global input_text, editor_modified

    if not text:
        return

    if vn_window is not None:
        return

    if input_mode:
        input_text += text
        input_label.text = input_text

    elif editor_mode and not save_dialog_visible:
        if editor_layout is not None and editor_layout.caret is not None:
            editor_layout.caret.on_text(text)
            editor_modified = True
            update_line_numbers()


@window.event
def on_key_press(symbol, modifiers):
    global input_text, projects, editor_modified

    if vn_window is not None:
        return

    ctrl = modifiers & key.MOD_CTRL

    if editor_mode and not save_dialog_visible and ctrl:
        if symbol == key.C:
            _copy_to_clipboard()
            return

        elif symbol == key.V:
            _paste_from_clipboard()
            return

        elif symbol == key.X:
            _cut_to_clipboard()
            return

        elif symbol == key.A:
            _select_all()
            return

    if editor_mode and not save_dialog_visible:
        if editor_layout is not None and editor_layout.caret is not None:
            if symbol == key.BACKSPACE:
                _delete_at_caret(forward=False)
                return

            elif symbol == key.DELETE:
                _delete_at_caret(forward=True)
                return

            motion = _key_to_motion(symbol, modifiers)

            if motion is not None:
                shift = modifiers & key.MOD_SHIFT

                if shift:
                    editor_layout.caret.on_text_motion_select(motion)
                else:
                    editor_layout.caret.on_text_motion(motion)

                return

    if symbol == key.F11:
        window.set_fullscreen(not window.fullscreen)

    elif symbol == key.ESCAPE:
        if save_dialog_visible:
            confirm_save_dialog("cancel")

        elif editor_mode:
            close_editor()

        elif input_mode:
            close_input_mode()

        else:
            pyglet.app.exit()

    elif symbol == key.ENTER and input_mode:
        name = input_text.strip()

        if name and name not in projects:
            if create_project_folder(name):
                projects = get_projects_from_folder()
                rebuild_project_buttons()
                print(f"Проект создан: {name}")
                close_input_mode()

    elif symbol == key.BACKSPACE and input_mode:
        if input_text:
            input_text = input_text[:-1]
            input_label.text = input_text


@window.event
def on_mouse_scroll(x, y, scroll_x, scroll_y):
    if editor_mode and not save_dialog_visible:
        if editor_layout is not None:
            editor_layout.view_y += scroll_y * 30


@window.event
def on_resize(width, height):
    update_positions()
    return pyglet.event.EVENT_HANDLED


def update(dt):
    global input_opacity, cursor_visible, cursor_blink_time
    global editor_opacity, save_dialog_opacity

    if input_mode and input_opacity < 1.0:
        input_opacity = min(1.0, input_opacity + dt * 4)

    elif not input_mode and input_opacity > 0.0:
        input_opacity = max(0.0, input_opacity - dt * 4)

    if editor_mode and editor_opacity < 1.0:
        editor_opacity = min(1.0, editor_opacity + dt * 4)

    elif not editor_mode and editor_opacity > 0.0:
        editor_opacity = max(0.0, editor_opacity - dt * 4)

    if save_dialog_visible and save_dialog_opacity < 1.0:
        save_dialog_opacity = min(1.0, save_dialog_opacity + dt * 5)

    elif not save_dialog_visible and save_dialog_opacity > 0.0:
        save_dialog_opacity = max(0.0, save_dialog_opacity - dt * 5)

    cursor_blink_time += dt

    if cursor_blink_time >= 0.5:
        cursor_visible = not cursor_visible
        cursor_blink_time = 0


pyglet.clock.schedule_interval(update, 1 / 60)


def main():
    global projects, selected_language

    lang = get_saved_data()
    projects = get_projects_from_folder()

    if lang is None:
        print("Выберите язык...")
    else:
        print(f"Загружен язык: {lang}, проектов: {len(projects)}")
        apply_language(lang)

    init_input_elements()
    init_editor_elements()
    update_positions()

    pyglet.app.run()


if __name__ == "__main__":
    main()