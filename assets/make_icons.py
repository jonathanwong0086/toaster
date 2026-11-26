"""由 assets/logo-src.png 生成居中方形 logo.png 和 Toaster.ico。"""
import os

from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
src = Image.open(os.path.join(here, "logo-src.png")).convert("RGBA")
src.putalpha(src.getchannel("A").point(lambda v: v if v > 16 else 0))  # 去掉边缘零星噪点
art = src.crop(src.getbbox())
side = int(max(art.size) * 1.04)
logo = Image.new("RGBA", (side, side), (0, 0, 0, 0))
logo.paste(art, ((side - art.width) // 2, (side - art.height) // 2), art)
logo = logo.resize((1024, 1024), Image.LANCZOS)
logo.save(os.path.join(here, "logo.png"))
logo.save(os.path.join(here, "Toaster.ico"),
          sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
