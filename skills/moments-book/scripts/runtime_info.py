"""Dependency and font selection, without reading any user media."""
import importlib.util, json, os, shutil, sys
from pathlib import Path

def cloud():
    return os.environ.get("PHOTOBOOK_RUNTIME") == "cloud"

def font_spec(bold=False):
    custom = os.environ.get("PHOTOBOOK_BOLD" if bold else "PHOTOBOOK_FONT") or os.environ.get("PHOTOBOOK_FONT")
    if custom:
        if not Path(custom).is_file():
            raise ValueError("指定的中文字体不可用")
        return custom, 0
    if cloud():
        for name in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                     "/usr/share/fonts/truetype/arphic/uming.ttc"):
            if Path(name).is_file():
                return name, 0
        raise ValueError("云端需要支持中文的 TrueType 字体，请配置 PHOTOBOOK_FONT")
    return "/System/Library/Fonts/Supplemental/Songti.ttc", 1 if bold else 6

def info():
    from reportlab.pdfbase.ttfonts import TTFont
    from PIL import ImageFont
    valid=True
    try:
        for bold in (True,False):
            path,index=font_spec(bold)
            f=TTFont('probe',path,subfontIndex=index)
            ImageFont.truetype(path,36,index=index)
            valid &= all(ord(c) in f.face.charWidths for c in "一起山海相册")
    except Exception:
        valid=False
    compiler=bool(shutil.which('cc' if cloud() else 'xcrun'))
    ff=bool(shutil.which(os.environ.get('FF','ffmpeg')))
    reader=cloud() or (sys.platform=='darwin' and compiler)
    return dict(runtime='cloud' if cloud() else 'mac',vision=not cloud() and reader,
                album=bool(shutil.which('node') and reader and valid),
                heif=bool(importlib.util.find_spec('pillow_heif')) if cloud() else reader,
                film=compiler and ff and valid, ffmpeg=ff, chineseFont=valid)

if __name__=='__main__':
    print(json.dumps(info()))

