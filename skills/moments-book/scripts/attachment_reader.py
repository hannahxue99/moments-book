"""Read attached files within a managed job. No network or USB access."""
from datetime import datetime
from PIL import Image, ImageOps, UnidentifiedImageError
import warnings
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

def read(path,dest=None,mode=''):
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings('error',category=Image.DecompressionBombWarning)
            with Image.open(path) as src:
                x=src.getexif()
                sub=x.get_ifd(0x8769)
                w,h=src.size
                if x.get(274,1) in (5,6,7,8):w,h=h,w
                row=dict(w=w,h=h,source="mtime",capture="")
                for tag,source in ((36867,"EXIF"),(36868,"digitized")):
                    raw=sub.get(tag) or x.get(tag)
                    if not raw:continue
                    try:stamp=datetime.strptime(str(raw)[:19],"%Y:%m:%d %H:%M:%S")
                    except ValueError:continue
                    row.update(capture=stamp.isoformat(),source=source)
                    break
                if dest is not None:
                    img=ImageOps.exif_transpose(src)
                    full=mode=="full"
                    limit=12000 if full else 640
                    img.thumbnail((limit,limit),Image.Resampling.LANCZOS)
                    if img.mode in ("RGBA","LA") or "transparency" in img.info:
                        rgba=img.convert('RGBA')
                        img=Image.new('RGB',rgba.size,'white')
                        img.paste(rgba,mask=rgba.getchannel('A'))
                    img=img.convert('RGB')
                    img.info.clear()
                    img.save(dest,'JPEG',quality=96 if full else 84)
                    row['vision']=False
                return row
    except (OSError,ValueError,TypeError,SyntaxError,UnidentifiedImageError,Image.DecompressionBombError,Image.DecompressionBombWarning) as exc:
        return dict(error=type(exc).__name__)

