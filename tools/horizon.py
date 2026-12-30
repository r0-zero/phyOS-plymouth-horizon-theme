# Assets for the "horizon" theme: a neon grid floor running toward a striped
# sun, with the phyOS logo cut out of the sun.
NAME = "horizon"
MAGENTA = hex_rgb("#ff2fd0")
CYAN = hex_rgb("#35e6ff")
GOLD = hex_rgb("#ffd36e")
HOT = hex_rgb("#ff2f8e")
HORIZON = 0.64  # horizon height as a share of the screen
SUN_R = 255


def make(out, logo_path):
    w, h = 1920, 1080
    hy = int(h * HORIZON)
    y = np.arange(h, dtype=np.float32)[:, None]
    sky_t = np.clip(y / hy, 0, 1) ** 2.2
    sky = (np.array((3, 1, 10), np.float32) * (1 - sky_t[..., None])
           + np.array((46, 6, 64), np.float32) * sky_t[..., None])
    floor_t = np.clip((y - hy) / (h - hy), 0, 1) ** 0.6
    floor = (np.array((26, 3, 36), np.float32) * (1 - floor_t[..., None])
             + np.array((2, 0, 6), np.float32) * floor_t[..., None])
    rgb = np.where((y < hy)[..., None], sky, floor) * np.ones((1, w, 1), np.float32)
    # haze band hugging the horizon
    haze = np.exp(-((y - hy) / 38) ** 2)
    rgb += haze[..., None] * np.array((150, 20, 120), np.float32) * 0.45

    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    over = canvas(w, h)
    d = ImageDraw.Draw(over)
    vx, vy = w / 2 * SS, hy * SS
    for i in range(-26, 27):
        xb = (w / 2 + i * 150) * SS
        d.line((vx, vy, vx + (xb - vx) * 1.0, h * SS), fill=MAGENTA + (150,), width=2 * SS)
    # fade the converging lines toward the horizon
    arr = np.asarray(over).astype(np.float32)
    yy = np.arange(h * SS, dtype=np.float32)[:, None]
    fade = np.clip((yy - vy) / ((h * SS - vy) * 0.55), 0, 1) ** 1.4
    arr[..., 3] *= fade
    over = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(over)
    d.line((0, vy, w * SS, vy), fill=CYAN + (200,), width=2 * SS)
    over = finish(glow(over, 4 * SS, 1.1), w, h)
    img.alpha_composite(over)
    rng = np.random.default_rng(11)
    st = ImageDraw.Draw(img)
    for _ in range(170):
        sx, sy = rng.uniform(0, w), rng.uniform(0, hy * 0.85) ** 1.0
        b = int(rng.uniform(60, 200))
        r = rng.uniform(0.6, 1.3)
        st.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(b, b, min(255, b + 40), 255))
    rgbf = np.asarray(img.convert("RGB")).astype(np.float32)
    dither_save_rgb(rgbf, os.path.join(out, "background.png"))

    # sun, clipped at the horizon, with the phyOS logo cut out of it
    R, halo = SUN_R, 70
    sw = 2 * (R + halo)
    sh = R + halo  # the centre sits on the horizon
    cyy = R + halo
    c = canvas(sw, sh)
    yy, xx = np.mgrid[0:sh * SS, 0:sw * SS].astype(np.float32) / SS
    dist = np.sqrt((xx - sw / 2) ** 2 + (yy - cyy) ** 2)
    disc = np.clip(R - dist + 0.5, 0, 1)
    t = np.clip((yy - (cyy - R)) / (R * 1.1), 0, 1)
    col = np.array(GOLD, np.float32) * (1 - t[..., None]) + np.array(HOT, np.float32) * t[..., None]
    # stripes in the lower part, thicker toward the horizon
    top = cyy - R * 0.4
    rel = (yy - top) / (R * 0.4)
    stripes = np.ones_like(yy)
    band = rel > 0
    period = 20.0
    phase = ((yy - top) % period) / period
    thick = np.clip(0.1 + rel * 0.5, 0, 0.65)
    stripes[band & (phase < thick)] = 0
    alpha = disc * stripes
    logo = Image.open(logo_path).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    ls = 132 * SS / max(logo.size)
    logo = logo.resize((round(logo.size[0] * ls), round(logo.size[1] * ls)), Image.LANCZOS)
    la = np.zeros_like(alpha)
    lx = int(sw * SS / 2 - logo.size[0] / 2)
    ly = int((cyy - R * 0.66) * SS - logo.size[1] / 2)
    la[ly:ly + logo.size[1], lx:lx + logo.size[0]] = np.asarray(logo)[..., 3] / 255
    alpha = alpha * (1 - la * 0.88)
    sun = np.zeros((sh * SS, sw * SS, 4), np.float32)
    sun[..., :3] = col
    sun[..., 3] = alpha * 255
    sun = Image.fromarray(sun.astype(np.uint8))
    halo_img = Image.fromarray(np.dstack([
        np.full(alpha.shape, MAGENTA[0], np.uint8), np.full(alpha.shape, MAGENTA[1], np.uint8),
        np.full(alpha.shape, MAGENTA[2], np.uint8), (disc * 150).astype(np.uint8)]))
    halo_img = halo_img.filter(ImageFilter.GaussianBlur(28 * SS))
    c.alpha_composite(halo_img)
    c.alpha_composite(sun)
    # clip at the horizon
    arr = np.asarray(c).copy()
    arr[cyy * SS:, :, 3] = 0
    save(finish(Image.fromarray(arr), sw, sh), os.path.join(out, "sun.png"))

    # one floor line; the script scales its height with distance
    lc = canvas(1920, 12)
    d = ImageDraw.Draw(lc)
    d.rectangle((0, 5 * SS, 1920 * SS, 7 * SS), fill=MAGENTA + (255,))
    save(finish(glow(lc, 3 * SS, 1.4), 1920, 12), os.path.join(out, "floor-line.png"))

    # horizon progress: a hot core fading out to both ends
    pw = 1920
    pc = np.zeros((14, pw, 4), np.float32)
    x = np.linspace(-1, 1, pw)[None, :]
    yv = np.linspace(-1, 1, 14)[:, None]
    pc[..., :3] = np.array((235, 252, 255), np.float32)
    pc[..., 3] = 255 * np.exp(-(yv / 0.22) ** 2) * (1 - np.abs(x) ** 6)
    save(Image.fromarray(pc.astype(np.uint8)), os.path.join(out, "horizon-bar.png"))

    st = canvas(16, 16)
    d = ImageDraw.Draw(st)
    m = 8 * SS
    d.ellipse((m - 2 * SS, m - 2 * SS, m + 2 * SS, m + 2 * SS), fill=(255, 255, 255, 255))
    save(finish(glow(st, 3 * SS, 1.4), 16, 16), os.path.join(out, "star.png"))

    pn = canvas(600, 190)
    d = ImageDraw.Draw(pn)
    d.rounded_rectangle((0, 0, 600 * SS, 190 * SS), radius=18 * SS, fill=(6, 1, 12, 200))
    save(finish(pn.filter(ImageFilter.GaussianBlur(6 * SS)), 600, 190), os.path.join(out, "panel.png"))

    password_assets(out, CYAN, MAGENTA, (8, 2, 16, 225))


TITLE = "phyOS Horizon"
DESCRIPTION = "Neon grid running toward a striped sun with the phyOS logo cut out of it"

SCRIPT = r'''
# phyOS "horizon" Plymouth theme: a neon grid floor running toward a striped
# sun, with the phyOS logo cut out of the sun.

Window.SetBackgroundTopColor(0.012, 0.004, 0.04);
Window.SetBackgroundBottomColor(0.008, 0.0, 0.024);

W = Window.GetWidth();
H = Window.GetHeight();
X0 = Window.GetX();
Y0 = Window.GetY();
u = Math.Min(W / 1920, H / 1080);
cx = X0 + W / 2;
hy = Y0 + H * @HORIZON@;

tc.red = 0.95; tc.green = 0.97; tc.blue = 1.0;
dim.red = 0.95; dim.green = 0.6; dim.blue = 0.9;

fun scaled(name) {
    local.img = Image(name);
    return img.Scale(img.GetWidth() * u, img.GetHeight() * u);
}

bg_image = Image("background.png");
bg = Sprite(bg_image.Scale(W, H));
bg.SetPosition(X0, Y0, -100);

sun_image = scaled("sun.png");
sun = Sprite(sun_image);
sun.SetPosition(cx - sun_image.GetWidth() / 2, hy - sun_image.GetHeight() + 1, 5);

# twinkling stars
STARS = 22;
star_image = scaled("star.png");
for (i = 0; i < STARS; i++) {
    stars[i].sprite = Sprite(star_image);
    local.sx = X0 + Math.Random() * W;
    local.sy = Y0 + Math.Random() * (hy - Y0) * 0.8;
    stars[i].sprite.SetPosition(sx, sy, 1);
    stars[i].phase = Math.Random() * 6.28;
    stars[i].rate = 0.02 + Math.Random() * 0.05;
}

# floor lines moving toward the viewer
LINES = 14;
Z_FAR = 14;
SPEED = 0.0045;
line_image = Image("floor-line.png");
floor_h = Y0 + H - hy;
for (i = 0; i < LINES; i++) {
    lines[i].sprite = Sprite();
    lines[i].sprite.SetZ(2);
}

fun place_lines(t) {
    for (i = 0; i < LINES; i++) {
        local.ph = i / LINES + t * SPEED;
        ph = ph - Math.Int(ph);
        local.z = Z_FAR - ph * (Z_FAR - 1);
        local.y = hy + floor_h / z;
        local.lh = Math.Max(2, Math.Int(12 * u * 2.2 / (z + 1.2)));
        lines[i].sprite.SetImage(line_image.Scale(W, lh));
        lines[i].sprite.SetPosition(X0, y - lh / 2, 2);
        lines[i].sprite.SetOpacity(Math.Min(1, ph * 3) * 0.9);
    }
}
place_lines(0);

# progress: a bright core that spreads along the horizon
bar_image = Image("horizon-bar.png");
bar = Sprite();
bar.SetZ(6);
progress_shown = -1;

fun set_progress(p) {
    if (p < 0.01)
        p = 0.01;
    if (Math.Abs(p - progress_shown) < 0.004)
        return;
    progress_shown = p;
    local.bw = Math.Max(2, W * p);
    local.bh = bar_image.GetHeight() * u;
    bar.SetImage(bar_image.Scale(bw, bh));
    bar.SetPosition(cx - bw / 2, hy - bh / 2, 6);
}
set_progress(0);
if (Plymouth.GetMode() != "boot")
    bar.SetOpacity(0);

prompt_y = hy + 104 * u;
msg_y = hy + 250 * u;
cy = hy;

panel_image = scaled("panel.png");
panel = Sprite(panel_image);
panel.SetPosition(cx - panel_image.GetWidth() / 2, prompt_y - 34 * u, 900);
panel.SetOpacity(0);

fun theme_prompt_active(on) {
    panel.SetOpacity(on);
}

fun progress_callback(duration, progress) {
    set_progress(progress);
}
Plymouth.SetBootProgressFunction(progress_callback);

frame = 0;
fun refresh() {
    frame++;
    for (i = 0; i < STARS; i++)
        stars[i].sprite.SetOpacity(0.25 + 0.75 * (0.5 + 0.5 * Math.Sin(frame * stars[i].rate + stars[i].phase)));
    if (frame % 2)
        return;
    place_lines(frame);
}
Plymouth.SetRefreshFunction(refresh);
'''.replace("@HORIZON@", str(HORIZON))
