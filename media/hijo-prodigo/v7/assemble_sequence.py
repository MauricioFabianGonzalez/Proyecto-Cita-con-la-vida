"""Assemble approved V7 shots with existing narration/music and subtitles.
Free FFmpeg only. Manifest entries: path, seconds; audio and subtitles paths.
No source images from V5. Refuse overwrite and incomplete timeline.
"""
import argparse, json, subprocess, tempfile
from pathlib import Path

def run(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror",*map(str,args)],check=True)

def assemble(manifest, output):
    manifest=Path(manifest).resolve()
    output=Path(output).resolve()
    if output.exists(): raise FileExistsError(output)
    data=json.loads(manifest.read_text())
    root=manifest.parent
    shots=data["shots"]
    duration=sum(float(s["seconds"]) for s in shots)
    if not 66 <= duration <= 70: raise ValueError("Expected approximately 68 seconds")
    if not all(s.get("artistic_approval") is True for s in shots):
        raise ValueError("Every shot must pass artistic review")
    audio=root/data["audio"]
    subtitles=root/data["subtitles"]
    if not audio.is_file() or not subtitles.is_file(): raise FileNotFoundError("Approved audio/subtitles missing")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp=Path(tmp)
        for i,s in enumerate(shots):
            source=root/s["path"]
            seconds=float(s["seconds"])
            if seconds<=0: raise ValueError("Invalid shot duration")
            probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-of","json",str(source)]))
            if float(probe["format"]["duration"])+.05<seconds: raise ValueError("Shot too short: "+str(source))
            run("-i",source,"-t",seconds,"-an","-vf","scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=24,setsar=1","-c:v","libx264","-pix_fmt","yuv420p","-crf","18",tmp/f"{i:03}.mp4")
        listing=tmp/"shots.txt"
        listing.write_text("".join(f"file '{i:03}.mp4'\n" for i in range(len(shots))))
        (tmp/"captions.srt").write_bytes(subtitles.read_bytes())
        joined=tmp/"joined.mp4"
        run("-f","concat","-safe","0","-i",listing,"-c","copy",joined)
        candidate=tmp/"final.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(joined),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-vf","subtitles=captions.srt","-c:v","libx264","-crf","18","-c:a","aac","-b:a","192k","-af","apad","-t",str(duration),"-movflags","+faststart",str(candidate)],cwd=tmp,check=True)
        run("-i",candidate,"-f","null","-")
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(candidate)]))
        assert abs(float(info["format"]["duration"])-duration)<.15
        assert any(s["codec_type"]=="audio" for s in info["streams"])
        assert any(s["codec_type"]=="video" and s["width"]==720 and s["height"]==1280 for s in info["streams"])
        candidate.replace(output)
        output.with_suffix(".probe.json").write_text(json.dumps(info,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("manifest")
    p.add_argument("output")
    a=p.parse_args()
    assemble(a.manifest,a.output)
