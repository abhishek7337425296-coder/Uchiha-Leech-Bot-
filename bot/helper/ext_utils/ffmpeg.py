from os import path as os_path
import logging
from re import sub as re_sub
from aioshutil import move
from asyncio import create_subprocess_exec
from asyncio.subprocess import PIPE
from bot import LOGGER, bot_cache
from bot.helper.ext_utils.fs_utils import clean_target

LOGGER = logging.getLogger(__name__)

########-------- Metadata -------------#########
async def edit_metadata(listener, base_dir: str, media_file: str, outfile: str, metadata: str = ''):
    file_name = os_path.basename(media_file)  # Get the filename without path
    basename = os_path.splitext(file_name)[0]
    basenameX = re_sub(r'www\S+', '', basename)
    basenameX = re_sub(r'(^\s*-\s*|(\s*-\s*){2,})', '', basenameX)

    # 1. Check if the file is in .mkv format.
    file_ext = os_path.splitext(file_name)[-1].lower()
    if file_ext != '.mkv':
        # Skip attachment process for .mkv files.
        return

    # Conditional metadata title
    if basename.strip().lower().startswith("www"):
        title_metadata = f"{metadata} - {basenameX}"
    elif basename.strip().lower().startswith("@"):
        title_metadata = f"{basenameX}"
    else:
        title_metadata = metadata  # default

    cmd = [
        bot_cache['pkgs'][2], '-i', media_file,
        '-map', '0',
        '-metadata', f'title={title_metadata}',
        '-metadata:s:v', f'title={metadata}',
        '-metadata:s:a', f'title={metadata}',
        '-metadata:s:s', f'title={metadata}', 
        '-c', 'copy',
        outfile
    ]
  
    listener.suproc = await create_subprocess_exec(*cmd, stderr=PIPE)
    code = await listener.suproc.wait()
    
    if code == 0:
        await clean_target(media_file)
        listener.seed = False
        await move(outfile, base_dir)
    else:
        err = (await listener.suproc.stderr.read()).decode(errors='ignore')
        LOGGER.error(f"process_tracks ffmpeg failed: {err}")
        await clean_target(outfile)
        LOGGER.error('%s. Changing metadata failed, Path %s', await listener.suproc.stderr.read().decode(), media_file)


########-------- Attachment -------------#########
async def edit_attachment(listener, base_dir: str, media_file: str, outfile: str, attachment: str = ''):
    # Attaches a file to a media file using FFmpeg, only if the outfile has a .mkv extension.
    file_name = os_path.basename(media_file)  # Get the filename without path

    # 1. Check if the file is in .mkv format.
    file_ext = os_path.splitext(file_name)[-1].lower()
    if file_ext != '.mkv':
        # Skip attachment process for .mkv files.
        return

    # 2. Proceed with the original attachment for .mkv files
    omg = "photo"  
    attachment_ext = attachment.split(".")[-1].lower()   
    mime_type = "application/octet-stream"
    if attachment_ext in ["jpg", "jpeg"]:
        mime_type = "image/jpeg"
    elif attachment_ext == "png":
        mime_type = "image/png"
        
    cmd = [
        bot_cache['pkgs'][2], '-hide_banner', '-loglevel', 'error', '-progress', 'pipe:1',
        '-i', media_file,
        '-attach', attachment,
        '-metadata:s:t', f'mimetype={mime_type}',
        '-metadata:s:t', f'filename={omg}.{attachment_ext}',
        '-disposition:t', 'default',
        '-c', 'copy', 
        '-map', '0', 
        '-map', '0:t?', 
        outfile
    ]  
    listener.suproc = await create_subprocess_exec(*cmd, stderr=PIPE)
    code = await listener.suproc.wait()
    if code == 0:
        await clean_target(media_file)
        listener.seed = False
        await move(outfile, base_dir)
    else:
        err = (await listener.suproc.stderr.read()).decode(errors='ignore')
        LOGGER.error(f"process_tracks ffmpeg failed: {err}")
        await clean_target(outfile)
        LOGGER.error('%s. Changing failed, Path %s', await listener.suproc.stderr.read().decode(), media_file)
import json

LANG_MAP = {
    'tel': ['tel', 'te', 'telugu'],
    'hin': ['hin', 'hi', 'hindi'],
    'tam': ['tam', 'ta', 'tamil'],
    'mal': ['mal', 'ml', 'malayalam'],
    'eng': ['eng', 'en', 'english'],
}

async def probe_streams(media_file: str):
    import shutil; ffprobe_bin = shutil.which('ffprobe') or bot_cache['pkgs'][2].replace('ffmpeg', 'ffprobe')
    cmd = [ffprobe_bin, '-v', 'quiet', '-print_format', 'json', '-show_format', '-show_streams', media_file]
    proc = await create_subprocess_exec(*cmd, stdout=PIPE, stderr=PIPE)
    stdout, _ = await proc.communicate()
    if proc.returncode != 0 or not stdout:
        return {}, []
    try:
        data = json.loads(stdout.decode('utf-8', errors='ignore'))
        return data.get('format', {}), data.get('streams', [])
    except Exception:
        return {}, []

def _match_lang(tags: dict, selected_codes: list) -> bool:
    if not tags:
        return False
    ltags = {str(k).lower(): str(v).strip().lower() for k, v in tags.items()}
    lang_val = ltags.get('language', '')
    title_val = ltags.get('title', '')
    has_iso = bool(lang_val) and lang_val != 'und'
    for code in selected_codes:
        aliases = LANG_MAP.get(code, [code])
        if has_iso:
            if lang_val in aliases:
                return True
        elif any(a in title_val for a in aliases if len(a) > 2):
            return True
    return False

async def process_tracks(listener, base_dir: str, media_file: str, outfile: str, audio_cfg: dict, sub_cfg: dict):
    a_mode, a_langs = audio_cfg.get('mode', 'off'), audio_cfg.get('langs', [])
    s_mode, s_langs = sub_cfg.get('mode', 'off'), sub_cfg.get('langs', [])
    if a_mode == 'off' and s_mode == 'off':
        return
    _, streams = await probe_streams(media_file)
    LOGGER.info(f"process_tracks: pkgs={bot_cache.get('pkgs')} streams={len(streams)} a_cfg={audio_cfg} s_cfg={sub_cfg}")
    if not streams:
        return
    a_streams = [s for s in streams if s.get('codec_type') == 'audio']
    s_streams = [s for s in streams if s.get('codec_type') == 'subtitle']
    map_args, changed = ['-map', '0:v'], False

    if a_mode == 'remove_all' and a_streams:
        changed = True
    elif a_mode == 'keep' and a_langs:
        matched = [s['index'] for s in a_streams if _match_lang(s.get('tags', {}), a_langs)]
        if matched and len(matched) < len(a_streams):
            for idx in matched:
                map_args.extend(['-map', f'0:{idx}'])
            changed = True
        else:
            map_args.extend(['-map', '0:a?'])
    else:
        map_args.extend(['-map', '0:a?'])

    if s_mode == 'remove_all' and s_streams:
        changed = True
    elif s_mode == 'keep' and s_langs:
        matched = [s['index'] for s in s_streams if _match_lang(s.get('tags', {}), s_langs)]
        if matched and len(matched) < len(s_streams):
            for idx in matched:
                map_args.extend(['-map', f'0:{idx}'])
            changed = True
        else:
            map_args.extend(['-map', '0:s?'])
    else:
        map_args.extend(['-map', '0:s?'])

    if not changed:
        LOGGER.info(f"process_tracks: no change. a_streams={[s.get('tags') for s in a_streams]} s_streams={[s.get('tags') for s in s_streams]}")
        return
    map_args.extend(['-map', '0:t?'])
    cmd = [bot_cache['pkgs'][2], '-hide_banner', '-loglevel', 'error', '-i', media_file, *map_args, '-c', 'copy', outfile]
    listener.suproc = await create_subprocess_exec(*cmd, stderr=PIPE)
    if await listener.suproc.wait() == 0 and os_path.exists(outfile) and os_path.getsize(outfile) > 0:
        await clean_target(media_file)
        listener.seed = False
        await move(outfile, base_dir)
    else:
        err = (await listener.suproc.stderr.read()).decode(errors='ignore')
        LOGGER.error(f"process_tracks ffmpeg failed: {err}")
        await clean_target(outfile)

def _parse_sec(t_str: str) -> float:
    t_str = t_str.strip()
    if t_str.isdigit():
        return float(t_str)
    parts = [float(p) for p in t_str.split(':')]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return parts[0] * 60 + parts[1] if len(parts) == 2 else float(parts[0])

async def generate_sample_video(listener, base_dir: str, media_file: str, sample_cfg: dict):
    if not sample_cfg.get('enabled', False):
        return
    fmt, _ = await probe_streams(media_file)
    total_dur = float(fmt.get('duration', 0) or 0)
    if total_dur <= 15:
        return
    dur = int(sample_cfg.get('duration', 60))
    custom = str(sample_cfg.get('custom', '')).strip()
    if custom:
        if '-' in custom:
            s_p, e_p = custom.split('-', 1)
            start_sec = _parse_sec(s_p)
            end_sec = _parse_sec(e_p)
            if end_sec > start_sec:
                dur = int(end_sec - start_sec)
        else:
            start_sec = _parse_sec(custom)
        if start_sec >= total_dur - 5:
            start_sec = max(0.0, total_dur * 0.25)
    else:
        safe_start, safe_end = total_dur * 0.20, total_dur * 0.85
        safe_win = safe_end - safe_start
        start_sec = max(0.0, (total_dur - dur) / 2.0) if safe_win <= dur else safe_start + (safe_win - dur) * 0.35
    if start_sec + dur > total_dur:
        dur = max(5, int(total_dur - start_sec - 1))
    sample_out = os_path.join(base_dir, f"SAMPLE_{os_path.basename(media_file)}")
    cmd = [bot_cache['pkgs'][2], '-hide_banner', '-loglevel', 'error', '-ss', f"{start_sec:.2f}", '-i', media_file, '-t', str(dur), '-map', '0:v', '-map', '0:a?', '-map', '0:s?', '-c', 'copy', '-avoid_negative_ts', 'make_zero', sample_out]
    listener.suproc = await create_subprocess_exec(*cmd, stderr=PIPE)
    if await listener.suproc.wait() != 0 or not os_path.exists(sample_out) or os_path.getsize(sample_out) == 0:
        await clean_target(sample_out)
