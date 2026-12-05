
import random
import os

from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Ellipse, Triangle, Line
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage

from maps import LOCATIONS
from player_data import PLAYER_STATS, INVENTORY, TEAM, STORAGE, save_progress, load_progress
from apk_sounds import init_audio, play_sfx, start_bgm, stop_bgm


WILD_POOL = {
    "camp": [
        {
            "name": "Слизнежук", "lvl": 2, "hp": 22, "max_hp": 22,
            "type": "Яд", "color": (0.18, 0.8, 0.44, 1),
            "moves": ["Толчок", "Слизь"]
        }
    ],
    "forest": [
        {
            "name": "Шипохвост", "lvl": 4, "hp": 32, "max_hp": 32,
            "type": "Лес", "color": (0.15, 0.68, 0.38, 1),
            "moves": ["Царапина", "Иглы"]
        },
        {
            "name": "Споровик", "lvl": 5, "hp": 36, "max_hp": 36,
            "type": "Токсин", "color": (0.61, 0.35, 0.71, 1),
            "moves": ["Удар", "Споры"]
        },
    ],
    "wastes": [
        {
            "name": "Кислотник", "lvl": 7, "hp": 48, "max_hp": 48,
            "type": "Кислота", "color": (0.64, 0.9, 0.21, 1),
            "moves": ["Укус", "Кислота"]
        },
        {
            "name": "Пеплозверь", "lvl": 8, "hp": 55, "max_hp": 55,
            "type": "Огонь", "color": (0.9, 0.49, 0.13, 1),
            "moves": ["Когти", "Пламя"]
        },
    ]
}


class GameRoot(FloatLayout):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        init_audio()

        saved = load_progress()
        self.cur_loc, self.px, self.py = (
            saved if saved else ("camp", 130.0, 205.0)
        )

        self.psize = 28.0
        self.speed = 3.0
        self.step_cd = 0

        self.facing = "down"
        self.is_moving = False
        self.anim_time = 0.0

        self.move_dir = {
            "up": False,
            "down": False,
            "left": False,
            "right": False
        }

        self.player_textures = {}
        self.load_player_sprites()

        self.state = "MENU"
        self.map_view = Widget()

        self.show_menu()

        Clock.schedule_interval(self.update_loop, 1.0 / 60.0)

    # -------------------------------------------------
    # ЗАГРУЗКА СПРАЙТОВ
    # -------------------------------------------------

    def load_player_sprites(self):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        player_dir = os.path.join(base_dir, "assets", "player")

        directions = ("down", "up", "left", "right")

        for direction in directions:

            for frame in range(4):
                filename = f"{direction}_{frame}.png"
                path = os.path.join(player_dir, filename)

                try:
                    self.player_textures[(direction, frame)] = (
                        CoreImage(path).texture
                    )
                except Exception as error:
                    raise RuntimeError(
                        f"Не удалось загрузить спрайт: {path}"
                    ) from error

            idle_path = os.path.join(
                player_dir, f"{direction}_idle.png"
            )

            try:
                self.player_textures[(direction, "idle")] = (
                    CoreImage(idle_path).texture
                )
            except Exception as error:
                raise RuntimeError(
                    f"Не удалось загрузить спрайт: {idle_path}"
                ) from error

        print("Mutant Hunter: все 20 спрайтов загружены!")

    # -------------------------------------------------
    # УПРАВЛЕНИЕ АНИМАЦИЕЙ
    # -------------------------------------------------

    def set_move(self, direction, pressed):
        self.move_dir[direction] = pressed

        if pressed:
            self.facing = direction
            self.is_moving = True

        else:
            if not any(self.move_dir.values()):
                self.is_moving = False
                self.anim_time = 0.0

                if self.state == "WORLD":
                    self.draw_map_canvas()

    # -------------------------------------------------
    # ИНТЕРФЕЙС
    # -------------------------------------------------

    def clear_ui(self):
        self.clear_widgets()
        self.canvas.before.clear()
        self.map_view.canvas.clear()

    def show_menu(self, *args):
        stop_bgm()
        self.state = "MENU"
        self.is_moving = False
        self.clear_ui()

        with self.canvas.before:
            Color(0.08, 0.11, 0.16, 1)
            Rectangle(pos=(0, 0), size=Window.size)

            Color(0.14, 0.22, 0.28, 0.6)
            Ellipse(
                pos=(Window.width * 0.1, Window.height * 0.15),
                size=(260, 260)
            )

            Color(0.18, 0.35, 0.25, 0.5)
            Ellipse(
                pos=(Window.width * 0.65, Window.height * 0.45),
                size=(220, 220)
            )

        box = BoxLayout(
            orientation="vertical",
            spacing=18,
            padding=55,
            size_hint=(0.72, 0.68),
            pos_hint={"center_x": 0.5, "center_y": 0.5}
        )

        box.add_widget(Label(
            text="MUTANT HUNTER",
            font_size="40sp",
            bold=True,
            color=(0.39, 0.92, 0.52, 1)
        ))

        box.add_widget(Label(
            text="Исследуй локации, лови мутантов и победи Титана!",
            font_size="16sp",
            color=(0.75, 0.82, 0.90, 1)
        ))

        btn = Button(
            text="ИГРАТЬ",
            font_size="24sp",
            bold=True,
            background_color=(0.22, 0.72, 0.36, 1)
        )

        btn.bind(
            on_release=lambda *a: (
                play_sfx("click"),
                self.show_world()
            )
        )

        box.add_widget(btn)
        self.add_widget(box)

    def show_world(self, *args):
        stop_bgm()

        self.state = "WORLD"
        self.is_moving = False
        self.anim_time = 0.0

        self.move_dir = {
            "up": False,
            "down": False,
            "left": False,
            "right": False
        }

        self.clear_ui()
        self.add_widget(self.map_view)
        self.draw_map_canvas()

        top = BoxLayout(
            size_hint=(0.96, 0.09),
            pos_hint={"center_x": 0.5, "top": 0.98},
            spacing=8
        )

        loc_name = LOCATIONS[self.cur_loc]["name"]

        top.add_widget(Label(
            text=f"[b]{loc_name}[/b]",
            markup=True,
            font_size="15sp",
            color=(0.45, 0.98, 0.58, 1)
        ))

        top.add_widget(Label(
            text=f"[b]Монеты: {PLAYER_STATS['coins']}[/b]",
            markup=True,
            font_size="15sp",
            color=(0.98, 0.80, 0.12, 1)
        ))

        b_bag = Button(
            text="Рюкзак",
            size_hint_x=0.35,
            background_color=(0.16, 0.48, 0.30, 1)
        )

        b_bag.bind(
            on_release=lambda *a: (
                play_sfx("click"),
                self.show_bag("ITEMS")
            )
        )

        b_menu = Button(
            text="Меню",
            size_hint_x=0.3,
            background_color=(0.18, 0.22, 0.30, 1)
        )

        b_menu.bind(on_release=self.show_menu)

        top.add_widget(b_bag)
        top.add_widget(b_menu)
        self.add_widget(top)

        dpad = [
            ("up", "^", 0.11, 0.24),
            ("down", "v", 0.11, 0.04),
            ("left", "<", 0.03, 0.14),
            ("right", ">", 0.19, 0.14)
        ]

        for direction, txt, rx, ry in dpad:
            b = Button(
                text=txt,
                font_size="22sp",
                bold=True,
                size_hint=(0.075, 0.11),
                pos_hint={"x": rx, "y": ry},
                background_color=(1, 1, 1, 0.42)
            )

            b.bind(
                on_press=lambda inst, k=direction: self.set_move(k, True)
            )

            b.bind(
                on_release=lambda inst, k=direction: self.set_move(k, False)
            )

            self.add_widget(b)

    # -------------------------------------------------
    # ОТРИСОВКА КАРТЫ И ПЕРСОНАЖА
    # -------------------------------------------------

    def draw_map_canvas(self):
        self.map_view.canvas.clear()

        w, h = Window.size
        tw, th = w / 20.0, h / 12.0

        loc = LOCATIONS[self.cur_loc]

        with self.map_view.canvas:

            for r, row in enumerate(loc["map"]):
                yr = 11 - r

                for c, ch in enumerate(row):
                    x, y = c * tw, yr * th

                    Color(*loc["bg"])
                    Rectangle(
                        pos=(x, y),
                        size=(tw + 1, th + 1)
                    )

                    if (r + c) % 3 == 0 and ch == "0":
                        Color(*loc["tall"], 0.45)
                        Rectangle(
                            pos=(x + tw * 0.25, y + th * 0.25),
                            size=(3, 6)
                        )
                        Rectangle(
                            pos=(x + tw * 0.65, y + th * 0.55),
                            size=(3, 6)
                        )

                    if ch == "1":
                        Color(0, 0, 0, 0.22)
                        Ellipse(
                            pos=(x + tw * 0.12, y + 2),
                            size=(tw * 0.76, th * 0.28)
                        )

                        Color(0.36, 0.22, 0.12, 1)
                        Rectangle(
                            pos=(x + tw * 0.38, y + th * 0.08),
                            size=(tw * 0.24, th * 0.42)
                        )

                        Color(*loc["wall"])
                        Ellipse(
                            pos=(x + tw * 0.06, y + th * 0.28),
                            size=(tw * 0.88, th * 0.68)
                        )

                        Color(1, 1, 1, 0.12)
                        Ellipse(
                            pos=(x + tw * 0.18, y + th * 0.52),
                            size=(tw * 0.45, th * 0.35)
                        )

                    elif ch == "2":
                        Color(*loc["tall"])
                        Rectangle(
                            pos=(x + 2, y + 2),
                            size=(tw - 4, th - 4)
                        )

                        Color(0.10, 0.30, 0.10, 0.65)

                        for gx in (0.2, 0.48, 0.74):
                            Triangle(points=[
                                x + tw * gx, y + 3,
                                x + tw * (gx + 0.1), y + th * 0.75,
                                x + tw * (gx + 0.18), y + 3
                            ])

                    elif ch == "3":
                        Color(*loc["path"])
                        Rectangle(
                            pos=(x, y),
                            size=(tw + 1, th + 1)
                        )

                        if (r * 7 + c) % 4 == 0:
                            Color(0.55, 0.45, 0.33, 0.5)
                            Ellipse(
                                pos=(x + tw * 0.3, y + th * 0.4),
                                size=(6, 4)
                            )

                    elif ch == "4":
                        Color(*loc["water"])
                        Rectangle(
                            pos=(x, y),
                            size=(tw + 1, th + 1)
                        )

                        Color(1, 1, 1, 0.28)
                        Line(
                            points=[
                                x + tw * 0.15, y + th * 0.6,
                                x + tw * 0.55, y + th * 0.6
                            ],
                            width=1.4
                        )

                    elif ch == "5":
                        Color(0.66, 0.50, 0.34, 1)
                        Rectangle(
                            pos=(x, y),
                            size=(tw + 1, th + 1)
                        )

                        Color(0.45, 0.32, 0.20, 1)
                        Line(
                            rectangle=(x, y, tw, th),
                            width=1.1
                        )

                        Color(0.85, 0.93, 1.0, 0.85)
                        Rectangle(
                            pos=(x + tw * 0.28, y + th * 0.32),
                            size=(tw * 0.44, th * 0.38)
                        )

                    elif ch == "6":
                        is_shop = (r < 5)

                        Color(
                            *((0.14, 0.46, 0.70, 1)
                              if is_shop
                              else (0.14, 0.62, 0.36, 1))
                        )

                        Rectangle(
                            pos=(x, y),
                            size=(tw + 1, th + 1)
                        )

                        Color(1, 1, 1, 0.18)
                        Rectangle(
                            pos=(x, y + th * 0.78),
                            size=(tw + 1, th * 0.22)
                        )

                    elif ch == "7":
                        Color(0.10, 0.32, 0.48, 1)
                        Rectangle(
                            pos=(x, y),
                            size=(tw, th)
                        )

                        Color(0.98, 0.80, 0.12, 1)
                        Ellipse(
                            pos=(x + tw * 0.28, y + th * 0.28),
                            size=(tw * 0.44, th * 0.44)
                        )

                    elif ch == "8":
                        Color(0.10, 0.46, 0.26, 1)
                        Rectangle(
                            pos=(x, y),
                            size=(tw, th)
                        )

                        Color(0.95, 0.25, 0.25, 1)

                        Rectangle(
                            pos=(x + tw * 0.42, y + th * 0.2),
                            size=(tw * 0.16, th * 0.6)
                        )

                        Rectangle(
                            pos=(x + tw * 0.2, y + th * 0.42),
                            size=(tw * 0.6, th * 0.16)
                        )

                    elif ch == "9":
                        Color(0.15, 0.20, 0.28, 1)
                        Rectangle(
                            pos=(x + 3, y + 3),
                            size=(tw - 6, th - 6)
                        )

                        Color(0.25, 0.85, 0.95, 1)
                        Rectangle(
                            pos=(x + 7, y + th * 0.35),
                            size=(tw - 14, th * 0.48)
                        )

                    elif ch == "B":
                        Color(0, 0, 0, 0.35)
                        Ellipse(
                            pos=(x + 2, y),
                            size=(tw - 4, th * 0.3)
                        )

                        Color(0.52, 0.22, 0.65, 1)
                        Ellipse(
                            pos=(x + 2, y + 4),
                            size=(tw - 4, th - 4)
                        )

                        Color(0.9, 0.85, 0.95, 1)

                        Triangle(points=[
                            x + 4, y + th * 0.75,
                            x, y + th * 1.05,
                            x + tw * 0.3, y + th * 0.85
                        ])

                        Triangle(points=[
                            x + tw - 4, y + th * 0.75,
                            x + tw, y + th * 1.05,
                            x + tw * 0.7, y + th * 0.85
                        ])

                        Color(1, 0.15, 0.15, 1)

                        Ellipse(
                            pos=(x + tw * 0.25, y + th * 0.5),
                            size=(5, 5)
                        )

                        Ellipse(
                            pos=(x + tw * 0.62, y + th * 0.5),
                            size=(5, 5)
                        )

            # Позиция игрока
            sx = (self.px / 800.0) * w
            sy = ((480.0 - self.py - self.psize) / 480.0) * h

            sw = (self.psize / 800.0) * w
            sh = (self.psize / 480.0) * h

            # Тень под героем
            Color(0, 0, 0, 0.30)

            Ellipse(
                pos=(sx + sw * 0.05, sy - 2),
                size=(sw * 0.9, sh * 0.25)
            )

            # Выбор кадра анимации
            if self.is_moving:
                frame = int(self.anim_time / 0.12) % 4
            else:
                frame = "idle"

            texture = self.player_textures[
                (self.facing, frame)
            ]

            # Размер спрайта
            sprite_w = sw * 1.65
            sprite_h = sh * 1.65

            # Рисуем PNG
            Color(1, 1, 1, 1)

            Rectangle(
                texture=texture,
                pos=(
                    sx + (sw - sprite_w) / 2,
                    sy - (sprite_h - sh) * 0.15
                ),
                size=(sprite_w, sprite_h)
            )

    # -------------------------------------------------
    # ДВИЖЕНИЕ И СТОЛКНОВЕНИЯ
    # -------------------------------------------------

    def can_move(self, nx, ny):
        grid = LOCATIONS[self.cur_loc]["map"]

        for cx, cy in [
            (nx, ny),
            (nx + self.psize, ny),
            (nx, ny + self.psize),
            (nx + self.psize, ny + self.psize)
        ]:

            c = int(cx // 40)
            map_row = int(cy // 40)

            if (
                0 <= map_row < 12
                and 0 <= c < 20
                and grid[map_row][c] in ("1", "4", "5", "6")
            ):
                return False

        return True

    def update_loop(self, dt):
        if self.state != "WORLD":
            return

        dx = (
            (-self.speed if self.move_dir["left"] else 0)
            + (self.speed if self.move_dir["right"] else 0)
        )

        dy = (
            (-self.speed if self.move_dir["up"] else 0)
            + (self.speed if self.move_dir["down"] else 0)
        )

        if not dx and not dy:
            if self.is_moving:
                self.is_moving = False
                self.anim_time = 0.0
                self.draw_map_canvas()
            return

        if dx < 0:
            self.facing = "left"
        elif dx > 0:
            self.facing = "right"
        elif dy < 0:
            self.facing = "up"
        elif dy > 0:
            self.facing = "down"

        old_px = self.px
        old_py = self.py

        if dx and self.can_move(self.px + dx, self.py):
            self.px += dx

        if dy and self.can_move(self.px, self.py + dy):
            self.py += dy

        moved = self.px != old_px or self.py != old_py

        self.is_moving = moved

        if moved:
            self.anim_time += dt
        else:
            self.anim_time = 0.0

        self.draw_map_canvas()

        exits = LOCATIONS[self.cur_loc]["exits"]

        side = (
            "right" if self.px > 765
            else "left" if self.px < 5
            else "down" if self.py > 445
            else "up" if self.py < 5
            else None
        )

        if side and side in exits:
            self.cur_loc, nx, ny = exits[side]

            if nx is not None:
                self.px = float(nx)

            if ny is not None:
                self.py = float(ny)

            save_progress(self.cur_loc, self.px, self.py)
            self.show_world()
            return

        c = int((self.px + 14) // 40)
        map_row = int((self.py + 14) // 40)

        if not (0 <= map_row < 12 and 0 <= c < 20):
            return

        tile = LOCATIONS[self.cur_loc]["map"][map_row][c]

        if tile == "7":
            play_sfx("door")
            self.move_dir = {k: False for k in self.move_dir}
            self.is_moving = False
            self.show_shop("Добро пожаловать в Магазин!")

        elif tile == "8":
            play_sfx("heal")
            self.move_dir = {k: False for k in self.move_dir}
            self.is_moving = False
            self.show_center("Мутацентр готов к лечению!")

        elif tile == "9":
            play_sfx("pc_beep")
            self.move_dir = {k: False for k in self.move_dir}
            self.is_moving = False
            self.show_pc("ПК-хранилище мутантов")

        elif tile == "B":
            if any(m["hp"] > 0 for m in TEAM):
                self.move_dir = {k: False for k in self.move_dir}
                self.is_moving = False
                self.start_battle(is_boss=True)

        elif tile == "2":
            self.step_cd += 1

            if self.step_cd >= 30:
                self.step_cd = 0

                if random.random() < 0.12:
                    if any(m["hp"] > 0 for m in TEAM):
                        self.move_dir = {
                            k: False for k in self.move_dir
                        }

                        self.is_moving = False
                        self.start_battle(is_boss=False)

                    else:
                        self.step_cd = 30

        else:
            self.step_cd = 0

    # -------------------------------------------------
    # МАГАЗИН
    # -------------------------------------------------

    def show_shop(self, msg):
        self.state = "SHOP"
        self.clear_ui()

        box = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        top = BoxLayout(size_hint_y=0.15)

        top.add_widget(Label(
            text=f"МАГАЗИН  |  Монеты: {PLAYER_STATS['coins']}",
            font_size="20sp",
            bold=True,
            color=(0.95, 0.77, 0.06, 1)
        ))

        b_ex = Button(
            text="Выйти",
            size_hint_x=0.25,
            background_color=(0.75, 0.22, 0.17, 1)
        )

        b_ex.bind(
            on_release=lambda *a: (
                setattr(self, "px", 206.0),
                setattr(self, "py", 165.0),
                save_progress(self.cur_loc, self.px, self.py),
                self.show_world()
            )
        )

        top.add_widget(b_ex)
        box.add_widget(top)

        for i, it in enumerate(INVENTORY):
            b = Button(
                text=(
                    f"{it['name']} (в рюкзаке: {it['count']})"
                    f" — Купить за {it['price']} мон.\n{it['desc']}"
                ),
                font_size="14sp"
            )

            b.bind(
                on_release=lambda inst, idx=i: self.buy_item(idx)
            )

            box.add_widget(b)

        box.add_widget(Label(
            text=msg,
            size_hint_y=0.14,
            color=(0.4, 0.95, 0.55, 1),
            font_size="15sp"
        ))

        self.add_widget(box)

    def buy_item(self, idx):
        it = INVENTORY[idx]

        if PLAYER_STATS["coins"] >= it["price"]:
            play_sfx("coin")
            PLAYER_STATS["coins"] -= it["price"]
            it["count"] += 1
            self.show_shop(f"Куплено: {it['name']}!")
        else:
            play_sfx("click")
            self.show_shop("Недостаточно монет!")

    # -------------------------------------------------
    # МУТАЦЕНТР
    # -------------------------------------------------

    def show_center(self, msg):
        self.state = "CENTER"
        self.clear_ui()

        box = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=10
        )

        top = BoxLayout(size_hint_y=0.15)

        top.add_widget(Label(
            text="МУТАЦЕНТР ЛАГЕРЯ",
            font_size="20sp",
            bold=True,
            color=(0.35, 0.85, 0.55, 1)
        ))

        b_ex = Button(
            text="Выйти",
            size_hint_x=0.25,
            background_color=(0.75, 0.22, 0.17, 1)
        )

        b_ex.bind(
            on_release=lambda *a: (
                setattr(self, "px", 566.0),
                setattr(self, "py", 405.0),
                save_progress(self.cur_loc, self.px, self.py),
                self.show_world()
            )
        )

        top.add_widget(b_ex)
        box.add_widget(top)

        for m in TEAM:
            box.add_widget(Label(
                text=(
                    f"{m['name']} (Ур.{m['lvl']}) — "
                    f"HP: {m['hp']}/{m['max_hp']}"
                ),
                font_size="16sp"
            ))

        b_heal = Button(
            text="ВЫЛЕЧИТЬ ВСЕХ МУТАНТОВ (БЕСПЛАТНО)",
            font_size="17sp",
            bold=True,
            background_color=(0.15, 0.68, 0.38, 1)
        )

        b_heal.bind(
            on_release=lambda *a: (
                play_sfx("heal"),
                [m.update({"hp": m["max_hp"]}) for m in TEAM],
                self.show_center("Все мутанты полностью здоровы!")
            )
        )

        box.add_widget(b_heal)

        box.add_widget(Label(
            text=msg,
            size_hint_y=0.14,
            color=(0.4, 0.95, 0.55, 1)
        ))

        self.add_widget(box)

    # -------------------------------------------------
    # ПК-ХРАНИЛИЩЕ
    # -------------------------------------------------

    def show_pc(self, msg):
        self.state = "PC"
        self.clear_ui()

        box = BoxLayout(
            orientation="vertical",
            padding=20,
            spacing=8
        )

        top = BoxLayout(size_hint_y=0.14)

        top.add_widget(Label(
            text=f"ПК ХРАНИЛИЩЕ (Отряд: {len(TEAM)}/4 | ПК: {len(STORAGE)})",
            font_size="17sp",
            bold=True
        ))

        b_ex = Button(
            text="Выйти",
            size_hint_x=0.22,
            background_color=(0.75, 0.22, 0.17, 1)
        )

        b_ex.bind(
            on_release=lambda *a: (
                setattr(self, "px", 126.0),
                setattr(self, "py", 165.0),
                save_progress(self.cur_loc, self.px, self.py),
                self.show_world()
            )
        )

        top.add_widget(b_ex)
        box.add_widget(top)

        cols = BoxLayout(spacing=12)

        c_team = BoxLayout(
            orientation="vertical",
            spacing=6
        )

        c_team.add_widget(Label(
            text="В отряде (нажми убрать):",
            size_hint_y=0.15,
            color=(0.4, 0.95, 0.55, 1)
        ))

        for i, m in enumerate(TEAM):
            b = Button(
                text=f"{m['name']} Ур.{m['lvl']} ({m['hp']}/{m['max_hp']})"
            )

            b.bind(
                on_release=lambda inst, idx=i: self.pc_to_storage(idx)
            )

            c_team.add_widget(b)

        c_pc = BoxLayout(
            orientation="vertical",
            spacing=6
        )

        c_pc.add_widget(Label(
            text="В ПК (нажми взять):",
            size_hint_y=0.15,
            color=(0.95, 0.77, 0.06, 1)
        ))

        for i, m in enumerate(STORAGE[:4]):
            b = Button(
                text=f"{m['name']} Ур.{m['lvl']} ({m['hp']}/{m['max_hp']})"
            )

            b.bind(
                on_release=lambda inst, idx=i: self.pc_to_team(idx)
            )

            c_pc.add_widget(b)

        cols.add_widget(c_team)
        cols.add_widget(c_pc)
        box.add_widget(cols)

        box.add_widget(Label(
            text=msg,
            size_hint_y=0.12,
            color=(0.95, 0.77, 0.06, 1)
        ))

        self.add_widget(box)

    def pc_to_storage(self, idx):
        play_sfx("pc_beep")

        if len(TEAM) <= 1:
            self.show_pc("Нельзя убрать последнего мутанта!")
            return

        STORAGE.append(TEAM.pop(idx))
        self.show_pc("Перемещено в ПК!")

    def pc_to_team(self, idx):
        play_sfx("pc_beep")

        if len(TEAM) >= 4:
            self.show_pc("В отряде максимум 4 мутанта!")
            return

        TEAM.append(STORAGE.pop(idx))
        self.show_pc("Добавлено в отряд!")

    # -------------------------------------------------
    # РЮКЗАК
    # -------------------------------------------------

    def show_bag(self, tab="ITEMS", msg="Нажми для действия"):
        self.state = "BAG"
        self.clear_ui()

        box = BoxLayout(
            orientation="vertical",
            padding=20,
            spacing=8
        )

        top = BoxLayout(
            size_hint_y=0.15,
            spacing=8
        )

        b1 = Button(
            text="Предметы",
            background_color=(
                (0.24, 0.71, 0.35, 1)
                if tab == "ITEMS"
                else (0.2, 0.25, 0.35, 1)
            )
        )

        b1.bind(
            on_release=lambda *a: self.show_bag("ITEMS")
        )

        b2 = Button(
            text=f"Мутанты ({len(TEAM)})",
            background_color=(
                (0.24, 0.71, 0.35, 1)
                if tab == "TEAM"
                else (0.2, 0.25, 0.35, 1)
            )
        )

        b2.bind(
            on_release=lambda *a: self.show_bag("TEAM")
        )

        b_cl = Button(
            text="Закрыть",
            size_hint_x=0.35,
            background_color=(0.75, 0.22, 0.17, 1)
        )

        b_cl.bind(
            on_release=lambda *a: (
                save_progress(self.cur_loc, self.px, self.py),
                self.show_world()
            )
        )

        top.add_widget(b1)
        top.add_widget(b2)
        top.add_widget(b_cl)
        box.add_widget(top)

        if tab == "ITEMS":
            for i, it in enumerate(INVENTORY):
                b = Button(
                    text=f"{it['name']} (x{it['count']}) — {it['desc']}",
                    font_size="14sp"
                )

                b.bind(
                    on_release=lambda inst, idx=i: self.bag_use(idx)
                )

                box.add_widget(b)

        else:
            for i, m in enumerate(TEAM):
                tag = (
                    " [АКТИВЕН]"
                    if i == 0
                    else " (Нажми выбрать)"
                )

                b = Button(
                    text=(
                        f"{m['name']} Ур.{m['lvl']}{tag} — "
                        f"HP: {m['hp']}/{m['max_hp']}"
                    ),
                    font_size="14sp"
                )

                b.bind(
                    on_release=lambda inst, idx=i: (
                        play_sfx("click"),
                        TEAM.insert(0, TEAM.pop(idx)),
                        self.show_bag(
                            "TEAM",
                            f"Выбран {TEAM[0]['name']}!"
                        )
                    )
                )

                box.add_widget(b)

        box.add_widget(Label(
            text=msg,
            size_hint_y=0.13,
            color=(0.95, 0.77, 0.06, 1)
        ))

        self.add_widget(box)

    def bag_use(self, idx):
        it = INVENTORY[idx]

        if it["count"] <= 0:
            self.show_bag("ITEMS", "Предмет закончился!")
            return

        if it["type"] == "heal":

            if TEAM[0]["hp"] >= TEAM[0]["max_hp"]:
                self.show_bag("ITEMS", "Мутант уже здоров!")
                return

            play_sfx("heal")

            it["count"] -= 1

            TEAM[0]["hp"] = min(
                TEAM[0]["max_hp"],
                TEAM[0]["hp"] + 30
            )

            self.show_bag(
                "ITEMS",
                f"{TEAM[0]['name']} вылечен до {TEAM[0]['hp']} HP!"
            )

        else:
            self.show_bag(
                "ITEMS",
                "Используется в бою или пустошах!"
            )

    # -------------------------------------------------
    # СПРАЙТЫ МУТАНТОВ
    # -------------------------------------------------

    def draw_mutant_sprite(self, m, cx, cy, rad, is_player=False):
        Color(0, 0, 0, 0.35)

        Ellipse(
            pos=(cx - rad * 1.15, cy - rad * 1.08),
            size=(rad * 2.3, rad * 0.55)
        )

        Color(*m["color"])

        Ellipse(
            pos=(cx - rad, cy - rad * 0.85),
            size=(rad * 2, rad * 1.85)
        )

        Color(1, 1, 1, 0.16)

        Ellipse(
            pos=(cx - rad * 0.55, cy + rad * 0.05),
            size=(rad * 0.95, rad * 0.65)
        )

        Color(*m["color"])

        Triangle(points=[
            cx - rad * 0.75, cy + rad * 0.65,
            cx - rad * 0.95, cy + rad * 1.28,
            cx - rad * 0.25, cy + rad * 0.85
        ])

        Triangle(points=[
            cx + rad * 0.75, cy + rad * 0.65,
            cx + rad * 0.95, cy + rad * 1.28,
            cx + rad * 0.25, cy + rad * 0.85
        ])

        if m["type"] == "Электро":
            Color(1.0, 0.95, 0.25, 1)

            Line(
                points=[
                    cx - rad * 1.25, cy + rad * 0.2,
                    cx - rad * 0.95, cy + rad * 0.45,
                    cx - rad * 1.15, cy + rad * 0.7
                ],
                width=2.0
            )

            Line(
                points=[
                    cx + rad * 1.25, cy + rad * 0.2,
                    cx + rad * 0.95, cy + rad * 0.45,
                    cx + rad * 1.15, cy + rad * 0.7
                ],
                width=2.0
            )

        ex = cx + rad * 0.28 if is_player else cx - rad * 0.42

        Color(1, 1, 1, 1)

        Ellipse(
            pos=(ex - 11, cy + rad * 0.12),
            size=(14, 14)
        )

        Ellipse(
            pos=(ex + 11, cy + rad * 0.12),
            size=(14, 14)
        )

        Color(0.08, 0.08, 0.1, 1)

        px_off = -7 if is_player else -10

        Ellipse(
            pos=(ex + px_off, cy + rad * 0.16),
            size=(7, 7)
        )

        Ellipse(
            pos=(ex + px_off + 22, cy + rad * 0.16),
            size=(7, 7)
        )

    def draw_hp_bar(self, x, y, w, h, hp, max_hp):
        Color(0.18, 0.22, 0.28, 1)

        Rectangle(
            pos=(x, y),
            size=(w, h)
        )

        ratio = max(
            0.0,
            min(1.0, hp / float(max_hp))
        )

        col = (
            (0.2, 0.85, 0.4, 1)
            if ratio > 0.5
            else (
                (0.95, 0.75, 0.1, 1)
                if ratio > 0.25
                else (0.9, 0.22, 0.2, 1)
            )
        )

        Color(*col)

        Rectangle(
            pos=(x + 2, y + 2),
            size=((w - 4) * ratio, h - 4)
        )

    # -------------------------------------------------
    # БОИ
    # -------------------------------------------------

    def start_battle(self, is_boss=False):
        self.state = "BATTLE"
        self.is_moving = False

        start_bgm()

        self.is_boss = is_boss

        if is_boss:
            play_sfx("boss")

            self.enemy = {
                "name": "ТИТАН ПУСТОШЕЙ",
                "lvl": 12,
                "hp": 140,
                "max_hp": 140,
                "type": "Босс",
                "color": (0.56, 0.27, 0.68, 1),
                "moves": ["Землетрясение", "Ядерный рев"]
            }

            self.b_log = "БОСС: ТИТАН ПУСТОШЕЙ преградил путь!"

        else:
            play_sfx("hit")

            self.enemy = dict(
                random.choice(
                    WILD_POOL.get(
                        self.cur_loc,
                        WILD_POOL["camp"]
                    )
                )
            )

            self.b_log = (
                f"Дикий {self.enemy['name']} "
                f"(Ур.{self.enemy['lvl']}) напал!"
            )

        self.fighter = next(
            (m for m in TEAM if m["hp"] > 0),
            TEAM[0]
        )

        self.st = {
            "p": {"stun": 0, "dot": 0, "dot_dmg": 0},
            "e": {"stun": 0, "dot": 0, "dot_dmg": 0}
        }

        self.b_lock = False
        self.draw_battle()

    def draw_battle(self):
        self.clear_ui()

        w, h = Window.size

        with self.canvas.before:
            Color(0.09, 0.14, 0.19, 1)
            Rectangle(pos=(0, 0), size=Window.size)

            Color(0.15, 0.24, 0.28, 1)
            Rectangle(pos=(0, 0), size=(w, h * 0.48))

            self.draw_mutant_sprite(
                self.enemy,
                w * 0.73,
                h * 0.60,
                56 if self.is_boss else 44,
                is_player=False
            )

            self.draw_mutant_sprite(
                self.fighter,
                w * 0.24,
                h * 0.44,
                48,
                is_player=True
            )

            self.draw_hp_bar(
                w * 0.28,
                h * 0.81,
                w * 0.28,
                14,
                self.fighter["hp"],
                self.fighter["max_hp"]
            )

            self.draw_hp_bar(
                w * 0.66,
                h * 0.81,
                w * 0.28,
                14,
                self.enemy["hp"],
                self.enemy["max_hp"]
            )

        box = BoxLayout(
            orientation="vertical",
            padding=15,
            spacing=8
        )

        top = BoxLayout(
            size_hint_y=0.22,
            spacing=10
        )

        b_run = Button(
            text="Сбежать",
            size_hint_x=0.25,
            background_color=(0.25, 0.32, 0.4, 1)
        )

        b_run.bind(
            on_release=lambda *a: self.finish_battle()
        )

        st_p = (
            (" [ШОК]" if self.st["p"]["stun"] else "")
            + (
                f" [ЯД:{self.st['p']['dot']}]"
                if self.st["p"]["dot"]
                else ""
            )
        )

        st_e = (
            (" [ШОК]" if self.st["e"]["stun"] else "")
            + (
                f" [ЯД:{self.st['e']['dot']}]"
                if self.st["e"]["dot"]
                else ""
            )
        )

        top.add_widget(b_run)

        top.add_widget(Label(
            text=(
                f"[b]{self.fighter['name']}[/b] "
                f"Ур.{self.fighter['lvl']}{st_p}\n"
                f"HP: {self.fighter['hp']}/{self.fighter['max_hp']}"
            ),
            markup=True,
            font_size="15sp"
        ))

        top.add_widget(Label(
            text=(
                f"[b]{self.enemy['name']}[/b] "
                f"Ур.{self.enemy['lvl']}{st_e}\n"
                f"HP: {self.enemy['hp']}/{self.enemy['max_hp']}"
            ),
            markup=True,
            font_size="15sp",
            color=(1, 0.6, 0.6, 1)
        ))

        box.add_widget(top)
        box.add_widget(Widget())

        box.add_widget(Label(
            text=self.b_log,
            size_hint_y=0.14,
            font_size="15sp",
            bold=True,
            color=(0.98, 0.80, 0.12, 1)
        ))

        acts = BoxLayout(
            size_hint_y=0.22,
            spacing=8
        )

        balls = next(
            (i["count"] for i in INVENTORY if i["type"] == "ball"),
            0
        )

        heals = next(
            (i["count"] for i in INVENTORY if i["type"] == "heal"),
            0
        )

        actions = [
            (
                self.fighter["moves"][0],
                (0.75, 0.22, 0.17, 1),
                lambda *a: self.b_attack(0)
            ),
            (
                self.fighter["moves"][1],
                (0.83, 0.33, 0.0, 1),
                lambda *a: self.b_attack(1)
            ),
            (
                f"Капсула ({balls})",
                (0.15, 0.68, 0.38, 1),
                self.b_catch
            ),
            (
                f"Аптечка ({heals})",
                (0.16, 0.5, 0.73, 1),
                self.b_heal
            )
        ]

        for txt, col, fn in actions:
            btn = Button(
                text=txt,
                font_size="15sp",
                bold=True,
                background_color=col
            )

            btn.bind(on_release=fn)
            acts.add_widget(btn)

        box.add_widget(acts)
        self.add_widget(box)

    def calc_skill(self, mv, atk, tst):
        base = random.randint(5, 9) + atk["lvl"]

        if mv == "Разряд":
            play_sfx("shock")
            d = max(2, base // 2)

            if random.random() < 0.35:
                tst["stun"] = 1
                return d, f"(-{d} HP) и ВРАГ ОГЛУШЕН (35%)!"

            return d, f"(-{d} HP, без оглушения)."

        if mv == "Споры":
            play_sfx("hit")
            d = max(2, base // 3)

            tst["dot"] = 3
            tst["dot_dmg"] = max(3, atk["lvl"] + 1)

            return d, f"(-{d} HP) и яд спор на 3 раунда!"

        if mv == "Пламя":
            play_sfx("hit")
            d = base + 2

            tst["dot"] = 2
            tst["dot_dmg"] = max(3, atk["lvl"])

            return d, f"(-{d} HP) и ожог на 2 раунда!"

        play_sfx("hit")
        return base, f"(-{base} HP)!"

    def b_attack(self, idx):
        if self.b_lock:
            return

        self.b_lock = True

        mv = self.fighter["moves"][idx]

        d, desc = self.calc_skill(
            mv,
            self.fighter,
            self.st["e"]
        )

        self.enemy["hp"] = max(
            0,
            self.enemy["hp"] - d
        )

        self.b_log = f"{self.fighter['name']}: {mv} {desc}"

        self.draw_battle()

        if self.enemy["hp"] == 0:
            self.b_win()
        else:
            Clock.schedule_once(self.b_enemy_turn, 0.9)

    def b_enemy_turn(self, dt):
        if self.st["e"]["stun"] > 0:
            self.st["e"]["stun"] = 0

            self.b_log = (
                f"{self.enemy['name']} в шоке и пропускает ход!"
            )

            self.draw_battle()
            Clock.schedule_once(self.b_round_dot, 0.9)
            return

        mv = random.choice(self.enemy["moves"])

        d, desc = self.calc_skill(
            mv,
            self.enemy,
            self.st["p"]
        )

        d = max(1, d - self.fighter["lvl"] // 3)

        self.fighter["hp"] = max(
            0,
            self.fighter["hp"] - d
        )

        self.b_log = f"{self.enemy['name']}: {mv} {desc}"

        self.draw_battle()

        if self.fighter["hp"] == 0:
            self.b_faint()
        else:
            Clock.schedule_once(self.b_round_dot, 0.9)

    def b_round_dot(self, dt):
        msgs = []

        if self.st["e"]["dot"] > 0:
            d = self.st["e"]["dot_dmg"]

            self.enemy["hp"] = max(
                0,
                self.enemy["hp"] - d
            )

            self.st["e"]["dot"] -= 1

            msgs.append(
                f"{self.enemy['name']} -{d} HP от спор"
            )

        if (
            self.st["p"]["dot"] > 0
            and self.enemy["hp"] > 0
        ):
            d = self.st["p"]["dot_dmg"]

            self.fighter["hp"] = max(
                0,
                self.fighter["hp"] - d
            )

            self.st["p"]["dot"] -= 1

            msgs.append(
                f"{self.fighter['name']} -{d} HP от яда"
            )

        if msgs:
            self.b_log = " | ".join(msgs) + "!"
            self.draw_battle()

            if self.enemy["hp"] == 0:
                Clock.schedule_once(
                    lambda d: self.b_win(),
                    0.9
                )
                return

            if self.fighter["hp"] == 0:
                Clock.schedule_once(
                    lambda d: self.b_faint(),
                    0.9
                )
                return

        self.b_lock = False

    def b_win(self):
        play_sfx("catch")

        self.fighter["lvl"] += 1
        self.fighter["max_hp"] += 5

        self.fighter["hp"] = min(
            self.fighter["max_hp"],
            self.fighter["hp"] + 5
        )

        rew = 500 if self.is_boss else self.enemy["lvl"] * 10

        PLAYER_STATS["coins"] += rew

        if self.is_boss:
            for it in INVENTORY:
                if it["type"] == "ball":
                    it["count"] += 3

        self.b_log = (
            f"Победа! Ур.{self.fighter['lvl']} и +{rew} монет!"
        )

        self.draw_battle()

        Clock.schedule_once(
            lambda d: self.finish_battle(),
            1.3
        )

    def b_faint(self):
        nxt = next(
            (m for m in TEAM if m["hp"] > 0),
            None
        )

        if nxt:
            self.fighter = nxt

            self.st["p"] = {
                "stun": 0,
                "dot": 0,
                "dot_dmg": 0
            }

            self.b_log = (
                f"В бой выходит {self.fighter['name']}!"
            )

            self.b_lock = False
            self.draw_battle()

        else:
            self.b_log = (
                "Все мутанты повержены! Ты проиграл!"
            )

            self.draw_battle()

            Clock.schedule_once(
                lambda d: self.finish_battle(),
                1.4
            )

    def b_catch(self, *args):
        if self.b_lock:
            return

        if self.is_boss:
            self.b_log = "Босса нельзя поймать в капсулу!"
            self.draw_battle()
            return

        bi = next(
            (i for i in INVENTORY if i["type"] == "ball"),
            None
        )

        if not bi or bi["count"] <= 0:
            self.b_log = "Капсулы закончились!"
            self.draw_battle()
            return

        self.b_lock = True
        bi["count"] -= 1

        chance = (
            0.25
            + (1.0 - self.enemy["hp"] / self.enemy["max_hp"]) * 0.65
        )

        if random.random() < chance:
            play_sfx("catch")

            c = dict(self.enemy)
            c["hp"] = c["max_hp"]

            if len(TEAM) < 4:
                TEAM.append(c)

                self.b_log = (
                    f"УРА! {c['name']} пойман в команду!"
                )

            else:
                STORAGE.append(c)

                self.b_log = (
                    f"{c['name']} пойман и отправлен в ПК!"
                )

            self.draw_battle()

            Clock.schedule_once(
                lambda d: self.finish_battle(),
                1.4
            )

        else:
            self.b_log = (
                f"{self.enemy['name']} вырвался!"
            )

            self.draw_battle()

            Clock.schedule_once(
                self.b_enemy_turn,
                0.9
            )

    def b_heal(self, *args):
        if self.b_lock:
            return

        hi = next(
            (i for i in INVENTORY if i["type"] == "heal"),
            None
        )

        if not hi or hi["count"] <= 0:
            self.b_log = "Аптечки закончились!"
            self.draw_battle()
            return

        if self.fighter["hp"] >= self.fighter["max_hp"]:
            self.b_log = "Здоровье уже полностью восстановлено!"
            self.draw_battle()
            return

        self.b_lock = True
        hi["count"] -= 1

        play_sfx("heal")

        self.fighter["hp"] = min(
            self.fighter["max_hp"],
            self.fighter["hp"] + 30
        )

        self.b_log = (
            f"Аптечка: HP "
            f"{self.fighter['hp']}/{self.fighter['max_hp']}!"
        )

        self.draw_battle()

        Clock.schedule_once(
            self.b_enemy_turn,
            0.9
        )

    def finish_battle(self):
        stop_bgm()

        self.step_cd = 45

        save_progress(
            self.cur_loc,
            self.px,
            self.py
        )

        self.show_world()


class MutantHunterApp(App):

    def build(self):
        return GameRoot()


if __name__ == "__main__":
    MutantHunterApp().run()
