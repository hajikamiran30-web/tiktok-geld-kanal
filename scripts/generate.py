#!/usr/bin/env python3
"""Create one original German financial-literacy short using local free tools."""
import argparse, json, shutil, subprocess, tempfile
from datetime import date
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
W, H = 720, 1280
TOPICS = [
 {"hook":"WO VERSCHWINDET DEIN GELD?","body":"Viele kleine Ausgaben\\nwerden zusammen ganz groß.","tip":"Prüfe 7 Tage lang\\njede einzelne Ausgabe.","cta":"Was ist dein teuerster\\nunnötiger Kauf?","voice":"Wo verschwindet dein Geld? Viele kleine Ausgaben werden zusammen ganz groß. Prüfe sieben Tage lang jede einzelne Ausgabe. Was war dein teuerster unnötiger Kauf?"},
 {"hook":"DER 24-STUNDEN-TRICK","body":"Du willst etwas spontan\\nkaufen? Warte einen Tag.","tip":"Wenn du es morgen noch willst,\\nvergleiche erst die Preise.","cta":"Kaufst du oft spontan?","voice":"Der vierundzwanzig Stunden Trick. Du willst etwas spontan kaufen? Warte einen Tag. Wenn du es morgen noch willst, vergleiche zuerst die Preise. Kaufst du oft spontan?"},
 {"hook":"ABOS FRESSEN DEIN BUDGET","body":"Streaming, Apps und Mitgliedschaften\\nlaufen oft einfach weiter.","tip":"Schau deine Kontoauszüge durch\\nund kündige Ungenutztes.","cta":"Welches Abo nutzt du kaum?","voice":"Abos fressen dein Budget. Streaming, Apps und Mitgliedschaften laufen oft einfach weiter. Schau deine Kontoauszüge durch und kündige, was du nicht nutzt. Welches Abo nutzt du kaum?"},
 {"hook":"SPARE NICHT BLIND!","body":"Ein Budget soll dir helfen,\\nnicht jeden Spaß verbieten.","tip":"Plane feste Beträge für\\nFixkosten, Sparen und Freizeit.","cta":"Hast du ein Monatsbudget?","voice":"Spare nicht blind. Ein Budget soll dir helfen und nicht jeden Spaß verbieten. Plane feste Beträge für Fixkosten, Sparen und Freizeit. Hast du ein Monatsbudget?"},
 {"hook":"ACHTUNG: GELD-BETRUG","body":"Zeitdruck und\\n'garantierte Gewinne' sind Warnsignale.","tip":"Überweise nie aus Druck.\\nPrüfe Anbieter unabhängig.","cta":"Schon mal eine Fake-Nachricht\\nbekommen?","voice":"Achtung Geldbetrug. Zeitdruck und garantierte Gewinne sind Warnsignale. Überweise niemals unter Druck und prüfe Anbieter unabhängig. Hast du schon einmal eine Fake Nachricht bekommen?"},
 {"hook":"WAS IST EIN NOTGROSCHEN?","body":"Unerwartete Rechnungen\\nkönnen jeden treffen.","tip":"Baue Schritt für Schritt\\neine separate Reserve auf.","cta":"Wofür würdest du zuerst sparen?","voice":"Was ist ein Notgroschen? Unerwartete Rechnungen können jeden treffen. Baue Schritt für Schritt eine separate Reserve auf. Wofür würdest du zuerst sparen?"},
 {"hook":"KLEINER ZINS, GROSSE WIRKUNG","body":"Bei Schulden können Zinsen\\ndie Rückzahlung verteuern.","tip":"Prüfe effektiven Jahreszins,\\nGebühren und Laufzeit.","cta":"Vergleichst du vor Vertragsabschluss?","voice":"Kleiner Zins, große Wirkung. Bei Schulden können Zinsen die Rückzahlung verteuern. Prüfe effektiven Jahreszins, Gebühren und Laufzeit. Vergleichst du vor Vertragsabschluss?"},
 {"hook":"DIE 3-KONTEN-IDEE","body":"Ein Konto für Alltag,\\neins für Rücklagen, eins für Ziele.","tip":"Trenne dein Geld so,\\ndass du den Überblick behältst.","cta":"Wie organisierst du dein Geld?","voice":"Die drei Konten Idee. Ein Konto für den Alltag, eins für Rücklagen und eins für Ziele. Trenne dein Geld so, dass du den Überblick behältst. Wie organisierst du dein Geld?"}
]
def font(size, bold=False):
 p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
 return ImageFont.truetype(p,size) if Path(p).exists() else ImageFont.load_default()
def centered(draw, text, y, f, fill):
 lines=text.split("\\n"); heights=[draw.textbbox((0,0),x,font=f)[3] for x in lines]
 yy=y-(sum(heights)+18*(len(lines)-1))/2
 for line,h in zip(lines,heights):
  box=draw.textbbox((0,0),line,font=f)
  draw.text(((W-(box[2]-box[0]))/2,yy),line,font=f,fill=fill,stroke_width=1,stroke_fill="#101827")
  yy+=h+18
def make_scene(text, number, idx, path):
 im=Image.new("RGB",(W,H),"#101827"); px=im.load()
 palettes=[(16,24,39),(19,35,57),(24,31,53),(20,42,49)]; base=palettes[idx%4]
 for y in range(H):
  t=y/H; c=tuple(int(v*(1-t)+v2*t) for v,v2 in zip(base,(10,14,28)))
  for x in range(W): px[x,y]=c
 d=ImageDraw.Draw(im); d.rounded_rectangle((38,55,W-38,H-55),radius=42,outline="#5EEAD4",width=4)
 d.rounded_rectangle((68,90,W-68,160),radius=24,fill="#173B4A")
 d.text((W/2,125),"GELD KLAR",font=font(24,True),fill="#99F6E4",anchor="mm")
 d.ellipse((W/2-70,245,W/2+70,385),fill="#FBBF24")
 d.text((W/2,315),"€",font=font(92,True),fill="#172033",anchor="mm")
 centered(d,text,690,font(43,True),"#FFFFFF")
 d.text((W/2,H-155),f"GELD KLAR · {number}/4",font=font(22,True),fill="#99F6E4",anchor="mm")
 im.save(path)
def run(slot):
 today=date.today().isoformat(); topic=TOPICS[sum(map(ord,today+slot))%len(TOPICS)]
 OUT.mkdir(exist_ok=True); slug=f"geldklar-{today}-{slot}"
 with tempfile.TemporaryDirectory() as td:
  td=Path(td); imgs=[]
  for i,key in enumerate(["hook","body","tip","cta"],1):
   p=td/f"scene{i}.png"; make_scene(topic[key],i,i-1,p); imgs.append(p)
  voice=td/"voice.wav"; tts=shutil.which("espeak-ng") or shutil.which("espeak")
  if not tts: raise RuntimeError("Neither espeak-ng nor espeak is installed")
  subprocess.run([tts,"-v","de","-s","155","-w",str(voice),topic["voice"]],check=True)
  inputs=[]
  for p in imgs: inputs += ["-loop","1","-t","4.5","-i",str(p)]
  filters=[]; labels=[]
  for i in range(4):
   filters.append(f"[{i}:v]zoompan=z='min(zoom+0.0007,1.035)':d=135:s={W}x{H}:fps=30,setsar=1[v{i}]"); labels.append(f"[v{i}]")
  filters.append("".join(labels)+"concat=n=4:v=1:a=0,format=yuv420p[vout]")
  dest=OUT/f"{slug}.mp4"
  cmd=["ffmpeg","-y",*inputs,"-i",str(voice),"-filter_complex",";".join(filters),"-map","[vout]","-map","4:a","-c:v","libx264","-preset","veryfast","-crf","24","-c:a","aac","-b:a","128k","-af","apad=pad_dur=18","-t","18",str(dest)]
  subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 metadata={"date":today,"slot":slot,"title":topic["hook"],"caption":topic["hook"].title()+" 💡 Folge für einfache Geldbildung. #Finanztipps #GeldTipps #Sparen #Finanzwissen","disclaimer":"Allgemeine Informationen, keine Finanz- oder Anlageberatung.","format":"720x1280","duration_target_seconds":18,"voice_text":topic["voice"]}
 (OUT/f"{slug}.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
 probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height","-of","json",str(dest)],check=True,capture_output=True,text=True)
 info=json.loads(probe.stdout); streams=info.get("streams",[])
 assert any(s.get("codec_type")=="video" and s.get("width")==W and s.get("height")==H for s in streams),info
 assert any(s.get("codec_type")=="audio" for s in streams),info
 assert 15<=float(info["format"]["duration"])<=21,info
 print(json.dumps({"video":str(dest),"duration":info["format"]["duration"],"title":metadata["title"]},ensure_ascii=False))
if __name__=="__main__":
 ap=argparse.ArgumentParser(); ap.add_argument("--slot",choices=["morning","evening"],required=True); run(ap.parse_args().slot)
