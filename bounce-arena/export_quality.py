"""Explicit experimental native render profiles; no combat changes."""
from dataclasses import dataclass
from PIL import Image


@dataclass(frozen=True)
class ExportProfile:
    output_scale: float
    ui_scale: float
    arena_supersample: int
    preset: str
    crf: int
    audio_kbps: int


PROFILES = {
    'draft': ExportProfile(1., 1., 0, 'ultrafast', 20, 128),
    'production': ExportProfile(1.5, 1.5, 2, 'fast', 16, 128),
    'upload': ExportProfile(1.5, 1.5, 2, 'medium', 10, 256),
    'master': ExportProfile(1.5, 3., 3, 'slow', 11, 256),
}


def layout(quality, width, height, display, size):
    p = PROFILES[quality]
    output = (round(width * p.output_scale), round(height * p.output_scale))
    canvas = (round(width * p.ui_scale), round(height * p.ui_scale))
    board_px = round(display * p.output_scale)
    raster_px = board_px * p.arena_supersample if p.arena_supersample else int(size)
    return p, output, canvas, board_px, raster_px


def compose_frame(canvas, arena, output, board_px, xy):
    """Downsample each surface once, so fine arena edges aren't filtered twice."""
    if canvas.size != output:
        canvas = canvas.resize(output, Image.Resampling.LANCZOS)
    if arena.size != (board_px, board_px):
        arena = arena.resize((board_px, board_px), Image.Resampling.LANCZOS)
    canvas.paste(arena, xy)
    return canvas


def encoding_args(profile, master=False):
    args = ['-c:v', 'libx264', '-threads', '4', '-preset', profile.preset,
            '-crf', str(profile.crf), '-pix_fmt', 'yuv420p']
    if master:
        args += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv',
                 '-colorspace', 'bt709', '-color_primaries', 'bt709',
                 '-color_trc', 'bt709', '-color_range', 'tv']
    if profile == PROFILES['upload']:
        i = args.index('-crf')
        args[i:i+2] = ['-b:v', '8M', '-maxrate', '12M', '-bufsize', '16M']
    return args + ['-c:a', 'aac', '-b:a', f'{profile.audio_kbps}k', '-movflags', '+faststart']
