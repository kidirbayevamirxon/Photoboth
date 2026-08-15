import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageEnhance, ImageOps, ImageFilter
import subprocess
import threading
import io
import os
import time
from datetime import datetime


# ============================================================
# PHOTObooth
# Canon EOS 650D + gphoto2 + Ubuntu
# ============================================================

SAVE_DIR = os.path.expanduser("~/Pictures/Photobooth")
os.makedirs(SAVE_DIR, exist_ok=True)

# ------------------------------------------------------------
# Asosiy sozlamalar
# ------------------------------------------------------------

DEFAULT_COUNTDOWN = 5
DEFAULT_SHOTS = 4

# True = to'liq ekran
FULLSCREEN = True

# Live View kamera stream
GPHOTO_COMMAND = [
    "gphoto2",
    "--stdout",
    "--capture-movie"
]


# ============================================================
# OYNA
# ============================================================

root = tk.Tk()
root.title("Canon Photobooth")
root.configure(bg="#101010")

if FULLSCREEN:
    root.attributes("-fullscreen", True)


# ============================================================
# GLOBAL O'ZGARUVCHILAR
# ============================================================

capture_process = None
running = True
capturing = False

current_image = None
current_photo = None

photos = []

session_folder = None


# ============================================================
# TANLOVLAR
# ============================================================

layout_var = tk.StringVar(value="2x2")
effect_var = tk.StringVar(value="Original")
shots_var = tk.IntVar(value=4)
countdown_var = tk.IntVar(value=5)


# ============================================================
# VIDEO OYNASI
# ============================================================

video_container = tk.Frame(
    root,
    bg="black"
)

video_container.pack(
    expand=True,
    fill="both"
)

video_label = tk.Label(
    video_container,
    bg="black"
)

video_label.pack(
    expand=True,
    fill="both"
)


# ============================================================
# COUNTDOWN
# ============================================================

countdown_label = tk.Label(
    video_container,
    text="",
    font=("DejaVu Sans", 150, "bold"),
    fg="white",
    bg="#000000"
)

countdown_label.place(
    relx=0.5,
    rely=0.45,
    anchor="center"
)


# ============================================================
# SETTINGS PANEL
# ============================================================

settings = tk.Frame(
    root,
    bg="#151515"
)

settings.pack(
    fill="x",
    side="bottom"
)


# ============================================================
# STATUS
# ============================================================

status_label = tk.Label(
    settings,
    text="TAYYOR",
    font=("DejaVu Sans", 22, "bold"),
    fg="white",
    bg="#151515"
)

status_label.pack(
    pady=(8, 4)
)


# ============================================================
# TANLOV PANELI
# ============================================================

options_frame = tk.Frame(
    settings,
    bg="#151515"
)

options_frame.pack(
    pady=5
)


# ============================================================
# LAYOUT
# ============================================================

tk.Label(
    options_frame,
    text="JOYLANISH:",
    font=("DejaVu Sans", 13, "bold"),
    fg="white",
    bg="#151515"
).grid(
    row=0,
    column=0,
    padx=5
)

layout_box = ttk.Combobox(
    options_frame,
    textvariable=layout_var,
    values=[
        "1 katta",
        "2 vertikal",
        "2x2",
        "4 strip"
    ],
    state="readonly",
    width=15,
    font=("DejaVu Sans", 12)
)

layout_box.grid(
    row=0,
    column=1,
    padx=5
)

layout_box.set("2x2")


# ============================================================
# EFFECT
# ============================================================

tk.Label(
    options_frame,
    text="EFFECT:",
    font=("DejaVu Sans", 13, "bold"),
    fg="white",
    bg="#151515"
).grid(
    row=0,
    column=2,
    padx=(20, 5)
)

effect_box = ttk.Combobox(
    options_frame,
    textvariable=effect_var,
    values=[
        "Original",
        "Black & White",
        "Sepia",
        "Contrast",
        "Warm",
        "Cool",
        "Soft"
    ],
    state="readonly",
    width=16,
    font=("DejaVu Sans", 12)
)

effect_box.grid(
    row=0,
    column=3,
    padx=5
)

effect_box.set("Original")


# ============================================================
# SHOTS
# ============================================================

tk.Label(
    options_frame,
    text="SURATLAR:",
    font=("DejaVu Sans", 13, "bold"),
    fg="white",
    bg="#151515"
).grid(
    row=0,
    column=4,
    padx=(20, 5)
)

shots_box = ttk.Combobox(
    options_frame,
    textvariable=shots_var,
    values=[
        1,
        2,
        4
    ],
    state="readonly",
    width=5,
    font=("DejaVu Sans", 12)
)

shots_box.grid(
    row=0,
    column=5,
    padx=5
)

shots_box.set(4)


# ============================================================
# COUNTDOWN
# ============================================================

tk.Label(
    options_frame,
    text="VAQT:",
    font=("DejaVu Sans", 13, "bold"),
    fg="white",
    bg="#151515"
).grid(
    row=0,
    column=6,
    padx=(20, 5)
)

countdown_box = ttk.Combobox(
    options_frame,
    textvariable=countdown_var,
    values=[
        3,
        5,
        10
    ],
    state="readonly",
    width=5,
    font=("DejaVu Sans", 12)
)

countdown_box.grid(
    row=0,
    column=7,
    padx=5
)

countdown_box.set(5)


# ============================================================
# BUTTON PANEL
# ============================================================

button_frame = tk.Frame(
    settings,
    bg="#151515"
)

button_frame.pack(
    pady=(5, 15)
)


# ============================================================
# START BUTTON
# ============================================================

capture_button = tk.Button(
    button_frame,
    text="📸  SURATGA OLISH",
    font=("DejaVu Sans", 25, "bold"),
    fg="white",
    bg="#e53935",
    activeforeground="white",
    activebackground="#b71c1c",
    relief="flat",
    padx=60,
    pady=15,
    command=lambda: start_session()
)

capture_button.pack(
    side="left",
    padx=10
)


# ============================================================
# YANGI SESSION
# ============================================================

new_button = tk.Button(
    button_frame,
    text="🔄 YANGI",
    font=("DejaVu Sans", 18, "bold"),
    fg="white",
    bg="#333333",
    activebackground="#555555",
    relief="flat",
    padx=25,
    pady=12,
    command=lambda: reset_booth()
)

new_button.pack(
    side="left",
    padx=10
)


# ============================================================
# EFFECT FUNKSIYALARI
# ============================================================

def apply_effect(image):

    effect = effect_var.get()

    image = image.convert("RGB")

    if effect == "Original":
        return image

    if effect == "Black & White":
        return ImageOps.grayscale(image).convert("RGB")

    if effect == "Sepia":

        gray = ImageOps.grayscale(image)

        sepia = ImageOps.colorize(
            gray,
            "#201510",
            "#e6b878"
        )

        return sepia

    if effect == "Contrast":

        return ImageEnhance.Contrast(
            image
        ).enhance(1.6)

    if effect == "Warm":

        r, g, b = image.split()

        r = r.point(
            lambda p: min(255, int(p * 1.10))
        )

        b = b.point(
            lambda p: int(p * 0.88)
        )

        return Image.merge(
            "RGB",
            (r, g, b)
        )

    if effect == "Cool":

        r, g, b = image.split()

        r = r.point(
            lambda p: int(p * 0.88)
        )

        b = b.point(
            lambda p: min(255, int(p * 1.10))
        )

        return Image.merge(
            "RGB",
            (r, g, b)
        )

    if effect == "Soft":

        return image.filter(
            ImageFilter.GaussianBlur(0.6)
        )

    return image


# ============================================================
# LIVE VIEW START
# ============================================================

def start_liveview():

    global capture_process

    if not running:
        return

    if capture_process:
        return

    try:

        capture_process = subprocess.Popen(
            GPHOTO_COMMAND,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0
        )

        threading.Thread(
            target=read_video,
            daemon=True
        ).start()

    except Exception as e:

        print(
            "Live View xato:",
            e
        )


# ============================================================
# MJPEG VIDEO O'QISH
# ============================================================

def read_video():

    global capture_process

    buffer = b""

    while running and capture_process:

        try:

            chunk = capture_process.stdout.read(
                4096
            )

            if not chunk:
                break

            buffer += chunk

            while True:

                start = buffer.find(
                    b"\xff\xd8"
                )

                end = buffer.find(
                    b"\xff\xd9"
                )

                if start == -1 or end == -1:
                    break

                end += 2

                jpg = buffer[start:end]

                buffer = buffer[end:]

                try:

                    image = Image.open(
                        io.BytesIO(jpg)
                    )

                    image.load()

                    root.after(
                        0,
                        show_frame,
                        image.copy()
                    )

                except:
                    pass

        except:
            break


# ============================================================
# LIVE FRAME KO'RSATISH
# ============================================================

def show_frame(image):

    if capturing:
        return

    width = video_label.winfo_width()

    height = video_label.winfo_height()

    if width < 100:
        width = 1200

    if height < 100:
        height = 700

    image.thumbnail(
        (width, height),
        Image.Resampling.LANCZOS
    )

    photo = ImageTk.PhotoImage(
        image
    )

    video_label.configure(
        image=photo
    )

    video_label.image = photo


# ============================================================
# LIVE VIEW STOP
# ============================================================

def stop_liveview():

    global capture_process

    if capture_process:

        process = capture_process

        capture_process = None

        try:

            process.terminate()

            process.wait(
                timeout=2
            )

        except:

            try:
                process.kill()

            except:
                pass


# ============================================================
# COUNTDOWN
# ============================================================

def countdown(number):

    if number > 0:

        countdown_label.config(
            text=str(number)
        )

        status_label.config(
            text="TAYYORLANING..."
        )

        root.after(
            1000,
            lambda: countdown(
                number - 1
            )
        )

    else:

        countdown_label.config(
            text="📸"
        )

        root.after(
            300,
            capture_one_photo
        )


# ============================================================
# SESSION BOSHLASH
# ============================================================

def start_session():

    global capturing
    global photos
    global session_folder

    if capturing:
        return

    capturing = True

    photos = []

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    session_folder = os.path.join(
        SAVE_DIR,
        "session_" + timestamp
    )

    os.makedirs(
        session_folder,
        exist_ok=True
    )

    capture_button.config(
        state="disabled"
    )

    new_button.config(
        state="disabled"
    )

    layout_box.config(
        state="disabled"
    )

    effect_box.config(
        state="disabled"
    )

    shots_box.config(
        state="disabled"
    )

    countdown_box.config(
        state="disabled"
    )

    countdown(
        int(countdown_var.get())
    )


# ============================================================
# BITTA SURAT OLISH
# ============================================================

def capture_one_photo():

    global photos

    number = len(photos) + 1

    countdown_label.config(
        text=""
    )

    status_label.config(
        text=f"📸 {number}/{shots_var.get()} SURAT OLINMOQDA..."
    )

    root.update()

    # Kamera Live View'ni vaqtincha to'xtatish
    stop_liveview()

    time.sleep(0.5)

    filename = (
        f"photo_{number}.jpg"
    )

    filepath = os.path.join(
        session_folder,
        filename
    )

    try:

        result = subprocess.run(
            [
                "gphoto2",
                "--capture-image-and-download",
                "--filename",
                filepath
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode != 0:

            print(
                result.stderr
            )

            raise RuntimeError(
                "Canon surat ola olmadi"
            )

        photos.append(
            filepath
        )

        print(
            "Surat:",
            filepath
        )

    except Exception as e:

        print(
            "SURAT OLISH XATOSI:",
            e
        )

        messagebox.showerror(
            "Xato",
            "Canon surat ola olmadi.\n\n"
            + str(e)
        )

        finish_session()

        return

    if len(photos) < int(shots_var.get()):

        # Keyingi suratdan oldin Live View qaytadi
        start_liveview()

        status_label.config(
            text=f"Keyingi surat: {len(photos)+1}/{shots_var.get()}"
        )

        root.after(
            1000,
            lambda: countdown(
                int(countdown_var.get())
            )
        )

    else:

        make_final_collage()


# ============================================================
# COLLAGE
# ============================================================

def make_final_collage():

    global current_photo

    status_label.config(
        text="🖼️ COLLAGE TAYYORLANMOQDA..."
    )

    root.update()

    try:

        processed = []

        for path in photos:

            image = Image.open(
                path
            ).convert("RGB")

            image = apply_effect(
                image
            )

            processed.append(
                image
            )

        layout = layout_var.get()

        final = create_layout(
            processed,
            layout
        )

        filename = (
            "FINAL_"
            + datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )
            + ".jpg"
        )

        final_path = os.path.join(
            session_folder,
            filename
        )

        final.save(
            final_path,
            "JPEG",
            quality=95,
            subsampling=0
        )

        current_photo = final_path

        show_final_image(
            final
        )

        print(
            "FINAL:",
            final_path
        )

    except Exception as e:

        print(
            "COLLAGE XATOSI:",
            e
        )

        messagebox.showerror(
            "Collage xatosi",
            str(e)
        )

        finish_session()


# ============================================================
# RASMNI TAYYORLASH
# ============================================================

def prepare_image(
    image,
    width,
    height
):

    image = ImageOps.exif_transpose(
        image
    )

    image = image.copy()

    # Crop to exact ratio
    image = ImageOps.fit(
        image,
        (width, height),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5)
    )

    return image


# ============================================================
# LAYOUT YARATISH
# ============================================================

def create_layout(
    images,
    layout
):

    # --------------------------------------------------------
    # 1 TA KATTA
    # --------------------------------------------------------

    if layout == "1 katta":

        W = 1800
        H = 1200

        canvas = Image.new(
            "RGB",
            (W, H),
            "white"
        )

        image = prepare_image(
            images[0],
            W,
            H
        )

        canvas.paste(
            image,
            (0, 0)
        )

        return canvas


    # --------------------------------------------------------
    # 2 VERTIKAL
    # --------------------------------------------------------

    if layout == "2 vertikal":

        W = 1200
        H = 1800

        canvas = Image.new(
            "RGB",
            (W, H),
            "white"
        )

        h = H // 2

        for i in range(
            min(2, len(images))
        ):

            image = prepare_image(
                images[i],
                W,
                h - 20
            )

            y = i * h

            canvas.paste(
                image,
                (0, y + 10)
            )

        return canvas


    # --------------------------------------------------------
    # 2x2
    # --------------------------------------------------------

    if layout == "2x2":

        W = 1800
        H = 1800

        canvas = Image.new(
            "RGB",
            (W, H),
            "white"
        )

        cell_w = W // 2
        cell_h = H // 2

        for i in range(
            min(4, len(images))
        ):

            image = prepare_image(
                images[i],
                cell_w - 20,
                cell_h - 20
            )

            x = (i % 2) * cell_w

            y = (i // 2) * cell_h

            canvas.paste(
                image,
                (
                    x + 10,
                    y + 10
                )
            )

        return canvas


    # --------------------------------------------------------
    # 4 STRIP
    # --------------------------------------------------------

    if layout == "4 strip":

        W = 900
        H = 2400

        canvas = Image.new(
            "RGB",
            (W, H),
            "white"
        )

        cell_h = H // 4

        for i in range(
            min(4, len(images))
        ):

            image = prepare_image(
                images[i],
                W - 40,
                cell_h - 20
            )

            x = 20

            y = i * cell_h + 10

            canvas.paste(
                image,
                (x, y)
            )

        return canvas


    return images[0]


# ============================================================
# FINAL RASMNI KO'RSATISH
# ============================================================

def show_final_image(
    image
):

    global capturing

    # Live View kerak emas
    stop_liveview()

    width = video_label.winfo_width()

    height = video_label.winfo_height()

    if width < 100:
        width = 1200

    if height < 100:
        height = 700

    display = image.copy()

    display.thumbnail(
        (width - 40, height - 40),
        Image.Resampling.LANCZOS
    )

    photo = ImageTk.PhotoImage(
        display
    )

    video_label.configure(
        image=photo
    )

    video_label.image = photo

    countdown_label.config(
        text=""
    )

    status_label.config(
        text="✅ TAYYOR!  YANGI SURAT UCHUN TUGMANI BOSING"
    )

    capturing = False

    capture_button.config(
        state="normal"
    )

    new_button.config(
        state="normal"
    )

    layout_box.config(
        state="readonly"
    )

    effect_box.config(
        state="readonly"
    )

    shots_box.config(
        state="readonly"
    )

    countdown_box.config(
        state="readonly"
    )


# ============================================================
# YANGI BOOTH
# ============================================================

def reset_booth():

    global photos
    global capturing
    global current_photo

    photos = []

    current_photo = None

    capturing = False

    countdown_label.config(
        text=""
    )

    status_label.config(
        text="TAYYOR"
    )

    capture_button.config(
        state="normal"
    )

    new_button.config(
        state="normal"
    )

    layout_box.config(
        state="readonly"
    )

    effect_box.config(
        state="readonly"
    )

    shots_box.config(
        state="readonly"
    )

    countdown_box.config(
        state="readonly"
    )

    video_label.configure(
        image=""
    )

    video_label.image = None

    start_liveview()


# ============================================================
# SESSION TUGASHI
# ============================================================

def finish_session():

    global capturing

    capturing = False

    capture_button.config(
        state="normal"
    )

    new_button.config(
        state="normal"
    )

    layout_box.config(
        state="readonly"
    )

    effect_box.config(
        state="readonly"
    )

    shots_box.config(
        state="readonly"
    )

    countdown_box.config(
        state="readonly"
    )

    start_liveview()


# ============================================================
# KLAVIATURA
# ============================================================

def key_press(event):

    if event.keysym == "space":

        if not capturing:
            start_session()

    elif event.keysym == "Escape":

        root.attributes(
            "-fullscreen",
            False
        )


root.bind(
    "<Key>",
    key_press
)


# ============================================================
# YOPISH
# ============================================================

def close_program():

    global running

    running = False

    stop_liveview()

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_program
)


# ============================================================
# START
# ============================================================

start_liveview()

root.mainloop()
