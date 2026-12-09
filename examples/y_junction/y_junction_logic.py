# manim-verify example. Copy of utube_assets/scripts/y_junction_logic.py; changes vs the original:
#  VerifiedScene base, name= on 3 mobjects, MAX_SHIFT_FRAMES constant (fixes the 169.7 deg sweep), probes,
#  and BLACK colour on the table + A/B labels (they were white on white = invisible; found by the contrast lint).
from manim import *
from manim_verify import VerifiedScene
import numpy as np
import matplotlib.cm as cm

# =============================================================================
# CONFIG
# =============================================================================
config.frame_width = 16
config.frame_height = 9
config.pixel_width = 1280
config.pixel_height = 720
config.background_color = WHITE

# =============================================================================
# FDTD PARAMETERS (from step3/step4)
# =============================================================================
DX = 5e-5
C = 1500.0
FREQ = 1.0e6
LAMBDA = C / FREQ
CFL = 0.5
DT = CFL * DX / (C * np.sqrt(2))
coef = (C * DT / DX) ** 2
LAMBDA_CELLS = int(round(LAMBDA / DX))
W_CHANNEL = int(round(0.3 * LAMBDA_CELLS))
NX, NY = 250, 200
L_SECTION = NX // 3
X_BEND = L_SECTION
X_MERGE = 2 * L_SECTION
Y_MERGE = NY // 2
Y_OFFSET = L_SECTION * np.tan(np.deg2rad(30))
Y_INLET_A = Y_MERGE + Y_OFFSET
Y_INLET_B = Y_MERGE - Y_OFFSET
SRC_AMP = 1.0
STEPS_PER_PERIOD = int(round(1.0 / FREQ / DT))
# phase sweep shifts B by 0..this many snapshot frames = exactly half a drive period (180 deg).
# (was a hard-coded 5.0 frames, which is only 169.7 deg because STEPS_PER_PERIOD rounds to 85 and snapshots are 8 steps apart)
MAX_SHIFT_FRAMES = 0.5 / (FREQ * DT) / (STEPS_PER_PERIOD // 10)

# =============================================================================
# FDTD FUNCTIONS
# =============================================================================
def point_segment_distance(px, py, x1, y1, x2, y2):
    dx_seg = x2 - x1
    dy_seg = y2 - y1
    if dx_seg == 0 and dy_seg == 0:
        return np.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx_seg + (py - y1) * dy_seg) / (dx_seg**2 + dy_seg**2)))
    proj_x = x1 + t * dx_seg
    proj_y = y1 + t * dy_seg
    return np.hypot(px - proj_x, py - proj_y)


def build_y_junction_mask():
    mask = np.ones((NX, NY), dtype=int)
    segments = [
        (0, Y_INLET_A, X_BEND, Y_INLET_A),
        (X_BEND, Y_INLET_A, X_MERGE, Y_MERGE),
        (0, Y_INLET_B, X_BEND, Y_INLET_B),
        (X_BEND, Y_INLET_B, X_MERGE, Y_MERGE),
        (X_MERGE, Y_MERGE, NX - 1, Y_MERGE),
    ]
    for i in range(NX):
        for j in range(NY):
            d_min = min(point_segment_distance(i, j, *seg) for seg in segments)
            if d_min < W_CHANNEL / 2:
                mask[i, j] = 0
    return mask


def compute_laplacian(p, mask):
    left = np.zeros_like(p)
    left[1:, :] = p[:-1, :]
    wall_left = np.zeros_like(mask, dtype=bool)
    wall_left[1:, :] = (mask[:-1, :] == 1)
    left[wall_left] = p[wall_left]
    left[0, :] = np.where(mask[0, :] == 1, p[0, :], left[0, :])

    right = np.zeros_like(p)
    right[:-1, :] = p[1:, :]
    wall_right = np.zeros_like(mask, dtype=bool)
    wall_right[:-1, :] = (mask[1:, :] == 1)
    right[wall_right] = p[wall_right]
    right[-1, :] = np.where(mask[-1, :] == 1, p[-1, :], right[-1, :])

    bottom = np.zeros_like(p)
    bottom[:, 1:] = p[:, :-1]
    wall_bottom = np.zeros_like(mask, dtype=bool)
    wall_bottom[:, 1:] = (mask[:, :-1] == 1)
    bottom[wall_bottom] = p[wall_bottom]
    bottom[:, 0] = np.where(mask[:, 0] == 1, p[:, 0], bottom[:, 0])

    top = np.zeros_like(p)
    top[:, :-1] = p[:, 1:]
    wall_top = np.zeros_like(mask, dtype=bool)
    wall_top[:, :-1] = (mask[:, 1:] == 1)
    top[wall_top] = p[wall_top]
    top[:, -1] = np.where(mask[:, -1] == 1, p[:, -1], top[:, -1])

    return left + right + bottom + top - 4 * p


def run_fdtd_single_source(active_src, n_steps, snapshot_interval):
    """Run FDTD with only one active source.
    active_src: 'A' or 'B'
    Returns array of shape (n_frames, NX, NY)
    """
    p_prev = np.zeros((NX, NY))
    p_curr = np.zeros((NX, NY))
    p_next = np.zeros((NX, NY))
    srcA = (0, int(round(Y_INLET_A)))
    srcB = (0, int(round(Y_INLET_B)))
    frames = []

    for n in range(n_steps):
        t = n * DT
        if active_src == 'A':
            p_curr[srcA] = SRC_AMP * np.sin(2 * np.pi * FREQ * t)
        else:
            p_curr[srcB] = SRC_AMP * np.sin(2 * np.pi * FREQ * t)

        laplacian = compute_laplacian(p_curr, bc_mask)
        p_next[:] = 2 * p_curr - p_prev + coef * laplacian
        p_next[bc_mask == 1] = p_curr[bc_mask == 1]
        p_prev, p_curr, p_next = p_curr, p_next, p_prev

        if n >= n_steps - 3 * STEPS_PER_PERIOD and n % snapshot_interval == 0:
            frames.append(p_curr.copy())

    return np.array(frames)


# =============================================================================
# VISUALIZATION HELPERS
# =============================================================================
def pressure_to_rgba(field, mask, vmin, vmax):
    """Convert pressure field (NX, NY) to RGBA image (NY, NX, 4)."""
    normalized = np.clip((field - vmin) / (vmax - vmin), 0, 1)
    rgba = cm.RdBu_r(normalized)  # (NX, NY, 4)
    rgba = (rgba * 255).astype(np.uint8)
    # Transpose to image coordinates (y, x)
    rgba = rgba.transpose(1, 0, 2)
    mask_img = mask.transpose(1, 0)
    # Walls to white
    rgba[mask_img == 1] = [255, 255, 255, 255]
    return rgba


def interpolate_frame(frames, offset):
    """Linear interpolation between frames."""
    n = len(frames)
    i0 = int(offset) % n
    i1 = (i0 + 1) % n
    alpha = offset - int(offset)
    return (1 - alpha) * frames[i0] + alpha * frames[i1]


# Build geometry mask (global, used by FDTD)
bc_mask = build_y_junction_mask()


# =============================================================================
# MANIM SCENE
# =============================================================================
class YJunctionLogicGate(VerifiedScene):
    def construct(self):
        # =====================================================================
        # 1. PRECOMPUTE FDTD FRAMES
        # =====================================================================
        print("Running FDTD precomputations...")
        warmup_steps = 15 * STEPS_PER_PERIOD
        capture_steps = 3 * STEPS_PER_PERIOD
        snapshot_interval = STEPS_PER_PERIOD // 10  # 10 fps for 3 periods = 30 frames

        frames_A = run_fdtd_single_source('A', warmup_steps + capture_steps, snapshot_interval)
        frames_B = run_fdtd_single_source('B', warmup_steps + capture_steps, snapshot_interval)

        # Keep only last 30 frames (should already be 30, but trim just in case)
        frames_A = frames_A[-30:]
        frames_B = frames_B[-30:]

        # Generate "both waves in phase" frames
        frames_both = [frames_A[i] + frames_B[i] for i in range(len(frames_A))]

        # Generate phase sweep frames (60 frames, 6 seconds at 10 fps)
        n_sweep = 60
        frames_sweep = []
        for i in range(n_sweep):
            t_idx = i % len(frames_A)
            phase_offset = (i / (n_sweep - 1)) * MAX_SHIFT_FRAMES  # 0 to 5 frame shifts = 0° to 180°
            p_A = frames_A[t_idx]
            p_B = interpolate_frame(frames_B, t_idx + phase_offset)
            frames_sweep.append(p_A + p_B)

        # Global vmax for consistent colormap
        all_fields = list(frames_A) + list(frames_B) + frames_both + frames_sweep
        vmax = max(np.abs(f).max() for f in all_fields)
        print(f"Global vmax = {vmax:.4f}")

        # Convert all frames to RGBA
        print("Converting frames to images...")
        imgs_A = [pressure_to_rgba(f, bc_mask, -vmax, vmax) for f in frames_A]
        imgs_both = [pressure_to_rgba(f, bc_mask, -vmax, vmax) for f in frames_both]
        imgs_sweep = [pressure_to_rgba(f, bc_mask, -vmax, vmax) for f in frames_sweep]

        # =====================================================================
        # 2. BUILD SCENE ELEMENTS
        # =====================================================================

        # --- Truth Table ---
        table_data = [
            ["1", "0", "—", "0"],
            ["0", "1", "—", "0"],
            ["1", "1", "0°", "1"],
            ["1", "1", "180°", "0"],
        ]
        table = Table(
            table_data,
            col_labels=[Text("A", font_size=22), Text("B", font_size=22),
                        Text("φ", font_size=22), Text("Output", font_size=22)],
            include_outer_lines=True,
            line_config={"stroke_width": 1},
        )
        table.scale(0.8)
        table.set_color(BLACK)  # manim-verify: default white text/lines were invisible on the WHITE background

        # Row highlights (initially hidden)
        rows = table.get_rows()
        highlight_1 = SurroundingRectangle(rows[1], color=YELLOW, buff=0.05, stroke_width=2)
        highlight_2 = SurroundingRectangle(rows[2], color=YELLOW, buff=0.05, stroke_width=2)
        highlight_3 = SurroundingRectangle(rows[3], color=YELLOW, buff=0.05, stroke_width=2)
        highlight_4 = SurroundingRectangle(rows[4], color=YELLOW, buff=0.05, stroke_width=2)

        # --- Channel Geometry (walls as black lines) ---
        h = W_CHANNEL / 2
        scale_x = 10.0 / NX  # image width = 10 Manim units
        scale_y = 8.0 / NY   # image height = 8 Manim units

        def to_manim(px, py):
            return np.array([-5 + px * scale_x, -4 + py * scale_y, 0])

        # Compute wall endpoints
        n_ang = np.array([0.5, 0.866])  # normal for top angled segment
        n_ang_b = np.array([-0.5, 0.866])  # normal for bottom angled segment

        wall_lines = VGroup()

        # Top inlet horizontal
        wall_lines.add(Line(to_manim(0, Y_INLET_A + h), to_manim(X_BEND, Y_INLET_A + h), name="wall_top_inlet", color=BLACK, stroke_width=1.5))
        wall_lines.add(Line(to_manim(0, Y_INLET_A - h), to_manim(X_BEND, Y_INLET_A - h), color=BLACK, stroke_width=1.5))

        # Bottom inlet horizontal
        wall_lines.add(Line(to_manim(0, Y_INLET_B + h), to_manim(X_BEND, Y_INLET_B + h), color=BLACK, stroke_width=1.5))
        wall_lines.add(Line(to_manim(0, Y_INLET_B - h), to_manim(X_BEND, Y_INLET_B - h), color=BLACK, stroke_width=1.5))

        # Top angled
        p1 = np.array([X_BEND, Y_INLET_A])
        p2 = np.array([X_MERGE, Y_MERGE])
        wall_lines.add(Line(to_manim(*(p1 + h * n_ang)), to_manim(*(p2 + h * n_ang)), name="wall_top_angled", color=BLACK, stroke_width=1.5))
        wall_lines.add(Line(to_manim(*(p1 - h * n_ang)), to_manim(*(p2 - h * n_ang)), color=BLACK, stroke_width=1.5))

        # Bottom angled
        p1b = np.array([X_BEND, Y_INLET_B])
        p2b = np.array([X_MERGE, Y_MERGE])
        wall_lines.add(Line(to_manim(*(p1b + h * n_ang_b)), to_manim(*(p2b + h * n_ang_b)), color=BLACK, stroke_width=1.5))
        wall_lines.add(Line(to_manim(*(p1b - h * n_ang_b)), to_manim(*(p2b - h * n_ang_b)), color=BLACK, stroke_width=1.5))

        # Outlet
        wall_lines.add(Line(to_manim(X_MERGE, Y_MERGE + h), to_manim(NX, Y_MERGE + h), color=BLACK, stroke_width=1.5))
        wall_lines.add(Line(to_manim(X_MERGE, Y_MERGE - h), to_manim(NX, Y_MERGE - h), color=BLACK, stroke_width=1.5))

        # --- Wavefield ImageMobject ---
        wave_img = ImageMobject(imgs_A[0])
        wave_img.scale_to_fit_width(10)
        wave_img.move_to(ORIGIN)

        # Source indicators
        srcA_pos = to_manim(2, Y_INLET_A)
        srcB_pos = to_manim(2, Y_INLET_B)
        dot_A = Dot(srcA_pos, color=RED, radius=0.08)
        dot_B = Dot(srcB_pos, color=BLUE, radius=0.08)
        label_A = Text("A", font_size=16, color=BLACK).next_to(dot_A, UP, buff=0.05)
        label_B = Text("B", font_size=16, color=BLACK).next_to(dot_B, DOWN, buff=0.05)

        # --- manim-verify probes ---
        fluid_out = (bc_mask == 0) & (np.arange(NX)[:, None] >= X_MERGE + 10)

        def _rms(f):
            return float(np.sqrt(np.mean(f[fluid_out] ** 2)))

        def _amp(off):  # peak outlet RMS over time for B shifted by `off` frames (t range chosen so the frame index never wraps)
            return max(_rms(frames_A[t] + interpolate_frame(frames_B, t + off)) for t in range(24))

        def _amp_curve_dev():
            """max |measured amplitude ratio - |cos(phi/2)|| over the sweep, phi = phase the sweep really applies"""
            a0, dev = _amp(0.0), 0.0
            for off in np.linspace(0, MAX_SHIFT_FRAMES, 11):
                phi = off * snapshot_interval * DT * FREQ * 2 * np.pi
                dev = max(dev, abs(_amp(off) / a0 - abs(np.cos(phi / 2))))
            return dev

        self.probe("amp_curve_dev", _amp_curve_dev)
        self.probe("amp_end_ratio", lambda: _amp(MAX_SHIFT_FRAMES) / _amp(0.0))
        self.probe("applied_phase_end", lambda: MAX_SHIFT_FRAMES * snapshot_interval * DT * FREQ * 360.0)

        # =====================================================================
        # 3. ANIMATE
        # =====================================================================

        # --- Show truth table centered ---
        self.play(FadeIn(table))
        self.wait(0.5)

        # Highlight row: A=1, B=0
        self.play(Create(highlight_1))
        self.wait(0.5)

        # --- Shrink table to corner ---
        self.play(
            table.animate.scale(0.5).to_corner(UR, buff=0.3),
            highlight_1.animate.scale(0.5).to_corner(UR, buff=0.3),
            run_time=0.8
        )
        # Adjust highlight position to match table
        self.remove(highlight_1)
        # Re-create highlight at new position
        rows_small = table.get_rows()
        highlight_1 = SurroundingRectangle(rows_small[1], color=YELLOW, buff=0.03, stroke_width=1.5)
        self.add(highlight_1)

        # --- Draw geometry ---
        self.play(Create(wall_lines), run_time=1.0)
        self.play(FadeIn(dot_A), FadeIn(label_A))
        self.wait(0.3)

        # --- Animate top wave only ---
        self.add(wave_img)
        n_top = len(imgs_A)
        for i in range(1, n_top):
            new_img = ImageMobject(imgs_A[i])
            new_img.scale_to_fit_width(10)
            new_img.move_to(ORIGIN)
            self.remove(wave_img)
            wave_img = new_img
            self.add(wave_img)
            self.wait(1 / 10)

        # --- Transition to both waves in phase ---
        # Switch highlight
        self.play(FadeOut(highlight_1))
        highlight_2 = SurroundingRectangle(rows_small[3], color=YELLOW, buff=0.03, stroke_width=1.5)
        self.play(FadeIn(highlight_2))
        self.play(FadeIn(dot_B), FadeIn(label_B))
        self.wait(0.3)

        # Animate both waves
        n_both = len(imgs_both)
        for i in range(n_both):
            new_img = ImageMobject(imgs_both[i])
            new_img.scale_to_fit_width(10)
            new_img.move_to(ORIGIN)
            self.remove(wave_img)
            wave_img = new_img
            self.add(wave_img)
            self.wait(1 / 10)

        # --- Phase sweep ---
        # Update table: highlight the A=1,B=1 row and update phi value dynamically
        # For simplicity, keep highlight on row 3 and add a text showing current phase
        self.play(FadeOut(highlight_2))
        highlight_3 = SurroundingRectangle(rows_small[3], color=YELLOW, buff=0.03, stroke_width=1.5)
        self.play(FadeIn(highlight_3))

        phase_text = Text("φ = 0°", font_size=18, color=BLACK, name="phase_text")
        phase_text.next_to(table, DOWN, buff=0.1)
        self.add(phase_text)

        n_sweep = len(imgs_sweep)
        for i in range(n_sweep):
            new_img = ImageMobject(imgs_sweep[i])
            new_img.scale_to_fit_width(10)
            new_img.move_to(ORIGIN)
            self.remove(wave_img)
            wave_img = new_img
            self.add(wave_img)

            # Update phase text
            phi_deg = int(round((i / (n_sweep - 1)) * 180))
            new_text = Text(f"φ = {phi_deg}°", font_size=18, color=BLACK, name="phase_text")
            new_text.move_to(phase_text)
            self.remove(phase_text)
            phase_text = new_text
            self.add(phase_text)

            self.wait(1 / 10)

        self.wait(0.5)
