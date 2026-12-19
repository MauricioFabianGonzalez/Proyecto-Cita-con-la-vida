"""Review an existing MP4 without rerendering. Requires FFmpeg and Pillow."""
import argparse, subprocess, json, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops, ImageStat

def main():
    p=argparse.ArgumentParser()
    p.add_argument("video",type=Path)
    p.add_argument("--out",type=Path,default=Path("review-sheet.jpg"))
    a=p.parse_args()
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(a.video)]))
    v=next(s for s in info["streams"] if s["codec_type"]=="video")
    duration=float(info["format"]["duration"])
    assert 5<=duration<=8 and v["width"]*16==v["height"]*9
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(a.video),"-f","null","-"],check=True)
    sheet=Image.new("RGB",(960,900),"#eee8df")
    draw=ImageDraw.Draw(sheet)
    previous=None
    changes=[]
    with tempfile.TemporaryDirectory() as d:
        for i in range(8):
            t=duration*(i+.5)/8
            f=Path(d)/"frame.png"
            subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",str(a.video),"-frames:v","1",str(f)],check=True)
            im=Image.open(f).convert("RGB")
            im.thumbnail((240,426))
            x,y=(i%4)*240,(i//4)*450
            sheet.paste(im,(x,y))
            draw.text((x+8,y+428),f"{t:.2f}s",fill="#302820")
            if previous is not None:
                changes.append(round(sum(ImageStat.Stat(ImageChops.difference(previous,im)).mean)/3,3))
            previous=im
    sheet.save(a.out,quality=94)
    print(json.dumps({"duration":duration,"size":[v["width"],v["height"]],"sample_mean_pixel_changes":changes,"artistic_approval":False},indent=2))
if __name__=="__main__":
    main()
