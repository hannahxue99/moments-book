"""Create a numbered test edition from synthetic shapes in an empty workspace."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw

def run(*args, script="book.py"):
    cmd=[sys.executable,str(Path(__file__).with_name(script)),*map(str,args)]
    return json.loads(subprocess.check_output(cmd,text=True))

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("code")
    cli.add_argument("--attachments",action="store_true",help="Test only the standalone electronic readers with Pillow")
    args=cli.parse_args()
    if not re.fullmatch("[0-9]{4}",args.code):
        cli.error("请指定四位测试编号")
    os.umask(0o077)
    work=args.work.resolve()
    work.mkdir(parents=True,exist_ok=False)
    src=work/"samples"
    src.mkdir()
    book=work/"album"
    for i in range(6):
        w,h=(2880,2520) if i%2 else (2520,3240)
        img=Image.new("RGB",(w,h),("#f3cb94","#f4af84","#ffdb98","#c5e2e6","#d0d5e9","#afbbd1")[i])
        d=ImageDraw.Draw(img)
        x=int(w*(.22+.105*i))
        y=int(h*(.26+.055*(i%3)))
        r=int(.12*w)
        d.ellipse((x-r,y-r,x+r,y+r),fill="#fff5cb")
        d.polygon([(0,h*.57),(w*(.30+i*.07),h*.36),(w,h*.66),(w,h),(0,h)],fill="#b57558" if i<3 else "#6986a4")
        d.polygon([(0,h*.76),(w*(.83-i*.10),h*.53),(w,h*.70),(w,h),(0,h)],fill="#844941" if i<3 else "#34546c")
        d.polygon([(0,h*.72),(w,h*.93),(w,h),(0,h)],fill="#422f39" if i<3 else "#20354a")
        exif=Image.Exif()
        exif[0x8769]={0x9003:f"2024:03:{12+i//3:02d} 10:{i:02d}:00"}
        img.save(src/f"{i}.jpg",quality=92,exif=exif)
    shutil.copyfile(src/"1.jpg",src/"copy.jpg")
    if args.attachments:
        files=[src/f"{i}.jpg" for i in range(6)]+[src/"copy.jpg"]
        stats=run("scan",book,"--",*files,script="selected.py")
        print(json.dumps(stats),flush=True)
        if stats["received"]!=7 or stats["unique"]!=6 or stats["duplicates"]!=[["p007","p002"]]:
            raise ValueError("附件样册去重结果异常")
        plan=work/"recipe.json"
        title="山海之间 "+args.code
        plan.write_text(json.dumps(dict(title=title,groups=[
            dict(title="晨光",ids=["p001","p002","p003"]),
            dict(title="暮色",ids=["p004","p005","p006"])])),encoding="utf-8")
        made=run("make",book,"--plan",plan,"--version","demo",script="selected.py")
        files=["album-mobile.html","album-mac.html","album.pdf"]
        result=book/"demo"
        if made["selected"]!=6 or made["pages"]!=6 or not all((result/f).stat().st_size for f in files):
            raise ValueError("附件样册成品检查失败")
        print(json.dumps(dict(made,test=args.code,files=["album/demo/"+f for f in files])))
        return
    stats=run("scan",book,"--source",src)
    print(json.dumps(stats),flush=True)
    analysis=run("analyze",book,"--plain")
    cards=[json.loads(line) for line in (book/"cards.jsonl").read_text().splitlines()]
    if analysis['candidates']!=7 or sum('samePreview' in row for row in cards)!=1:
        raise ValueError("模拟片去重结果异常")
    title="山海之间 "+args.code
    recipe=dict(book=json.loads((book/"draft.json").read_text())["book"],title=title,
                target=6,closing="下次见",stories=[dict(title="晨光",segments=[1],cap=2),dict(title="暮色",rest=True,cap=2)])
    (work/"recipe.json").write_text(json.dumps(recipe,ensure_ascii=False))
    run("organize",book,work/"recipe.json",work/"plan.json")
    made=run("make",book,"--plan",work/"plan.json","--version","demo","--full","--mobile")
    result=book/"demo"
    if made['photos']!=6 or made['pages']!=6 or title not in (result/"翻阅.html").read_text() or not (result/"手机阅读.html").is_file():
        raise ValueError("模拟样册成品检查失败")
    print(json.dumps(dict(test=args.code,selected=6,pages=6,html="album/demo/翻阅.html",mobile="album/demo/手机阅读.html",
                          pdf="album/demo/"+next(result.glob("*.pdf")).name),ensure_ascii=False))

if __name__=="__main__":
    main()

