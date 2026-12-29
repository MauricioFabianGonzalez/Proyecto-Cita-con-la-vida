"""Free layered feast compositor; six seconds, no overwrite."""
import argparse, io, math, subprocess, tempfile, json
from pathlib import Path
import xml.etree.ElementTree as ET
import cairosvg
from PIL import Image
from feast_musician_actor import frame_png

ROOT=Path(__file__).parent/'assets'
SIZE=(720,1280)
def layer(name, t=0):
    root=ET.parse(ROOT/name).getroot()
    if name=='feast-lantern-layer.svg':
        for n in root.iter():
            if n.get('id')=='flame':
                n.set('transform',f'translate(593 343) scale({1+.07*math.sin(t*13):.4f} {1+.09*math.sin(t*17):.4f}) translate(-593 -343)')
            if n.get('id')=='light':
                n.set('opacity',str(.87+.10*math.sin(t*11)))
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=ET.tostring(root),output_width=720,output_height=1280))).convert('RGBA')
def render(output):
    output=Path(output).resolve()
    if output.exists(): raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    bg=layer('feast-courtyard-background.svg')
    table=layer('feast-bread-table.svg')
    doorway=layer('feast-doorway-foreground.svg')
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        d=Path(d)
        for i in range(144):
            t=i/24
            canvas=bg.copy()
            canvas.alpha_composite(Image.open(io.BytesIO(frame_png(t))).convert('RGBA'))
            canvas.alpha_composite(table)
            canvas.alpha_composite(layer('feast-lantern-layer.svg',t))
            canvas.alpha_composite(doorway,(round(3*math.sin(t*.7)),0))
            canvas.convert('RGB').save(d/f'{i:04d}.png')
        candidate=d/'shot.mp4'
        subprocess.run(['ffmpeg','-v','error','-framerate','24','-i',str(d/'%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','19',str(candidate)],check=True)
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(candidate),'-f','null','-'],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',str(candidate)]))['streams'][0]
        assert (probe['width'],probe['height'],int(probe['nb_read_frames']))==(720,1280,144)
        candidate.replace(output)
        for i in (0,48,96,143):
            (output.parent/f'{output.stem}-{i:04d}.png').write_bytes((d/f'{i:04d}.png').read_bytes())
        output.with_suffix('.json').write_text(json.dumps({'frames':144,'fps':24,'decode':'passed','artistic_approval':False},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('output')
    render(p.parse_args().output)
