"""Produce a timed scene with offline Piper voice and burn subtitles in FFmpeg."""
import json, os, pathlib, subprocess as sp, sys, wave
LINES=[
 ["Jesús contó la historia de un padre","que tenía dos hijos."],
 ["Un día, el menor pidió su herencia","y se marchó lejos de casa."],
 ["Buscó la felicidad lejos de su familia,","pero gastó todo lo que tenía."],
 ["Cuando llegó el hambre,","terminó cuidando cerdos, solo y sin esperanza."],
 ["Entonces recordó el hogar de su padre.","Decidió levantarse y regresar, dispuesto a pedir perdón."],
 ["Pero, cuando aún estaba lejos,","su padre lo vio. Corrió hacia él,"],
 ["lo abrazó y celebró su regreso.","Su hijo estaba perdido, y había sido hallado."],
 ["Así es el amor de Dios.","No importa cuánto te hayas alejado,","siempre puedes dar el primer paso.","Nunca es tarde para volver a casa."]
]
TARGET=[6,7,7,8,9,7,7,11]
def run(*args,**kwargs):sp.run(list(map(str,args)),check=True,**kwargs)
def dur(p):
 with wave.open(str(p)) as w:return w.getnframes()/w.getframerate(),w.getframerate()
def ts(v):
 n=round(v*1000);return f"{n//3600000:02d}:{n//60000%60:02d}:{n//1000%60:02d},{n%1000:03d}"
i=int(sys.argv[1]);model=pathlib.Path(sys.argv[2]).resolve();out=pathlib.Path("build")/f"shot-{i:02d}";out.mkdir(parents=True,exist_ok=True)
aud=[];offset=.25;subs=[]
for j,line in enumerate(LINES[i]):
 p=out/f"line-{j}.wav"
 run("piper","--model",model,"--output_file",p,"--length_scale","1.05",input=line+"\n",text=True)
 d,sr=dur(p);aud.append(p);subs.append((offset,offset+d,line));offset+=d+.20
seconds=max(TARGET[i],offset+.45)
# Produce audio with precisely timed silent gaps and measured subtitle durations.
with wave.open(str(out/"voice.wav"),"wb") as dest:
 dest.setnchannels(1);dest.setsampwidth(2);dest.setframerate(sr)
 dest.writeframes(bytes(round(.25*sr)*2))
 for p in aud:
  with wave.open(str(p)) as src:dest.writeframes(src.readframes(src.getnframes()))
  dest.writeframes(bytes(round(.20*sr)*2))
 dest.writeframes(bytes(max(0,round((seconds-offset)*sr))*2))
with open(out/"captions.srt","w") as f:
 for j,(a,b,line) in enumerate(subs,1):f.write(f"{j}\n{ts(a)} --> {ts(b)}\n{line}\n\n")
script=pathlib.Path(__file__).with_name("render_blender.py").resolve()
run("xvfb-run","-a","blender","-b","-t","4","--python-exit-code","1","--python",script,"--",i,seconds,out)
style="FontName=DejaVu Sans,FontSize=18,Bold=1,Outline=2,Shadow=0,Alignment=2,MarginV=42,MarginL=14,MarginR=14"
run("ffmpeg","-y","-loglevel","error","-framerate","24","-i",out/"frame_%04d.png","-i",out/"voice.wav","-vf",f"subtitles={out/'captions.srt'}:force_style='{style}'","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2","-b:a","160k","-af","apad","-shortest",out/"shot.mp4")
(out/"timing.json").write_text(json.dumps({"scene":i,"seconds":seconds,"captions":subs},ensure_ascii=False))
